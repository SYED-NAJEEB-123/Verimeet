from pydantic import BaseModel


class MethodMetrics(BaseModel):
    method: str
    precision: float
    recall: float
    f1_macro: float
    cohens_kappa: float
    accuracy: float
    sample_count: int
    labels: list[str]
    confusion_matrix: list[list[int]]


class AblationResult(BaseModel):
    ablated_component: str
    f1_macro: float
    f1_delta: float
    cohens_kappa: float


class EvaluationResultsOut(BaseModel):
    dataset_sources: list[str]
    total_examples: int
    methods: list[MethodMetrics]
    ablations: list[AblationResult]
    markdown_table: str
    csv_path: str
