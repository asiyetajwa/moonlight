def backoff_delays(attempts, base=0.5, factor=2.0, cap=30.0):
    """Delays before each retry: base, base*factor, ... capped at `cap`."""
    delays = []
    delay = base
    for _ in range(attempts):
        delays.append(min(delay, cap))
        delay *= factor
    return delays


def retry(fn, attempts=3, retry_on=(Exception,), sleep=None, base=0.5):
    """Call fn until it succeeds, at most `attempts` times in total."""
    delays = backoff_delays(attempts - 1, base=base)
    for i in range(attempts):
        try:
            return fn()
        except retry_on:
            if i == attempts - 1:
                raise
            if sleep:
                sleep(delays[i])
