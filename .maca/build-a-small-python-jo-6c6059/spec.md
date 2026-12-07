# Technical Specification: Python Job Queue Library with SQLite & Token-Bucket Rate Limiting

## Project Overview
The goal is to build a lightweight, thread-safe Python library for managing a persistent job queue. The system will store jobs in an SQLite database, provide a Token-Bucket algorithm for rate limiting, and automatically handle job retries using backoff logic.

## Technology Stack
- **Language**: Python 3.12+
- **Database**: `sqlite3` (Standard Library)
- **Build System**: `setuptools` or `hatchling` (via `pyproject.toml`)
- **Concurrency**: `threading` module for worker execution.

## Public Interfaces & Integration Contracts

### `src.job_queue.exceptions`
- `JobQueueError(Exception)`: Base exception for all library errors.
- `RateLimitExceeded(JobQueueError)`: Raised when a worker attempts to execute a job but the token bucket is empty.
- `PersistenceError(JobQueueError)`: Raised when SQLite operations fail.
- `JobExecutionError(JobQueueError)`: Raised when a job's callable fails.

### `src.job_queue.models`
- `JobStatus(Enum)`: `PENDING`, `PROCESSING`, `COMPLETED`, `FAILED`.
- `Job(dataclass)`: 
    - `id: int`
    - `payload: dict`
    - `status: JobStatus`
    - `retry_count: int`
    - `max_retries: int`
    - `next_run_at: datetime`

### `src.job_queue.limiter`
- `class TokenBucket`:
    - `__init__(capacity: float, refill_rate: float)`: Initializes the bucket.
    - `consume(amount: float = 1.0) -> bool`: Returns `True` if tokens are available and consumed, `False` otherwise.
    - `_refill()`: Internal method to update token count based on elapsed time.

### `src.job_queue.manager`
- `class JobManager`:
    - `__init__(db_path: str, limiter: TokenBucket)`: Initializes DB connection and rate limiter.
    - `enqueue(payload: dict, max_retries: int = 3) -> int`: Adds a job to the DB and returns the new Job ID.
    - `dequeue() -> Optional[Job]`: Retrieves a `PENDING` job where `next_run_at <= now()`.
    - `update_status(job_id: int, status: JobStatus) -> None`: Updates the job state.
    - `handle_failure(job_id: int, error: Exception) -> None`: Calculates backoff and updates the job to `FAILED` or schedules a retry.

### `src.job_queue.worker`
- `class Worker`:
    - `__init__(manager: JobManager, interval: float = 1.0)`: Initializes worker with a polling interval.
    - `run(callback_map: dict) -> None`: Main loop that polls the manager, checks the limiter, and executes the callback.

---

## Implementation Tasks

- **T1**: Project Scaffolding [COMPLEXITY: SIMPLE] [DEPENDS: none] [FILES: .python-version, .gitignore, pyproject.toml, README.md]
  Initialize the project structure, specify Python 3.12, and configure `pyproject.toml` with `setuptools` as the build backend.

- **T2**: Exception and Model Definitions [COMPLEXITY: SIMPLE] [DEPENDS: T1] [FILES: src/job_queue/exceptions.py, src/job_queue/models.py]
  Define `JobStatus` enum, `Job` dataclass, and custom exception classes (`JobQueueError`, `RateLimitExceeded`, etc.).

- **T3**: Token Bucket Limiter [COMPLEXITY: SIMPLE] [DEPENDS: T2] [FILES: src/job_queue/limiter.py]
  Implement the `TokenBucket` class with thread-safe token consumption and time-based refills.

- **T4**: Database Persistence Layer [COMPLEXITY: MEDIUM] [DEPENDS: T2] [FILES: src/job_queue/manager.py]
  Implement SQLite connection management and CRUD operations for the `Job` model within the `JobManager`.

- **T5**: Job Manager Core Logic [COMPLEXITY: MEDIUM] [DEPENDS: T3, T4] [FILES: src/job_queue/manager.py]
  Implement `enqueue`, `dequeue` (with `next_run_at` filtering), and the retry logic (exponential backoff calculation) inside `JobManager`.

