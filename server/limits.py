"""Bounded, process-local request budgets. No client-supplied IP is trusted.

Budgets are shared by all users of one Python worker and reset on restart.
Azure scale-out creates additional workers; this is not a subscription cost cap.
"""
from collections import deque
from contextlib import contextmanager
import math
from threading import BoundedSemaphore, Lock
import time


class RateLimited(Exception):
    def __init__(self, message, retry_after):
        super().__init__(message)
        self.retry_after = max(1, math.ceil(retry_after))


class WindowBudget:
    def __init__(self, limit, seconds=60, clock=time.monotonic):
        self.limit = limit
        self.seconds = seconds
        self.clock = clock
        self.entries = deque()
        self.blocked_until = 0
        self.lock = Lock()

    def check(self):
        with self.lock:
            now = self.clock()
            if now < self.blocked_until:
                raise RateLimited("학교 서버 요청을 잠시 쉬고 있습니다. 잠시 후 다시 시도해 주세요.", self.blocked_until - now)
            while self.entries and self.entries[0] <= now - self.seconds:
                self.entries.popleft()
            if len(self.entries) >= self.limit:
                raise RateLimited("요청이 많습니다. 잠시 후 다시 시도해 주세요.", self.entries[0] + self.seconds - now)
            self.entries.append(now)

    def pause(self, seconds):
        with self.lock:
            self.blocked_until = max(self.blocked_until, self.clock() + seconds)


api_budget = WindowBudget(180)
upstream_budget = WindowBudget(30)
download_budget = WindowBudget(12)
upstream_slots = BoundedSemaphore(2)
download_slots = BoundedSemaphore(2)


@contextmanager
def upstream_request():
    if not upstream_slots.acquire(blocking=False):
        raise RateLimited("학교 서버에서 정보를 가져오는 중입니다. 잠시 후 다시 시도해 주세요.", 2)
    try:
        upstream_budget.check()
        yield
    finally:
        upstream_slots.release()


@contextmanager
def download_request():
    if not download_slots.acquire(blocking=False):
        raise RateLimited("다른 파일을 내려받는 중입니다. 잠시 후 다시 시도해 주세요.", 2)
    try:
        download_budget.check()
        yield
    finally:
        download_slots.release()
