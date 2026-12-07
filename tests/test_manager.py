import unittest
import sqlite3
import json
import os
import tempfile
from datetime import datetime, timedelta
from typing import Dict, Any

from src.job_queue.manager import JobManager
from src.job_queue.models import Job, JobStatus
from src.job_queue.limiter import TokenBucket
from src.job_queue.exceptions import PersistenceError

class TestJobManager(unittest.TestCase):
    def setUp(self):
        # Create a temporary file for the SQLite database
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".db")
        # Mock limiter since JobManager requires it in __init__
        self.mock_limiter = TokenBucket(capacity=10, refill_rate=1)
        self.manager = JobManager(self.db_path, self.mock_limiter)

    def tearDown(self):
        # Close connection and remove temp file
        os.close(self.db_fd)
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_enqueue_success(self):
        """Test that a job is successfully persisted with correct initial state."""
        payload = {"task": "send_email", "user_id": 123}
        max_retries = 3
        
        job_id = self.manager.enqueue(payload, max_retries=max_retries)
        
        self.assertIsInstance(job_id, int)
        
        # Verify retrieval
        job = self.manager.dequeue()
        self.assertIsNotNone(job)
        self.assertEqual(job.id, job_id)
        self.assertEqual(job.payload, payload)
        self.assertEqual(job.status, JobStatus.PENDING)
        self.assertEqual(job.retry_count, 0)
        self.assertEqual(job.max_retries, max_retries)

    def test_dequeue_empty_queue(self):
        """Test that dequeue returns None when no PENDING jobs are available."""
        job = self.manager.dequeue()
        self.assertIsNone(job)

    def test_dequeue_future_job(self):
        """Test that jobs with a future next_run_at are not dequeued."""
        payload = {"task": "delayed"}
        job_id = self.manager.enqueue(payload)
        
        # Manually update the job to a future time
        future_time = (datetime.now() + timedelta(days=1)).isoformat()
        with self.manager._get_connection() as conn:
            conn.execute(
                "UPDATE jobs SET next_run_at = ? WHERE id = ?",
                (future_time, job_id)
            )
            conn.commit()
            
        job = self.manager.dequeue()
        self.assertIsNone(job)

    def test_update_status(self):
        """Test updating a job's status correctly."""
        payload = {"task": "status_test"}
        job_id = self.manager.enqueue(payload)
        
        self.manager.update_status(job_id, JobStatus.PROCESSING)
        
        # Verify via DB directly since dequeue only returns PENDING
        with self.manager._get_connection() as conn:
            cursor = conn.execute("SELECT status FROM jobs WHERE id = ?", (job_id,))
            row = cursor.fetchone()
            self.assertEqual(row[0], JobStatus.PROCESSING.value)

    def test_handle_failure_with_backoff(self):
        """Test that handle_failure applies exponential backoff and increments retry count."""
        payload = {"task": "fail_test"}
        job_id = self.manager.enqueue(payload, max_retries=3)
        
        # Simulate first failure
        self.manager.handle_failure(job_id, Exception("Simulated error"))
        
        # Verification: Query DB directly because handle_failure might put it in a state
        # that dequeue() skips (next_run_at > now), or we just want to verify persistence.
        with self.manager._get_connection() as conn:
            cursor = conn.execute("SELECT retry_count, next_run_at, status FROM jobs WHERE id = ?", (job_id,))
            row = cursor.fetchone()
            retry_count, next_run_at_str, status = row
            
            self.assertEqual(retry_count, 1)
            self.assertEqual(status, JobStatus.PENDING.value)
            
            next_run_at = datetime.fromisoformat(next_run_at_str)
            now = datetime.now()
            # Expected backoff is 2^0 = 1 second
            self.assertGreaterEqual(next_run_at, now)
            self.assertLessEqual(next_run_at, now + timedelta(seconds=2))

    def test_handle_failure_max_retries_exceeded(self):
        """Test that job moves to FAILED status when max retries are reached."""
        payload = {"task": "max_retry_test"}
        max_retries = 2
        job_id = self.manager.enqueue(payload, max_retries=max_retries)
        
        # Simulate 2 failures
        # Failure 1: retry_count 0 -> 1
        self.manager.handle_failure(job_id, Exception("Err 1"))
        # Failure 2: retry_count 1 -> 2
        self.manager.handle_failure(job_id, Exception("Err 2"))
        
        # Third call: retry_count 2 (>= max_retries 2) -> status = FAILED
        self.manager.handle_failure(job_id, Exception("Err 3"))
        
        with self.manager._get_connection() as conn:
            cursor = conn.execute("SELECT status FROM jobs WHERE id = ?", (job_id,))
            row = cursor.fetchone()
            self.assertEqual(row[0], JobStatus.FAILED.value)

    def test_persistence_error_on_invalid_db(self):
        """Test that PersistenceError is raised if database operations fail."""
        # Simulating an invalid path that causes sqlite3.OperationalError
        with self.assertRaises(PersistenceError):
            bad_manager = JobManager("/invalid/path/to/db", self.mock_limiter)

if __name__ == "__main__":
    unittest.main()