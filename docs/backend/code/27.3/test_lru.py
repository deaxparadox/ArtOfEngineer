import random
import unittest

import lru
import lru_ordered


class LRUTests(unittest.TestCase):
    def test_both_match_a_simple_model(self):
        rng = random.Random(1)
        for capacity in (1, 2, 5):
            linked = lru.LRUCache(capacity)
            ordered = lru_ordered.LRUCache(capacity)
            model = []                       # (key, value), oldest first
            for step in range(3000):
                key = rng.randrange(8)
                old = dict(model).get(key)
                model = [p for p in model if p[0] != key]
                if rng.random() < .5:
                    linked.put(key, step)
                    ordered.put(key, step)
                    model = (model + [(key, step)])[-capacity:]
                else:
                    self.assertEqual(linked.get(key), old)
                    self.assertEqual(ordered.get(key), old)
                    if old is not None:
                        model.append((key, old))
                self.assertEqual(set(linked.nodes), dict(model).keys())
                self.assertEqual(list(ordered.items),
                                 [k for k, _ in model])

    def test_zero_capacity_is_refused(self):
        with self.assertRaises(ValueError):
            lru.LRUCache(0)


if __name__ == "__main__":
    unittest.main()
