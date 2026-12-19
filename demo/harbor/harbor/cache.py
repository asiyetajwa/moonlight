from collections import OrderedDict


class LRUCache:
    def __init__(self, capacity, clock=None):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self._data = OrderedDict()
        self._expiry = {}
        self._clock = clock or (lambda: 0)
        self.hits = 0
        self.misses = 0

    def get(self, key, default=None):
        if key in self._data:
            expires = self._expiry.get(key)
            if expires is not None and self._clock() >= expires:
                del self._data[key]
                del self._expiry[key]
                self.misses += 1
                return default
            self._data.move_to_end(key)
            self.hits += 1
            return self._data[key]
        self.misses += 1
        return default

    def set(self, key, value, ttl=None):
        if key in self._data:
            self._data.move_to_end(key)
        self._data[key] = value
        self._expiry[key] = None if ttl is None else self._clock() + ttl
        while len(self._data) > self.capacity:
            old, _ = self._data.popitem(last=False)
            self._expiry.pop(old, None)

    def __len__(self):
        return len(self._data)

    def hit_rate(self):
        total = self.hits + self.misses
        return self.hits / total if total else 0.0
