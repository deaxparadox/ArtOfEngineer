import json
from urllib.parse import parse_qs

from freight.store import read_order


IDENTITIES = {"Bearer lab-acme": "acme", "Bearer lab-beacon": "beacon"}


def respond(start_response, status, value, extra_headers=()):
    encoded = json.dumps(value).encode("utf-8")
    start_response(status, [("Content-Type", "application/json"),
                            ("Content-Length", str(len(encoded))), *extra_headers])
    return [encoded]


def create_app(path):
    def app(environ, start_response):
        tenant = IDENTITIES.get(environ.get("HTTP_AUTHORIZATION"))
        if tenant is None:
            return respond(start_response, "401 Unauthorized", {"error": "Authentication required"},
                           [("WWW-Authenticate", 'Bearer realm="freight-lab"')])
        parts = environ["PATH_INFO"].split("/")
        if len(parts) != 3 or parts[1] != "orders" or not parts[2]:
            return respond(start_response, "404 Not Found", {"error": "Not found"})
        if environ["REQUEST_METHOD"] != "GET":
            return respond(start_response, "405 Method Not Allowed", {"error": "Use GET"},
                           [("Allow", "GET")])

        fields = parse_qs(environ["QUERY_STRING"], keep_blank_values=True).get("include", [])
        if fields not in ([], [""]):
            return respond(start_response, "400 Bad Request", {"error": "Unsupported include"})
        order = read_order(path, tenant, parts[2])
        if order is None:
            return respond(start_response, "404 Not Found", {"error": "Not found"})
        return respond(start_response, "200 OK", {"order_id": order.order_id, "invoice": order.invoice})

    return app
