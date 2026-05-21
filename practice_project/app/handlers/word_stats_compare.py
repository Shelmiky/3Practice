from typing import Any
from uuid import UUID

from ..errors import PermanentJobError
from ..models import Job, JobStatus, JobType
from ..repository import JobRepository


def validate_payload(payload: dict[str, Any] | None) -> tuple[UUID, UUID]:
    if payload is None:
        raise PermanentJobError("WORD_STATS_COMPARE requires payload")
    if not isinstance(payload, dict):
        raise PermanentJobError("WORD_STATS_COMPARE payload must be a dict")

    if "left_job_id" not in payload:
        raise PermanentJobError("WORD_STATS_COMPARE requires left_job_id")
    if "right_job_id" not in payload:
        raise PermanentJobError("WORD_STATS_COMPARE requires right_job_id")

    left_job_id = _parse_uuid(payload["left_job_id"], "left_job_id")
    right_job_id = _parse_uuid(payload["right_job_id"], "right_job_id")

    if left_job_id == right_job_id:
        raise PermanentJobError("left_job_id and right_job_id must differ")

    return left_job_id, right_job_id


def compare_word_stats(
    repository: JobRepository,
    left_job_id: UUID,
    right_job_id: UUID,
) -> dict[str, object]:
    left_job = _load_source_job(repository, left_job_id, "Left")
    right_job = _load_source_job(repository, right_job_id, "Right")

    left_words = set(left_job.result["top_words"])
    right_words = set(right_job.result["top_words"])

    return {
        "left_job_id": str(left_job.id),
        "right_job_id": str(right_job.id),
        "left_url": left_job.result.get("url"),
        "right_url": right_job.result.get("url"),
        "common_words": sorted(left_words & right_words),
        "left_only": sorted(left_words - right_words),
        "right_only": sorted(right_words - left_words),
    }


def handle_word_stats_compare(job: Job, repository: JobRepository) -> dict[str, object]:
    left_job_id, right_job_id = validate_payload(job.payload)
    return compare_word_stats(repository, left_job_id, right_job_id)


def _parse_uuid(value: object, field_name: str) -> UUID:
    try:
        return UUID(str(value))
    except (TypeError, ValueError, AttributeError) as exc:
        raise PermanentJobError(f"{field_name} must be a UUID") from exc


def _load_source_job(repository: JobRepository, job_id: UUID, label: str) -> Job:
    job = repository.get(job_id)
    if job is None:
        raise PermanentJobError(f"{label} source job not found")
    if job.type is not JobType.WORD_STATS:
        raise PermanentJobError(f"{label} source job must have type WORD_STATS")
    if job.status is not JobStatus.DONE:
        raise PermanentJobError(f"{label} source job must have status DONE")
    if not isinstance(job.result, dict):
        raise PermanentJobError(f"{label} source job result must be a dict")
    if not isinstance(job.result.get("top_words"), dict):
        raise PermanentJobError(f"{label} source job result must contain top_words dict")
    return job
