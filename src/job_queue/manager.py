import sqlite3
import json
from datetime import datetime, timedelta
from typing import Optional
from src.job_queue.models import Job, JobStatus
from src.job_queue.exceptions import PersistenceError
from src.job_queue.limiter import TokenBucket

class JobManager:
    """
    Handles the persistence and lifecycle of jobs using an SQLite database.
    Provides CRUD operations and serves as the primary interface for the worker.
    """

    def __init__(self, db_path: str, limiter: TokenBucket):
        """
        Initializes the JobManager with a database path and a rate limiter.

        Args:
            db_path: Filesystem path to the SQLite database file.
            limiter: An instance of TokenBucket to enforce rate limits.
        """
        self.db_path = db_path
        self.limiter = limiter
        self._initialize_db()

    def _initialize_db(self) -> None:
        """Creates the jobs table if it does not already exist."""
        query = """
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            payload TEXT NOT NULL,
            status TEXT NOT NULL,
            retry_count INTEGER NOT NULL,
            max_retries INTEGER NOT NULL,
            next_run_at TIMESTAMP NOT NULL
        );
        """
        try:
            with self._get_connection() as conn:
                conn.execute(query)
        except sqlite3.Error as e:
            raise PersistenceError(f"Failed to initialize database: {e}")

    def _get_connection(self) -> sqlite3.Connection:
        """Returns a new SQLite connection with row factory set."""
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        return conn

    def enqueue(self, payload: dict, max_retries: int = 3) -> int:
        """
        Adds a new job to the database.

        Args:
            payload: The data for the job.
            max_retries: The maximum number of retry attempts allowed.

        Returns:
            The unique ID of the inserted job.
        """
        query = """
        INSERT INTO jobs (payload, status, retry_count, max_retries, next_run_at)
        VALUES (?, ?, ?, ?, ?)
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.execute(query, (
                    json.dumps(payload),
                    JobStatus.PENDING.value,
                    0,
                    max_retries,
                    datetime.now().isoformat()
                ))
                conn.commit()
                return cursor.lastrowid
        except (sqlite3.Error, TypeError) as e:
            raise PersistenceError(f"Failed to enqueue job: {e}")

    def dequeue(self) -> Optional[Job]:
        """
        Retrieves a PENDING job that is ready to be run.
        Uses the current timestamp to filter jobs whose next_run_at has passed.

        Returns:
            A Job object if available, else None.
        """
        query = """
        SELECT id, payload, status, retry_count, max_retries, next_run_at 
        FROM jobs 
        WHERE status = ? AND next_run_at <= ?
        LIMIT 1
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.execute(query, (
                    JobStatus.PENDING.value,
                    datetime.now().isoformat()
                ))
                row = cursor.fetchone()
                
                if row:
                    return Job(
                        id=row["id"],
                        payload=json.loads(row["payload"]),
                        status=JobStatus(row["status"]),
                        retry_count=row["retry_count"],
                        max_retries=row["max_retries"],
                        next_run_at=datetime.fromisoformat(row["next_run_at"])
                    )
                return None
        except (sqlite3.Error, ValueError) as e:
            raise PersistenceError(f"Failed to dequeue job: {e}")

    def update_status(self, job_id: int, status: JobStatus) -> None:
        """
        Updates the status of a specific job.

        Args:
            job_id: The unique ID of the job.
            status: The new JobStatus to apply.
        """
        query = "UPDATE jobs SET status = ? WHERE id = ?"
        try:
            with self._get_connection() as conn:
                conn.execute(query, (status.value, job_id))
                conn.commit()
        except sqlite3.Error as e:
            raise PersistenceError(f"Failed to update status for job {job_id}: {e}")

    def handle_failure(self, job_id: int, error: Exception) -> None:
        """
        Handles a job failure by calculating exponential backoff and updating the 
        job state. If max retries are exceeded, the job is marked as FAILED.

        Args:
            job_id: The unique ID of the job.
            error: The exception that caused the failure.
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.execute(
                    "SELECT retry_count, max_retries FROM jobs WHERE id = ?", 
                    (job_id,)
                )
                row = cursor.fetchone()
                if not row:
                    return

                current_retries = row["retry_count"]
                max_retries = row["max_retries"]

                if current_retries >= max_retries:
                    # Max retries exceeded, move to FAILED status
                    conn.execute(
                        "UPDATE jobs SET status = ? WHERE id = ?",
                        (JobStatus.FAILED.value, job_id)
                    )
                else:
                    # Schedule retry with exponential backoff: 2 ** retry_count
                    new_retry_count = current_retries + 1
                    backoff_seconds = 2 ** current_retries
                    next_run_at = datetime.now() + timedelta(seconds=backoff_seconds)
                    
                    conn.execute(
                        """
                        UPDATE jobs 
                        SET status = ?, 
                            retry_count = ?, 
                            next_run_at = ? 
                        WHERE id = ?
                        """,
                        (
                            JobStatus.PENDING.value,
                            new_retry_count,
                            next_run_at.isoformat(),
                            job_id
                        )
                    )
                conn.commit()
        except sqlite3.Error as e:
            raise PersistenceError(f"Failed to handle failure for job {job_id}: {e}")