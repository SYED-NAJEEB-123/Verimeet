import asyncio
import logging
from app.core.config import get_settings
from app.providers.llm_base import compute_deterministic_embedding, cosine_similarity

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Computes sentence embeddings using sentence-transformers with deterministic offline fallback."""

    _model = None
    _load_attempted = False

    def _get_st_model(self):
        settings = get_settings()
        if settings.EMBEDDING_PROVIDER == "deterministic":
            return None
        if EmbeddingService._load_attempted:
            return EmbeddingService._model
        EmbeddingService._load_attempted = True
        try:
            from sentence_transformers import SentenceTransformer

            EmbeddingService._model = SentenceTransformer(
                settings.SENTENCE_TRANSFORMER_MODEL,
                local_files_only=(settings.EMBEDDING_PROVIDER == "auto"),
            )
        except Exception as exc:
            logger.info("Using deterministic embedding fallback (%s)", exc)
            EmbeddingService._model = None
        return EmbeddingService._model

    async def embed_text(self, text: str) -> list[float]:
        model = self._get_st_model()
        if model is not None:
            vec = await asyncio.to_thread(
                lambda: model.encode(text, normalize_embeddings=True).tolist()
            )
            return [round(float(x), 6) for x in vec]
        return compute_deterministic_embedding(text, dim=64)

    @staticmethod
    def similarity(a: list[float] | None, b: list[float] | None) -> float:
        return cosine_similarity(a, b)
