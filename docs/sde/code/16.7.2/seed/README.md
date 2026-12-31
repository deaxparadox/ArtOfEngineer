# Freight desk fixture

The status route returns `order_id` and `invoice` for an order owned by the
authenticated tenant. A blank `include=` and an omitted include both mean
the standard summary. An unsupported include returns HTTP 400.

Use Python 3.13 and the standard library. Run `python -B -m unittest -v`,
or start the loopback demo with `python -B serve.py`. Tests create their own
SQLite fixture. The temporary server uses only the supplied demo identities.

The order summary is the default response.
