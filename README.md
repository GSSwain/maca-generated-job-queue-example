# Job Queue Library

A lightweight, thread-safe Python library for managing a persistent job queue. 
This library features:
- **SQLite Persistence**: Jobs are stored in a local SQLite database to ensure durability.
- **Token-Bucket Rate Limiting**: Protects downstream services by controlling the rate of job execution.
- **Automatic Retries**: Implements exponential backoff for failed jobs.
- **Thread-Safe**: Designed to work with multi-threaded worker environments.

## Installation