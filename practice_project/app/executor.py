from .errors import PermanentJobError
from .handlers.word_stats_compare import handle_word_stats_compare
from .models import Job, JobStatus, JobType
from .repository import JobRepository


def execute(job: Job, repository: JobRepository) -> Job:
    if job.type is JobType.WORD_STATS_COMPARE:
        job.result = handle_word_stats_compare(job, repository)
        job.status = JobStatus.DONE
        return repository.save(job)

    raise PermanentJobError(f"Unsupported job type: {job.type}")
