class JobQueueError(Exception):
    """Base exception for all job queue library errors."""
    pass

class RateLimitExceeded(JobQueueError):
    """Raised when a worker attempts to execute a job but the token bucket is empty."""
    pass

class PersistenceError(JobQueueError):
    """Raised when an SQLite operation fails."""
    pass

class JobExecutionError(JobQueueError):
    """Raised when a job's callable fails."""
    pass