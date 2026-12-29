"""Compare a plain HTTP read with a real MCP tool over stdio."""

import argparse
import asyncio
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from threading import Thread
from typing import Literal, TypedDict

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.server.fastmcp import FastMCP


class PolicyAnswer(TypedDict):
    status: Literal["found", "unavailable"]
    revision: str | None
    approver: str | None


FOUND = PolicyAnswer(status="found", revision="W10", approver="site access manager")
UNAVAILABLE = PolicyAnswer(status="unavailable", revision=None, approver=None)


class PolicyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        found = self.path == "/policies/site-a/weekend"
        body = json.dumps(FOUND if found else UNAVAILABLE).encode("utf-8")
        self.send_response(200 if found else 404)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def read_http(port, site):
    connection = HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        connection.request("GET", f"/policies/{site}/weekend")
        response = connection.getresponse()
        if response.status not in (200, 404):
            raise RuntimeError(f"unexpected HTTP status: {response.status}")
        return response.status, json.loads(response.read())
    finally:
        connection.close()


def serve_mcp(port):
    server = FastMCP("Guide policy fixture")

    @server.tool()
    def read_weekend_policy(site: Literal["site-a", "site-b"]) -> PolicyAnswer:
        """Read the current weekend policy for the requested fixture site."""
        _, answer = read_http(port, site)
        return answer

    server.run(transport="stdio")


async def read_mcp(port):
    params = StdioServerParameters(
        command=sys.executable,
        args=["-B", str(Path(__file__).resolve()), "--serve-mcp", str(port)],
    )
    async with stdio_client(params) as (incoming, outgoing):
        async with ClientSession(incoming, outgoing) as session:
            initialized = await session.initialize()
            assert initialized.protocolVersion == "2025-11-25"
            tools = await session.list_tools()
            assert [tool.name for tool in tools.tools] == ["read_weekend_policy"]
            assert tools.tools[0].inputSchema["required"] == ["site"]

            for site, expected in (("site-a", FOUND), ("site-b", UNAVAILABLE)):
                result = await session.call_tool("read_weekend_policy", {"site": site})
                assert result.isError is False
                assert result.structuredContent == expected
                print(f"MCP {site}: {result.structuredContent}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--serve-mcp", type=int)
    args = parser.parse_args()
    if args.serve_mcp is not None:
        serve_mcp(args.serve_mcp)
        return

    with ThreadingHTTPServer(("127.0.0.1", 0), PolicyHandler) as http:
        worker = Thread(target=http.serve_forever)
        worker.start()
        try:
            status, direct = read_http(http.server_port, "site-a")
            assert (status, direct) == (200, FOUND)
            print(f"HTTP {status}: {direct}")
            assert read_http(http.server_port, "site-b") == (404, UNAVAILABLE)
            asyncio.run(read_mcp(http.server_port))
        finally:
            http.shutdown()
            worker.join()


if __name__ == "__main__":
    main()
