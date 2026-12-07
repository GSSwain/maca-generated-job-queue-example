import time
import logging
from typing import Dict, Callable, Any, Optional

from src.job_queue.manager import JobManager
from src.job_queue.models import Job, JobStatus
from src.job_queue.limiter import TokenBucket
from src.job_queue.exceptions import JobExecutionError, RateLimitExceeded

# Setup basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Worker:
    """
    The Worker class is responsible for polling the JobManager for new jobs,
    checking against the TokenBucket rate limiter, and executing the 
    corresponding callback for each job.
    """

    def __init__(self, manager: JobManager, interval: float = 1.0):
        """
        Initializes the Worker.

        Args:
            manager: The JobManager instance used to interact with the job queue.
            interval: The time (in seconds) to sleep between polling attempts.
        """
        self.manager = manager
        self.interval = interval
        self._running = False

    def run(self, callback_map: Dict[str, Callable[[Dict[str, Any]], Any]]) -> None:
        """
        Starts the worker loop. The worker will continuously poll for jobs,
        check the rate limiter, and execute the mapped callback.

        Args:
            callback_map: A dictionary mapping job types (from payload) 
                           to their respective executable functions.
        """
        self._running = True
        logger.info("Worker started.")

        try:
            while self._running:
                # 1. Try to dequeue a job from the manager
                job: Optional[Job] = self.manager.dequeue()

                if job is None:
                    # No job available at this time
                    time.sleep(self.interval)
                    continue

                # 2. Check the rate limiter before processing
                if not self.manager.limiter.consume(1.0):
                    # Rate limit hit, wait and try again later
                    logger.warning(f"Rate limit hit. Skipping job {job.id} for now.")
                    time.sleep(self.interval)
                    continue

                # 3. Process the job
                try:
                    # Update status to PROCESSING
                    self.manager.update_status(job.id, JobStatus.PROCESSING)
                    
                    # Identify the callback based on the 'type' key in the payload
                    job_type = job.payload.get("type")
                    if not job_type or job_type not in callback_map:
                        raise JobExecutionError(f"No callback registered for type: {job_type}")

                    callback = callback_map[job_type]
                    
                    # Execute the user-provided callback
                    callback(job.payload)

                    # If successful, update to COMPLETED
                    self.manager.update_status(job.id, JobStatus.COMPLETED)
                    logger.info(f"Successfully processed job {job.id}")

                except Exception as e:
                    # Log the error and trigger the manager's failure handling (backoff/retry)
                    logger.error(f"Error executing job {job.id}: {e}")
                    self.manager.handle_failure(job.id, e)

        except KeyboardInterrupt:
            logger.info("Worker interrupted by user.")
        finally:
            self._running = False
            logger.info("Worker shut down.")

    def stop(self) -> None:
        """Stops the worker loop gracefully."""
        self._running = False