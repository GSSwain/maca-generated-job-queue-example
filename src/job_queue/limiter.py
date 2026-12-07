import threading
import time
from typing import Optional, Callable

class TokenBucket:
    """
    A thread-safe implementation of the Token Bucket algorithm for rate limiting.
    
    The bucket holds a maximum capacity of tokens and refills at a constant rate.
    Tokens are consumed when jobs are processed.
    """

    def __init__(self, capacity: float, refill_rate: float, clock: Optional[Callable[[], float]] = None):
        """
        Initializes the TokenBucket.

        Args:
            capacity: The maximum number of tokens the bucket can hold.
            refill_rate: The number of tokens added per second.
            clock: An optional function that returns the current time in seconds. 
                    Defaults to time.time if not provided.
        """
        self.capacity = capacity
        self.refill_rate = refill_rate
        self.tokens = capacity
        self._clock = clock if clock else time.time
        self.last_refill_time = self._clock()
        
        self._lock = threading.Lock()

    def _refill(self) -> None:
        """
        Internal method to update the token count based on elapsed time since the last refill.
        """
        now = self._clock()
        elapsed = now - self.last_refill_time
        
        if elapsed > 0:
            new_tokens = elapsed * self.refill_rate
            self.tokens = min(self.capacity, self.tokens + new_tokens)
            self.last_refill_time = now

    def consume(self, amount: float = 1.0) -> bool:
        """
        Attempts to consume the specified amount of tokens.

        Args:
            amount: The number of tokens to consume (default is 1.0).

        Returns:
            True if tokens were successfully consumed, False otherwise.
        """
        with self._lock:
            self._refill()
            
            if self.tokens >= amount:
                self.tokens -= amount
                return True
            
            return False