import unittest
import time
import threading
from unittest.mock import MagicMock
from datetime import datetime
from typing import Dict, Any

from src.job_queue.worker import Worker
from src.job_queue.manager import JobManager
from src.job_queue.models import Job, JobStatus
from src.job_queue.limiter import TokenBucket
from src.job_queue.exceptions import JobExecutionError

class TestWorker(unittest.TestCase):
    def setUp(self):
        # Mock the JobManager to isolate Worker logic
        self.mock_manager = MagicMock(spec=JobManager)
        # Mock the limiter used by the manager
        self.mock_limiter = MagicMock(spec=TokenBucket)
        self.mock_manager.limiter = self.mock_limiter
        
        # Initialize worker with a small interval for testing
        self.worker = Worker(manager=self.mock_manager, interval=0.01)

    def test_worker_run_success_path(self):
        """Test that a worker successfully processes a job when all conditions are met."""
        payload = {"type": "send_email", "to": "test@example.com"}
        job = Job(
            id=1,
            payload=payload,
            status=JobStatus.PENDING,
            retry_count=0,
            max_retries=3,
            next_run_at=datetime.now()
        )
        
        # First call to dequeue returns the job, second returns None to break the loop
        # We use a side_effect to handle the loop exit logic
        self.mock_manager.dequeue.side_effect = [job, None]
        self.mock_limiter.consume.return_value = True
        
        callback_map = {
            "send_email": lambda p: None
        }

        # Use a thread to run the worker so we can stop it
        worker_thread = threading.Thread(target=self.worker.run, args=(callback_map,))
        worker_thread.start()
        
        # Give it a moment to process
        time.sleep(0.2)
        self.worker.stop()
        worker_thread.join(timeout=1.0)

        # Assertions
        self.mock_manager.update_status.assert_any_call(1, JobStatus.PROCESSING)
        self.mock_manager.update_status.assert_any_call(1, JobStatus.COMPLETED)
        self.mock_limiter.consume.assert_called_with(1.0)

    def test_worker_rate_limit_hit(self):
        """Test that the worker skips processing and sleeps when the rate limiter returns False."""
        payload = {"type": "task"}
        job = Job(
            id=1,
            payload=payload,
            status=JobStatus.PENDING,
            retry_count=0,
            max_retries=3,
            next_run_at=datetime.now()
        )
        
        self.mock_manager.dequeue.side_effect = [job, None]
        # Simulate rate limit hit
        self.mock_limiter.consume.return_value = False

        callback_map = {"task": lambda p: None}

        worker_thread = threading.Thread(target=self.worker.run, args=(callback_map,))
        worker_thread.start()
        
        time.sleep(0.2)
        self.worker.stop()
        worker_thread.join(timeout=1.0)

        # Verify that update_status was never called because rate limit was hit
        # Note: manager.dequeue() was called, but update_status should be skipped.
        self.mock_manager.update_status.assert_not_called()

    def test_worker_execution_failure(self):
        """Test that a worker catches an exception and calls handle_failure on the manager."""
        payload = {"type": "fail_task"}
        job = Job(
            id=99,
            payload=payload,
            status=JobStatus.PENDING,
            retry_count=0,
            max_retries=3,
            next_run_at=datetime.now()
        )
        
        self.mock_manager.dequeue.side_effect = [job, None]
        self.mock_limiter.consume.return_value = True
        
        # Define a callback that raises an exception
        def failing_callback(p):
            raise ValueError("Execution failed")

        callback_map = {"fail_task": failing_callback}

        worker_thread = threading.Thread(target=self.worker.run, args=(callback_map,))
        worker_thread.start()
        
        time.sleep(0.2)
        self.worker.stop()
        worker_thread.join(timeout=1.0)

        # Verify that handle_failure was called with the exception
        self.mock_manager.handle_failure.assert_called_once()
        args, _ = self.mock_manager.handle_failure.call_args
        self.assertEqual(args[0], 99)
        self.assertIsInstance(args[1], ValueError)

    def test_worker_missing_callback(self):
        """Test that worker raises JobExecutionError if the job type is not in the callback map."""
        payload = {"type": "unknown_type"}
        job = Job(
            id=5,
            payload=payload,
            status=JobStatus.PENDING,
            retry_count=0,
            max_retries=3,
            next_run_at=datetime.now()
        )
        
        self.mock_manager.dequeue.side_effect = [job, None]
        self.mock_limiter.consume.return_value = True
        
        # Empty callback map
        callback_map = {}

        worker_thread = threading.Thread(target=self.worker.run, args=(callback_map,))
        worker_thread.start()
        
        time.sleep(0.2)
        self.worker.stop()
        worker_thread.join(timeout=1.0)

        # Verify that handle_failure was called due to JobExecutionError
        self.mock_manager.handle_failure.assert_called_once()
        args, _ = self.mock_manager.handle_failure.call_args
        self.assertIsInstance(args[1], JobExecutionError)

if __name__ == "__main__":
    unittest.main()