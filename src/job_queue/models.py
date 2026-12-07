from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Dict

class JobStatus(Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

@dataclass
class Job:
    """
    Represents a unit of work in the queue.
    
    Attributes:
        id: Unique identifier for the job.
        payload: Dictionary containing the data needed to execute the job.
        status: The current lifecycle state of the job.
        retry_count: Number of times the job has been attempted.
        max_retries: Maximum allowed retries before moving to FAILED status.
        next_run_at: The timestamp after which the job is eligible for execution.
    """
    id: int
    payload: Dict[str, Any]
    status: JobStatus
    retry_count: int
    max_retries: int
    next_run_at: datetime