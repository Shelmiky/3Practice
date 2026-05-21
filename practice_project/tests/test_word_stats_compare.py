import unittest
from pathlib import Path
import sys
from uuid import uuid4

from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.errors import PermanentJobError
from app.executor import execute
from app.models import Base, Job, JobStatus, JobType
from app.repository import JobRepository


class WordStatsCompareTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.session = sessionmaker(bind=self.engine, expire_on_commit=False)()
        self.repository = JobRepository(self.session)
        self.left = self.repository.add(
            Job(
                type=JobType.WORD_STATS,
                status=JobStatus.DONE,
                result={
                    "url": "https://left.example/",
                    "top_words": {"alpha": 3, "beta": 2, "common": 1},
                },
            )
        )
        self.right = self.repository.add(
            Job(
                type=JobType.WORD_STATS,
                status=JobStatus.DONE,
                result={
                    "url": "https://right.example/",
                    "top_words": {"gamma": 4, "common": 2},
                },
            )
        )

    def tearDown(self) -> None:
        self.session.close()
        self.engine.dispose()

    def make_compare_job(self, payload=None) -> Job:
        return self.repository.add(Job(type=JobType.WORD_STATS_COMPARE, payload=payload))

    def test_successful_comparison(self) -> None:
        job = self.make_compare_job(
            {
                "left_job_id": str(self.left.id),
                "right_job_id": str(self.right.id),
            }
        )

        execute(job, self.repository)

        self.assertEqual(job.status, JobStatus.DONE)
        self.assertEqual(job.result["common_words"], ["common"])
        self.assertEqual(job.result["left_only"], ["alpha", "beta"])
        self.assertEqual(job.result["right_only"], ["gamma"])
        self.assertEqual(
            set(job.result),
            {
                "left_job_id",
                "right_job_id",
                "left_url",
                "right_url",
                "common_words",
                "left_only",
                "right_only",
            },
        )
        saved = self.repository.get(job.id)
        self.assertEqual(saved.status, JobStatus.DONE)
        self.assertEqual(saved.result, job.result)

    def test_payload_is_required(self) -> None:
        job = self.make_compare_job()
        with self.assertRaisesRegex(PermanentJobError, "requires payload"):
            execute(job, self.repository)

    def test_payload_must_be_dict(self) -> None:
        job = self.make_compare_job("invalid")
        with self.assertRaisesRegex(PermanentJobError, "payload must be a dict"):
            execute(job, self.repository)

    def test_left_job_id_is_required(self) -> None:
        job = self.make_compare_job({"right_job_id": str(self.right.id)})
        with self.assertRaisesRegex(PermanentJobError, "requires left_job_id"):
            execute(job, self.repository)

    def test_right_job_id_is_required(self) -> None:
        job = self.make_compare_job({"left_job_id": str(self.left.id)})
        with self.assertRaisesRegex(PermanentJobError, "requires right_job_id"):
            execute(job, self.repository)

    def test_job_ids_must_be_uuid(self) -> None:
        job = self.make_compare_job({"left_job_id": "bad", "right_job_id": str(self.right.id)})
        with self.assertRaisesRegex(PermanentJobError, "left_job_id must be a UUID"):
            execute(job, self.repository)

    def test_job_ids_must_differ(self) -> None:
        job = self.make_compare_job(
            {"left_job_id": str(self.left.id), "right_job_id": str(self.left.id)}
        )
        with self.assertRaisesRegex(PermanentJobError, "must differ"):
            execute(job, self.repository)

    def test_source_job_must_exist(self) -> None:
        job = self.make_compare_job(
            {"left_job_id": str(uuid4()), "right_job_id": str(self.right.id)}
        )
        with self.assertRaisesRegex(PermanentJobError, "Left source job not found"):
            execute(job, self.repository)

    def test_source_job_must_have_word_stats_type(self) -> None:
        self.left.type = JobType.WORD_STATS_COMPARE
        self.repository.save(self.left)
        job = self.make_compare_job(
            {"left_job_id": str(self.left.id), "right_job_id": str(self.right.id)}
        )
        with self.assertRaisesRegex(PermanentJobError, "must have type WORD_STATS"):
            execute(job, self.repository)

    def test_source_job_must_be_done(self) -> None:
        self.left.status = JobStatus.PENDING
        self.repository.save(self.left)
        job = self.make_compare_job(
            {"left_job_id": str(self.left.id), "right_job_id": str(self.right.id)}
        )
        with self.assertRaisesRegex(PermanentJobError, "must have status DONE"):
            execute(job, self.repository)

    def test_source_result_must_be_dict(self) -> None:
        self.left.result = None
        self.repository.save(self.left)
        job = self.make_compare_job(
            {"left_job_id": str(self.left.id), "right_job_id": str(self.right.id)}
        )
        with self.assertRaisesRegex(PermanentJobError, "result must be a dict"):
            execute(job, self.repository)

    def test_top_words_must_be_dict(self) -> None:
        self.left.result = {"url": "https://left.example/", "top_words": ["alpha"]}
        self.repository.save(self.left)
        job = self.make_compare_job(
            {"left_job_id": str(self.left.id), "right_job_id": str(self.right.id)}
        )
        with self.assertRaisesRegex(PermanentJobError, "top_words dict"):
            execute(job, self.repository)

    def test_right_source_job_must_exist(self) -> None:
        job = self.make_compare_job(
            {"left_job_id": str(self.left.id), "right_job_id": str(uuid4())}
        )
        with self.assertRaisesRegex(PermanentJobError, "Right source job not found"):
            execute(job, self.repository)

    def test_right_source_job_must_have_word_stats_type(self) -> None:
        self.right.type = JobType.WORD_STATS_COMPARE
        self.repository.save(self.right)
        job = self.make_compare_job(
            {"left_job_id": str(self.left.id), "right_job_id": str(self.right.id)}
        )
        with self.assertRaisesRegex(PermanentJobError, "must have type WORD_STATS"):
            execute(job, self.repository)

    def test_right_source_job_must_be_done(self) -> None:
        self.right.status = JobStatus.PENDING
        self.repository.save(self.right)
        job = self.make_compare_job(
            {"left_job_id": str(self.left.id), "right_job_id": str(self.right.id)}
        )
        with self.assertRaisesRegex(PermanentJobError, "must have status DONE"):
            execute(job, self.repository)

    def test_right_source_result_must_be_dict(self) -> None:
        self.right.result = None
        self.repository.save(self.right)
        job = self.make_compare_job(
            {"left_job_id": str(self.left.id), "right_job_id": str(self.right.id)}
        )
        with self.assertRaisesRegex(PermanentJobError, "result must be a dict"):
            execute(job, self.repository)

    def test_right_top_words_must_be_dict(self) -> None:
        self.right.result = {"url": "https://right.example/", "top_words": ["gamma"]}
        self.repository.save(self.right)
        job = self.make_compare_job(
            {"left_job_id": str(self.left.id), "right_job_id": str(self.right.id)}
        )
        with self.assertRaisesRegex(PermanentJobError, "top_words dict"):
            execute(job, self.repository)


if __name__ == "__main__":
    unittest.main()
