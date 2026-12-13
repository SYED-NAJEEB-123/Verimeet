import asyncio
from app.services.evaluation_service import EvaluationService


async def main() -> None:
    res = await EvaluationService().run_full_evaluation(save_outputs=True)
    print(f"Evaluated {res.total_examples} examples from {res.dataset_sources}")
    print(res.markdown_table)
    print(f"\nSaved CSV to: {res.csv_path}")


if __name__ == "__main__":
    asyncio.run(main())
