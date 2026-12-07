# Implementation Plan: Python Job Queue Library with SQLite & Token-Bucket Rate Limiting

This plan outlines the steps to build a robust, persistent job queue library in Python. The library will manage job states, enforce rate limits using the token-bucket algorithm, and handle automatic retries for failed tasks.

## Project Structure
```text
.
├── .python-version
├── .gitignore
├── pyproject.toml
├── README.md
├── src/
│   └── job_queue/
│       ├── __init__.py
│       ├── exceptions.py
│       ├── limiter.py
│       ├── models.py
│       ├── manager.py
│       └── worker.py
└── tests/
    ├── __init__.py
    ├── test_limiter.py
    ├── test_manager.py
    └── test_worker.py
```

## Implementation Steps

### Phase 1: Project Initialization & Configuration
1. **Initialize Project Environment**: Create the project root and basic configuration files to define dependencies and Python version.
2. **Define Project Metadata**: Setup `pyproject.toml` to handle build system requirements and library metadata.

- [NEW] `.python-version`
- [NEW] `.gitignore`
- [NEW] `pyproject.toml`
- [NEW] `README.md`

### Phase 2: Data Persistence Layer (SQLite)
3. **Define Job Schema**: Create a model to represent a Job, including fields for `id`, `payload`, `status` (pending, processing, completed, failed), `retry_count`, `max_retries`, and `next_run_at`.
4. **Database Connection Management**: Implement a lightweight connection handler for SQLite to ensure thread-safe interactions (or use a simple singleton for this small library).
5. **Persistence Logic**: Create a repository layer to handle CRUD operations for jobs.

- [NEW] `src/job_queue/__init__.py`
- [NEW] `src/job_queue/models.py`
- [NEW] `src/job_queue/exceptions.py`

### Phase 3: Rate Limiting Component
6. **Token Bucket Implementation**: Create a `TokenBucket` class that tracks tokens, refill rates, and capacity.
7. **Thread-Safe Limiter**: Ensure the bucket logic is thread-safe to prevent race conditions when multiple workers check for permission.

- [NEW] `src/job_queue/limiter.py`

### Phase 4: Core Queue Logic (The Manager)
8. **Queue Manager**: Implement the high-level API for the user to:
    - `enqueue(payload, max_retries)`
    - `dequeue()`
9. **Retry Logic**: Implement the logic to calculate exponential backoff or fixed delays for jobs that enter a `failed` state.
10. **State Transitions**: Ensure jobs are correctly updated from `pending` -> `processing` -> `completed` or `failed`.

- [NEW] `src/job_queue/manager.py`

### Phase 5: Worker Execution
11. **Worker Engine**: Create a worker class/function that:
    - Polls the manager for available jobs.
    - Checks the `TokenBucket` before execution.
    - Executes the provided callable.
    - Handles exceptions and triggers the retry logic.

- [NEW] `src/job_queue/worker.py`

### Phase 6: Testing & Validation
12. **Unit Tests for Limiter**: Verify token replenishment and consumption logic.
13. **Unit Tests for Manager**: Verify job state transitions and retry counts in the SQLite DB.
14. **Integration Tests**: Run a multi-threaded worker simulation to ensure rate limiting and persistence work under load.

- [NEW] `tests/__init__.py`
- [NEW] `tests/test_limiter.py`
- [NEW] `tests/test_manager.py`
- [NEW] `tests/test_worker.py`

## Summary of Files to be Created

| File Path | Type | Description |
| :--- | :--- | :--- |
| `.python-version` | [NEW] | Specify Python version (e.g., 3.10) |
| `.gitignore` | [NEW] | Standard Python ignore (venv, __pycache__, .sqlite) |
| `pyproject.toml` | [NEW] | Project build and dependency configuration |
| `README.md` | [NEW] | Documentation and usage examples |
| `src/job_queue/__init__.py` | [NEW] | Package initialization |
| `src/job_queue/exceptions.py` | [NEW] | Custom library exceptions |
| `src/job_queue/models.py` | [NEW] | SQLite schema and Job data models |
| `src/job_queue/limiter.py` | [NEW] | Token-bucket algorithm implementation |
| `src/job_queue/manager.py` | [NEW] | Primary API for job lifecycle and persistence |
| `src/job_queue/worker.py` | [NEW] | Execution loop and worker logic |
| `tests/__init__.py` | [NEW] | Test package initialization |
| `tests/test_limiter.py` | [NEW] | Unit tests for rate limiting |
| `tests/test_manager.py` | [NEW] | Unit tests for queue logic/retries |
| `tests/test_worker.py` | [NEW] | Integration tests for workers and SQLite |