import unittest
from datetime import datetime
from src.job_queue.models import Job, JobStatus

class TestJobModels(unittest.TestCase):
    """Unit tests for the Job model and JobStatus enum."""

    def test_job_status_enum_values(self):
        """Verify that JobStatus enum contains the correct expected states."""
        expected_statuses = {
            "PENDING",
            "PROCESSING",
            "COMPLETED",
            "FAILED"
        }
        actual_statuses = {status.value for status in JobStatus}
        self.assertEqual(actual_statuses, expected_statuses)

    def test_job_dataclass_initialization(self):
        """Verify that the Job dataclass correctly initializes with all required fields."""
        payload = {"task_id": 123, "action": "send_email"}
        next_run = datetime(2023, 10, 27, 12, 0, 0)
        
        job = Job(
            id=1,
            payload=payload,
            status=JobStatus.PENDING,
            retry_count=0,
            max_retries=3,
            next_run_at=next_run
        )

        self.assertEqual(job.id, 1)
        self.assertEqual(job.payload, payload)
        self.assertEqual(job.status, JobStatus.PENDING)
        self.assertEqual(job.retry_count, 0)
        self.assertEqual(job.max_retries, 3)
        self.assertEqual(job.next_run_at, next_run)

    def test_job_immutability_and_updates(self):
        """Verify that Job attributes can be updated (standard dataclass behavior)."""
        job = Job(
            id=10,
            payload={"key": "value"},
            status=JobStatus.PENDING,
            retry_count=0,
            max_retries=5,
            next_run_at=datetime.now()
        )

        # Simulate status transition
        job.status = JobStatus.PROCESSING
        self.assertEqual(job.status, JobStatus.PROCESSING)

        # Simulate retry increment
        job.retry_count += 1
        self.assertEqual(job.retry_count, 1)

    def test_job_payload_flexibility(self):
        """Ensure the payload can hold various dictionary types (integers, lists, nested dicts)."""
        complex_payload = {
            "user_id": 999,
            "tags": ["urgent", "billing"],
            "metadata": {"ip": "127.0.0.1", "retry_limit": 2}
        }
        job = Job(
            id=50,
            payload=complex_payload,
            status=JobStatus.PENDING,
            retry_count=0,
            max_retries=3,
            next_run_at=datetime.now()
        )
        self.assertEqual(job.payload["tags"][1], "billing")
        self.assertEqual(job.payload["metadata"]["ip"], "127.0.0.1")

if __name__ == "__main__":
    unittest.main()