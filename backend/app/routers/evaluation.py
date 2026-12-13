from fastapi import APIRouter
from app.schemas.evaluation import EvaluationResultsOut
from app.services.evaluation_service import EvaluationService

router = APIRouter(prefix="/evaluation", tags=["evaluation"])


@router.get("/results", response_model=EvaluationResultsOut)
async def get_evaluation_results():
    """Run/return benchmark metrics across AMI/ICSI + hand-annotated datasets."""
    return await EvaluationService().run_full_evaluation(save_outputs=True)
