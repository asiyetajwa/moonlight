"""Job definitions and run history."""
from dataclasses import dataclass, field
from datetime import timedelta

from .fields import parse
from .schedule import next_run


@dataclass
class Job:
    name: str
    expression: str
    timeout_minutes: int = 30
    max_retries: int = 2
    enabled: bool = True

    def __post_init__(self):
        parse(self.expression)
        if self.timeout_minutes <= 0:
            raise ValueError("timeout must be positive")


@dataclass
class Run:
    job: str
    started: object
    finished: object = None
    ok: bool = None
    attempt: int = 1

    def duration(self):
        if self.finished is None:
            return None
        return self.finished - self.started


@dataclass
class History:
    runs: list = field(default_factory=list)

    def add(self, run):
        self.runs.append(run)

    def for_job(self, name):
        return [r for r in self.runs if r.job == name]

    def last_success(self, name):
        done = [r for r in self.for_job(name) if r.ok]
        return max(done, key=lambda r: r.started) if done else None

    def success_rate(self, name):
        finished = [r for r in self.for_job(name) if r.ok is not None]
        if not finished:
            return None
        return sum(1 for r in finished if r.ok) / len(finished)

    def average_duration(self, name):
        ds = [r.duration() for r in self.for_job(name) if r.duration() is not None]
        if not ds:
            return None
        return sum(ds, timedelta()) / len(ds)

    def timed_out(self, job, now):
        """Runs of `job` still open longer than its timeout."""
        limit = timedelta(minutes=job.timeout_minutes)
        return [r for r in self.for_job(job.name) if r.finished is None and now - r.started > limit]


def missed_runs(job, history, now):
    """Scheduled times since the last successful run that never started, oldest first."""
    last = history.last_success(job.name)
    if last is None or not job.enabled:
        return []
    started = {r.started.replace(second=0, microsecond=0) for r in history.for_job(job.name)}
    out = []
    t = last.started
    while True:
        t = next_run(job.expression, t)
        if t >= now:
            return out
        if t not in started:
            out.append(t)


def should_retry(job, run):
    return run.ok is False and run.attempt <= job.max_retries
