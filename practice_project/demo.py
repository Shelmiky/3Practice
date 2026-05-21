import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from app.executor import execute
from app.database import build_engine, build_session_factory, create_schema
from app.handlers.word_stats import build_word_stats
from app.models import Job, JobStatus, JobType
from app.repository import JobRepository


def main() -> None:
    engine = build_engine()
    create_schema(engine)
    session_factory = build_session_factory(engine)

    with session_factory() as session:
        repository = JobRepository(session)

        left_job = repository.add(
            Job(
                type=JobType.WORD_STATS,
                status=JobStatus.DONE,
                result=build_word_stats(
                    "https://pydantic.dev/",
                    "Pydantic and logfire make agent work more readable with end to end validation.",
                ),
            )
        )
        right_job = repository.add(
            Job(
                type=JobType.WORD_STATS,
                status=JobStatus.DONE,
                result=build_word_stats(
                    "https://www.python.org/",
                    "Python docs and community events make the language more useful for developers.",
                ),
            )
        )

        compare_job = repository.add(
            Job(
                type=JobType.WORD_STATS_COMPARE,
                payload={
                    "left_job_id": str(left_job.id),
                    "right_job_id": str(right_job.id),
                },
            )
        )

        execute(compare_job, repository)
        print(json.dumps(compare_job.result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
