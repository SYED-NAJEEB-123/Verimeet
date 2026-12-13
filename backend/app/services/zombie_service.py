from difflib import SequenceMatcher
import re
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import load_consensus_config
from app.models.action_item import ActionItem
from app.models.meeting import Meeting
from app.models.task import Task
from app.providers.llm_base import compute_deterministic_embedding, cosine_similarity


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", text.lower())).strip()


class ZombieService:
    """Feature D: Detects unresolved action items recurring across 2+ meetings and escalates priority."""

    SIMILARITY_THRESHOLD = 0.72

    def is_similar_item(self, a_text: str, b_text: str, a_emb: list[float] | None, b_emb: list[float] | None) -> bool:
        na, nb = _norm(a_text), _norm(b_text)
        if not na or not nb:
            return False
        seq = SequenceMatcher(None, na, nb).ratio()
        cos = cosine_similarity(a_emb, b_emb) if (a_emb and b_emb) else 0.0
        tokens_a, tokens_b = set(na.split()), set(nb.split())
        jaccard = len(tokens_a & tokens_b) / max(1, len(tokens_a | tokens_b))
        return max(seq, cos, jaccard) >= self.SIMILARITY_THRESHOLD

    async def detect_zombies_for_meeting(
        self, db: AsyncSession, meeting: Meeting
    ) -> list[ActionItem]:
        cfg = load_consensus_config().get("drift_thresholds", {})
        min_occurrences = int(cfg.get("zombie_min_occurrences", 2))

        # Fetch prior action items from other meetings that are NOT linked to a Done task
        prior_stmt = (
            select(ActionItem)
            .where(ActionItem.meeting_id != meeting.id)
        )
        prior_items = list((await db.execute(prior_stmt)).scalars().all())
        done_tasks_stmt = select(Task.action_item_id).where(Task.status == "Done", Task.action_item_id.is_not(None))
        done_action_ids = set((await db.execute(done_tasks_stmt)).scalars().all())

        unresolved_priors = [p for p in prior_items if p.id not in done_action_ids]
        zombies: list[ActionItem] = []

        for item in meeting.action_items:
            if not item.embedding:
                item.embedding = compute_deterministic_embedding(item.task_text, dim=64)

            matched_meetings = {meeting.id}
            matched_prior_items: list[ActionItem] = []

            for prior in unresolved_priors:
                if self.is_similar_item(
                    item.task_text, prior.task_text, item.embedding, prior.embedding
                ):
                    matched_meetings.add(prior.meeting_id)
                    matched_prior_items.append(prior)

            occurrences = len(matched_meetings)
            item.occurrence_count = occurrences
            if occurrences >= min_occurrences:
                item.is_zombie = True
                zombies.append(item)
                # Escalate any existing open tasks linked to prior occurrences
                for prior in matched_prior_items:
                    prior.is_zombie = True
                    prior.occurrence_count = max(prior.occurrence_count, occurrences)
                    task_res = await db.execute(
                        select(Task).where(Task.action_item_id == prior.id, Task.status != "Done")
                    )
                    for t in task_res.scalars().all():
                        t.is_zombie = True
                        t.occurrence_count = occurrences
                        if t.priority in ("Low", "Medium"):
                            t.priority = "High"
                        elif t.priority == "High" and occurrences >= 3:
                            t.priority = "Critical"

        await db.flush()
        return zombies
