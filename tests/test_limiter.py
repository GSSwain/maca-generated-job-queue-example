import unittest
import time
from typing import Optional
from src.job_queue.limiter import TokenBucket

class MockClock:
    """A helper to simulate time progression deterministically."""
    def __init__(self):
        self.current_time = 1000.0

    def __call__(self) -> float:
        return self.current_time

    def advance(self, seconds: float):
        self.current_time += seconds

class TestTokenBucket(unittest.TestCase):
    def test_initialization(self):
        """Verify that the bucket initializes with the correct capacity."""
        capacity = 10.0
        refill_rate = 1.0
        bucket = TokenBucket(capacity=capacity, refill_rate=refill_rate)
        # Initial tokens should equal capacity
        self.assertTrue(bucket.consume(capacity))
        self.assertFalse(bucket.consume(0.1))

    def test_consume_success(self):
        """Verify successful token consumption."""
        bucket = TokenBucket(capacity=5.0, refill_rate=1.0)
        self.assertTrue(bucket.consume(1.0))
        self.assertTrue(bucket.consume(2.0))
        self.assertTrue(bucket.consume(2.0))
        # Should be empty now
        self.assertFalse(bucket.consume(0.1))

    def test_refill_logic(self):
        """Verify that tokens refill correctly over elapsed time."""
        clock = MockClock()
        # 10 capacity, refills 2 per second
        bucket = TokenBucket(capacity=10.0, refill_rate=2.0, clock=clock)
        
        # Consume all tokens
        self.assertTrue(bucket.consume(10.0))
        self.assertFalse(bucket.consume(0.1))
        
        # Advance time by 2 seconds (should refill 4 tokens)
        clock.advance(2.0)
        
        # Should be able to consume 4 tokens now
        self.assertTrue(bucket.consume(4.0))
        # Should fail to consume more than available
        self.assertFalse(bucket.consume(0.1))

    def test_refill_cap(self):
        """Verify that refill does not exceed capacity."""
        clock = MockClock()
        bucket = TokenBucket(capacity=5.0, refill_rate=100.0, clock=clock)
        
        # Advance time significantly
        clock.advance(100.0)
        
        # Even with massive refill, it should cap at capacity
        self.assertTrue(bucket.consume(5.0))
        self.assertFalse(bucket.consume(0.1))

    def test_partial_consumption(self):
        """Verify consuming less than the total available tokens."""
        bucket = TokenBucket(capacity=10.0, refill_rate=1.0)
        self.assertTrue(bucket.consume(5.0))
        self.assertTrue(bucket.consume(5.0))
        self.assertFalse(bucket.consume(0.1))

    def test_concurrency(self):
        """Verify thread-safety when multiple threads consume tokens."""
        import threading
        
        capacity = 100.0
        bucket = TokenBucket(capacity=capacity, refill_rate=0.0) # No refill for simple test
        
        results = []
        def consume_task():
            # Each thread tries to consume 1 token
            success = bucket.consume(1.0)
            results.append(success)

        threads = []
        for _ in range(100):
            t = threading.Thread(target=consume_task)
            threads.append(t)
            t.start()

        for t in threads:
            t.join()

        # All 100 requests should have returned True
        self.assertEqual(len(results), 100)
        self.assertTrue(all(results))
        # One more should fail
        self.assertFalse(bucket.consume(1.0))

    def test_zero_refill_rate(self):
        """Verify behavior when refill_rate is zero."""
        bucket = TokenBucket(capacity=5.0, refill_rate=0.0)
        self.assertTrue(bucket.consume(5.0))
        self.assertFalse(bucket.consume(0.1))
        
        # Even after time passes (simulated by manual logic if clock were provided)
        # but with refill_rate 0, tokens never increase.
        # Since we use time.time() by default, we just verify it stays empty.
        time.sleep(0.1)
        self.assertFalse(bucket.consume(0.1))

if __name__ == "__main__":
    unittest.main()