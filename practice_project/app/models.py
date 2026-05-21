from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import JSON, Enum as SAEnum, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class JobType(str, Enum):
    WORD_STATS = "WORD_STATS"
    WORD_STATS_COMPARE = "WORD_STATS_COMPARE"


class JobStatus(str, Enum):
    PENDING = "PENDING"
    DONE = "DONE"
    FAILED = "FAILED"


json_type = JSON().with_variant(JSONB, "postgresql")


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    type: Mapped[JobType] = mapped_column(SAEnum(JobType, native_enum=False), nullable=False)
    payload: Mapped[dict[str, Any] | None] = mapped_column(json_type, nullable=True)
    status: Mapped[JobStatus] = mapped_column(
        SAEnum(JobStatus, native_enum=False),
        nullable=False,
        default=JobStatus.PENDING,
    )
    result: Mapped[dict[str, Any] | None] = mapped_column(json_type, nullable=True)
