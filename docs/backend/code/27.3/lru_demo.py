from lru import LRUCache

cache = LRUCache(2)
cache.put("home", "<h1>Home</h1>")
cache.put("shows", "<h1>Shows</h1>")
cache.get("home")
cache.put("cast", "<h1>Cast</h1>")
print(sorted(cache.nodes))
print(cache.get("shows", "miss"))
