# QA Automated Build & Test Report (Attempt 2)

- **Overall Verdict:** `PASSED`
- **Compiled:** `True` (`/Users/gsswain/ai-code/code/multi-agent-coding-assistant/.venv/bin/python -m py_compile (10 files)`)
- **Built:** `True` (`tomllib.loads(pyproject.toml)`)
- **Tests Passed:** `True` (`/Users/gsswain/ai-code/code/multi-agent-coding-assistant/.venv/bin/python -m unittest discover -s tests -v`)
- **Exit Code:** `0`
- **Tests Run:** `22` (failures=`0`, errors=`0`, skipped=`0`)
- **Timed Out:** `False`
- **Duration:** `1.17s`
- **Summary:** All 22 test(s) passed (skipped=0).

## Diagnostics (stderr)
```text
 Enable tracemalloc to get the object allocation traceback
/Library/Frameworks/Python.framework/Versions/3.14/lib/python3.14/unittest/mock.py:806: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x10a6198a0>
  def __setattr__(self, name, value):
ResourceWarning: Enable tracemalloc to get the object allocation traceback
/Library/Frameworks/Python.framework/Versions/3.14/lib/python3.14/unittest/mock.py:806: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x10a619990>
  def __setattr__(self, name, value):
ResourceWarning: Enable tracemalloc to get the object allocation traceback
/Library/Frameworks/Python.framework/Versions/3.14/lib/python3.14/unittest/mock.py:806: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x10a619a80>
  def __setattr__(self, name, value):
ResourceWarning: Enable tracemalloc to get the object allocation traceback
/Library/Frameworks/Python.framework/Versions/3.14/lib/python3.14/unittest/mock.py:806: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x10a618f40>
  def __setattr__(self, name, value):
ResourceWarning: Enable tracemalloc to get the object allocation traceback
/Library/Frameworks/Python.framework/Versions/3.14/lib/python3.14/unittest/mock.py:806: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x10a6187c0>
  def __setattr__(self, name, value):
ResourceWarning: Enable tracemalloc to get the object allocation traceback
/Library/Frameworks/Python.framework/Versions/3.14/lib/python3.14/unittest/mock.py:806: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x10a619b70>
  def __setattr__(self, name, value):
ResourceWarning: Enable tracemalloc to get the object allocation traceback
/Library/Frameworks/Python.framework/Versions/3.14/lib/python3.14/unittest/mock.py:806: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x10a619c60>
  def __setattr__(self, name, value):
ResourceWarning: Enable tracemalloc to get the object allocation traceback
/Library/Frameworks/Python.framework/Versions/3.14/lib/python3.14/unittest/mock.py:806: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x10a619d50>
  def __setattr__(self, name, value):
ResourceWarning: Enable tracemalloc to get the object allocation traceback
ok
test_worker_run_success_path (test_worker.TestWorker.test_worker_run_success_path)
Test that a worker successfully processes a job when all conditions are met. ... INFO:src.job_queue.worker:Worker started.
INFO:src.job_queue.worker:Successfully processed job 1
INFO:src.job_queue.worker:Worker shut down.
Exception in thread Thread-104 (run):
Traceback (most recent call last):
  File "/Library/Frameworks/Python.framework/Versions/3.14/lib/python3.14/threading.py", line 1083, in _bootstrap_inner
    self._context.run(self.run)
    ~~~~~~~~~~~~~~~~~^^^^^^^^^^
  File "/Library/Frameworks/Python.framework/Versions/3.14/lib/python3.14/threading.py", line 1025, in run
    self._target(*self._args, **self._kwargs)
    ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/private/var/folders/pd/h0rgp44j0dg0g3l14x1n87p40000gn/T/maca-qa-sandbox-gtur8rid/src/job_queue/worker.py", line 48, in run
    job: Optional[Job] = self.manager.dequeue()
                         ~~~~~~~~~~~~~~~~~~~~^^
  File "/Library/Frameworks/Python.framework/Versions/3.14/lib/python3.14/unittest/mock.py", line 1176, in __call__
    return self._mock_call(*args, **kwargs)
           ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "/Library/Frameworks/Python.framework/Versions/3.14/lib/python3.14/unittest/mock.py", line 1180, in _mock_call
    return self._execute_mock_call(*args, **kwargs)
           ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "/Library/Frameworks/Python.framework/Versions/3.14/lib/python3.14/unittest/mock.py", line 1243, in _execute_mock_call
    result = next(effect)
StopIteration
ok

----------------------------------------------------------------------
Ran 22 tests in 0.971s

OK
```