- **T6**: Worker Engine [COMPLEXITY: MEDIUM] [DEPENDS: T5] [FILES: src/job_queue/worker.py]
  Implement the `Worker` class to poll the `JobManager`, interact with the `TokenBucket`, and execute user-provided callbacks while handling exceptions.

- **T7**: Package Initialization [COMPLEXITY: SIMPLE] [DEPENDS: T1] [FILES: src/job_queue/__init__.py]
  Expose the primary classes (`JobManager`, `Worker`, `TokenBucket`) and exceptions at the package level for easier imports.

---

## Architecture & Constraints
1.  **Thread Safety**: The `TokenBucket` must use `threading.Lock` to ensure that concurrent worker threads do not cause race conditions during token consumption.
2.  **SQLite Concurrency**: Since SQLite handles concurrent reads well but has limitations on concurrent writes, the `JobManager` should use a single connection or a thread-safe wrapper to prevent "database is locked" errors during high-frequency updates.
3.  **Retry Logic**: The `handle_failure` method should implement an exponential backoff: `next_run_at = now() + (2 ** retry_count)`.
4.  **Polling**: The `Worker` should use a non-blocking `dequeue` approach or a small sleep interval to avoid high CPU usage while polling for jobs.
5.  **Persistence**: Every state transition (`PENDING` -> `PROCESSING` -> `COMPLETED/FAILED`) must be committed to the SQLite database immediately to ensure durability.

## Automated Testing Specification

**Test command:** `python -m unittest discover -s . -v`

### Test Matrix

| Component | Test Category | Scenario | Expected Outcome |
| :--- | :--- | :--- | :--- |
| **TokenBucket** | Unit | Consume tokens faster than refill rate | Returns `False` when empty; prevents over-consumption. |
| **TokenBucket** | Unit | Refill logic over elapsed time | Tokens increase correctly based on `refill_rate` and `capacity`. |
| **TokenBucket** | Concurrency | Multiple threads consuming tokens | No race conditions; total tokens consumed matches successful `True` returns. |
| **JobManager** | Unit | Enqueue & Dequeue (Happy Path) | Job is persisted and retrieved with correct payload/status. |
| **JobManager** | Unit | Retry logic (Backoff) | `next_run_at` increments correctly using `2 ** retry_count`. |
| **JobManager** | Unit | Max retries exceeded | Job status moves to `FAILED` and is not queued for further retries. |
| **JobManager** | Integration | SQLite Persistence | Verify data remains in DB after process restart (using `:memory:` or temp file). |
| **Worker** | Integration | Successful execution | Worker polls, consumes token, calls callback, updates status to `COMPLETED`. |
| **Worker** | Integration | Rate limit hit | Worker skips job or waits when `TokenBucket` returns `False`. |
| **Worker** | Integration | Execution failure | Worker catches exception, calls `handle_failure`, and updates DB. |
| **System** | Edge Case | Empty queue | Worker polls gracefully without crashing or high CPU usage. |
| **System** | Edge Case | Invalid payloads | `enqueue` raises `JobQueueError` for malformed data. |

### Testability Requirements

To ensure the code is deterministically testable, the Coder must adhere to the following:

1.  **Dependency Injection**: 
    *   The `JobManager` must accept a `db_connection` or a `Repository` object in its constructor to allow mocking the SQLite layer.
    *   The `Worker` must accept a `JobManager` and `TokenBucket` instance as injected dependencies.
2.  **Time Mocking**: 
    *   The `TokenBucket` and `JobManager` (for backoff calculations) must not call `time.time()` or `datetime.now()` directly. They should accept an optional `clock` function or use a provider that can be mocked to simulate time passage.
3.  **Database Isolation**: 
    *   The library must support a connection string/path. Tests should use `:memory:` for fast unit tests and a temporary file for integration tests.
4.  **No Global State**: 
    *   Avoid global singletons for the `TokenBucket` or `JobManager`. All state must be encapsulated within instances to allow parallel test execution.
5.  **Pure Logic Separation**: 
    *   The retry backoff calculation must be a pure function (or a method on a logic class) that can be tested independently of the database or worker loop.
6.  **Callback Mocking**: 
    *   The `Worker` must take a `callback_map` where the values are callables, allowing the use of `unittest.mock.Mock` to verify execution and capture arguments.
