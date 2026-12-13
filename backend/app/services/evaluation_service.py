import csv
from dataclasses import dataclass
import json
from pathlib import Path
from sklearn.metrics import (
    accuracy_score,
    cohen_kappa_score,
    confusion_matrix,
    precision_recall_fscore_support,
)

from app.core.config import get_settings
from app.providers.mock_llm_provider import MockLLMProvider
from app.schemas.evaluation import AblationResult, EvaluationResultsOut, MethodMetrics
from app.services.consensus_service import ConsensusService

LABELS = ["EXPLICIT", "IMPLICIT", "CONTESTED", "FALSE_CONSENSUS"]


@dataclass
class _SegObj:
    segment_index: int
    speaker: str
    start_time: float
    end_time: float
    text: str


class EvaluationService:
    """Runs /evaluation across AMI/ICSI sample + hand-annotated corpus, baselines, and ablations."""

    def load_datasets(self) -> list[dict]:
        data_dir = Path(get_settings().DATA_DIR) / "annotations"
        examples: list[dict] = []
        for fname in ("hand_annotated.json", "ami_icsi_sample.json"):
            fpath = data_dir / fname
            if fpath.exists():
                examples.extend(json.loads(fpath.read_text(encoding="utf-8")))
        return examples

    async def run_full_evaluation(self, save_outputs: bool = True) -> EvaluationResultsOut:
        examples = self.load_datasets()
        if not examples:
            return EvaluationResultsOut(
                dataset_sources=[],
                total_examples=0,
                methods=[],
                ablations=[],
                markdown_table="No annotation datasets found.",
                csv_path="",
            )

        # Use deterministic MockLLMProvider for reproducible benchmark evaluation
        consensus_svc = ConsensusService(llm=MockLLMProvider())
        gold = [ex["gold_label"] for ex in examples]
        sources = sorted({ex.get("source", "unknown") for ex in examples})

        method_results: list[MethodMetrics] = []
        method_f1_map: dict[str, float] = {}

        for method in ("rule_based", "single_prompt_llm", "verimeet_full"):
            preds: list[str] = []
            for ex in examples:
                segs = [
                    _SegObj(
                        segment_index=s["segment_index"],
                        speaker=s["speaker"],
                        start_time=float(s.get("start_time", 0.0)),
                        end_time=float(s.get("start_time", 0.0)) + 5.0,
                        text=s["text"],
                    )
                    for s in ex["segments"]
                ]
                res = await consensus_svc.analyze_decision(
                    decision_statement=ex["decision_statement"],
                    decision_segment_index=ex["decision_segment_index"],
                    segments=segs,
                    method=method,
                )
                preds.append(res.consensus_label)

            metrics = self._compute_metrics(method, gold, preds)
            method_results.append(metrics)
            method_f1_map[method] = metrics.f1_macro

        # Ablation study on verimeet_full
        full_f1 = method_f1_map.get("verimeet_full", 0.0)
        ablation_components = [
            "objection_resolution_ratio",
            "distinct_agreeing_speakers",
            "speaker_participation_coverage",
            "low_hedging_bonus",
        ]
        ablations: list[AblationResult] = []
        for comp in ablation_components:
            preds = []
            for ex in examples:
                segs = [
                    _SegObj(
                        segment_index=s["segment_index"],
                        speaker=s["speaker"],
                        start_time=float(s.get("start_time", 0.0)),
                        end_time=float(s.get("start_time", 0.0)) + 5.0,
                        text=s["text"],
                    )
                    for s in ex["segments"]
                ]
                res = await consensus_svc.analyze_decision(
                    decision_statement=ex["decision_statement"],
                    decision_segment_index=ex["decision_segment_index"],
                    segments=segs,
                    method="verimeet_full",
                    disable_components=[comp],
                )
                preds.append(res.consensus_label)
            m = self._compute_metrics(f"ablate_{comp}", gold, preds)
            ablations.append(
                AblationResult(
                    ablated_component=comp,
                    f1_macro=m.f1_macro,
                    f1_delta=round(m.f1_macro - full_f1, 4),
                    cohens_kappa=m.cohens_kappa,
                )
            )

        md_table = self._build_markdown_table(method_results, ablations)
        csv_path = ""
        if save_outputs:
            out_dir = Path(get_settings().DATA_DIR) / "evaluation_outputs"
            out_dir.mkdir(parents=True, exist_ok=True)
            csv_file = out_dir / "consensus_benchmark.csv"
            md_file = out_dir / "consensus_benchmark.md"
            self._write_csv(csv_file, method_results, ablations)
            md_file.write_text(md_table, encoding="utf-8")
            csv_path = str(csv_file)

        return EvaluationResultsOut(
            dataset_sources=sources,
            total_examples=len(examples),
            methods=method_results,
            ablations=ablations,
            markdown_table=md_table,
            csv_path=csv_path,
        )

    @staticmethod
    def _compute_metrics(method: str, gold: list[str], preds: list[str]) -> MethodMetrics:
        p, r, f1, _ = precision_recall_fscore_support(
            gold, preds, labels=LABELS, average="macro", zero_division=0
        )
        kappa = cohen_kappa_score(gold, preds, labels=LABELS)
        acc = accuracy_score(gold, preds)
        cm = confusion_matrix(gold, preds, labels=LABELS).tolist()
        return MethodMetrics(
            method=method,
            precision=round(float(p), 4),
            recall=round(float(r), 4),
            f1_macro=round(float(f1), 4),
            cohens_kappa=round(float(kappa), 4),
            accuracy=round(float(acc), 4),
            sample_count=len(gold),
            labels=LABELS,
            confusion_matrix=cm,
        )

    @staticmethod
    def _build_markdown_table(
        methods: list[MethodMetrics], ablations: list[AblationResult]
    ) -> str:
        lines = [
            "### Consensus Integrity Benchmark",
            "| Method | Precision | Recall | Macro F1 | Cohen's Kappa | Accuracy |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for m in methods:
            lines.append(
                f"| `{m.method}` | {m.precision:.3f} | {m.recall:.3f} | **{m.f1_macro:.3f}** | {m.cohens_kappa:.3f} | {m.accuracy:.3f} |"
            )
        lines.extend(
            [
                "",
                "### Component Ablation Study (VeriMeet Full)",
                "| Disabled Component | Macro F1 | Delta vs Full | Cohen's Kappa |",
                "|---|---:|---:|---:|",
            ]
        )
        for ab in ablations:
            lines.append(
                f"| `{ab.ablated_component}` | {ab.f1_macro:.3f} | {ab.f1_delta:+.3f} | {ab.cohens_kappa:.3f} |"
            )
        return "\n".join(lines)

    @staticmethod
    def _write_csv(
        path: Path, methods: list[MethodMetrics], ablations: list[AblationResult]
    ) -> None:
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["kind", "name", "precision", "recall", "f1_macro", "cohens_kappa", "accuracy", "f1_delta"])
            for m in methods:
                writer.writerow(["method", m.method, m.precision, m.recall, m.f1_macro, m.cohens_kappa, m.accuracy, 0.0])
            for ab in ablations:
                writer.writerow(["ablation", ab.ablated_component, "", "", ab.f1_macro, ab.cohens_kappa, "", ab.f1_delta])
