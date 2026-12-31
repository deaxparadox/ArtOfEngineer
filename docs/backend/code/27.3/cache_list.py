MISSING = object()          # a value nobody else can have stored


class ListCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.items = []                  # [key, value], oldest first
        self.looked_at = 0

    def get(self, key, default=None):
        for i, (k, value) in enumerate(self.items):
            self.looked_at += 1
            if k == key:
                self.items.append(self.items.pop(i))
                return value
        return default

    def put(self, key, value):
        if self.get(key, MISSING) is not MISSING:
            self.items.pop()
        elif len(self.items) == self.capacity:
            self.items.pop(0)
        self.items.append([key, value])


if __name__ == "__main__":
    for size in (100, 1000):
        cache = ListCache(size)
        for i in range(size):
            cache.put(i, i)
        cache.looked_at = 0
        cache.get(size - 1)
        print(size, cache.looked_at)
