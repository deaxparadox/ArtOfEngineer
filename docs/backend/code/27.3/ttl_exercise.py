from lru_ordered import LRUCache


class TTLCache(LRUCache):
    def __init__(self, capacity, ttl, clock):
        super().__init__(capacity)
        self.ttl, self.clock = ttl, clock

    def put(self, key, value):
        super().put(key, (value, self.clock() + self.ttl))

    def get(self, key, default=None):
        entry = super().get(key)
        if entry is None or self.clock() >= entry[1]:
            return default
        return entry[0]


if __name__ == "__main__":
    now = 0
    cache = TTLCache(2, ttl=30, clock=lambda: now)
    cache.put("price", 500)
    print(cache.get("price", "stale"))
    now = 30
    print(cache.get("price", "stale"))
