<a id="topic-8-4-2"></a>
# 8.4.2 MCP vs plain HTTP calls vs agent tools

The operations console already knows it needs the current weekend policy for Site A. It sends an HTTP request directly to Acme's policy service. Guide's chat host receives “Who signs off on Saturday?” and may need to find a tool before it can perform the same read. One path starts with a known service endpoint. The other starts with a tool capability. Both should reach the same source and report the same `W10` result.

## 8.4.2.1 Separate the three interfaces

**HTTP**, the Hypertext Transfer Protocol, defines how a client sends a request to a server and reads the response. If the operations console already knows the route and parameters, it can call those directly. Its agreement with the service covers the route, credentials, success and failure responses, and how to handle changes. An MCP connection adds a common protocol for negotiating supported features, discovering operations, and calling them. The MCP server can make that same HTTP request to the policy service internally. When MCP uses Streamable HTTP, HTTP carries MCP messages between client and server too. An ordinary service endpoint without MCP message and lifecycle support cannot substitute for an MCP endpoint.

An **agent tool** is the operation the application makes available to a model or agent runtime. It is usually described by a name, description, and argument schema. The application can implement it with a local function, an HTTP call, or an adapter that makes an MCP `tools/call` request. This is the choice point from [8.1.7](QA-8.1.7-function-and-tool-calling.md#topic-8-1-7). A provider tool-call ID and an MCP JSON-RPC request ID belong to their respective calls. Guide can correlate them with a run ID in application logs and retain a separate intent ID for any retry-safe write.

```text
Console -> HTTP GET ----------------> policy service
Guide   -> MCP tool call -> adapter -> policy service

Model -> proposed agent tool -> Guide dispatch decision
```

The bottom row is optional. The console could invoke the MCP tool from regular application code. Guide could bind a direct HTTP adapter to a model-facing tool without MCP. A known, stable endpoint can be simple to call directly. A standard connector is helpful when several hosts need to discover and consume evolving server capabilities. It adds a lifecycle, an adapter, and another boundary to monitor and secure.

## 8.4.2.2 Follow both paths against the same service

The lab starts an ordinary HTTP server bound to the loopback address. It uses an available local port chosen by the operating system. The HTTP handler returns `200`, meaning the request succeeded, with a `W10` record for Site A. The fixture supplies no policy for Site B, so its route returns `404`, meaning no matching resource was found. `read_http` reads and decodes the body. Guide's MCP server will call that same function, so the two paths share the data source.

The second path launches the file again as a subprocess running the MCP server. The client gets its input and output streams from `stdio_client`. `initialize` completes the handshake, and `list_tools` reveals the operation and its required `site` field. The model in a real host would see only the tools approved for its current task. Here Python chooses the tool explicitly.

```python
initialized = await session.initialize()
tools = await session.list_tools()
result = await session.call_tool("read_weekend_policy", {"site": "site-a"})
```

`await` lets the asynchronous client wait for the peer's replies. `structuredContent` holds the returned policy object. For Site B, the HTTP adapter maps a missing resource into the tool's ordinary domain result, `status="unavailable"`. The MCP call can complete with `isError=False` because the request was understood and the tool ran. A protocol error, a tool execution error, and a successful read that finds no policy require different recovery. The fixture does not authenticate callers. For deployment, enforce scope at both the host and the authoritative backend.

Use Python 3.13 and the pinned 1.x maintenance release of the Python MCP SDK. This lab uses its `FastMCP` and `ClientSession` interfaces and verifies the negotiated protocol revision `2025-11-25`. [policy_over_mcp.py](code/8.4.2/policy_over_mcp.py)

```sh
python -m pip install 'mcp==1.30.0'
python code/8.4.2/policy_over_mcp.py
```

```python file=policy_over_mcp.py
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
```

The direct HTTP call and the MCP tool both returned `W10` and the site access manager for Site A. Site B returned the expected missing-policy domain outcome. This is a real local HTTP read and MCP exchange over stdio with synthetic data. It exercises no remote authentication, model selection, or Streamable HTTP session.

## 8.4.2.3 Try it with a different policy transport

The policy MCP adapter moves from a local process to a network service. Acme's policy backend retains the same HTTP route. Which parts of Guide need to change?

**Worked answer.** Update connection configuration, transport, authentication, and operational monitoring for the MCP adapter. Reverify the discovered tool contract and effective permissions across that new boundary. The adapter may still use the same HTTP backend contract, and the approved tool definition shown to the model can stay stable if the operation and result are compatible. The next lesson follows the decision a model makes when it has several useful tool definitions.

## Sources

- Defines the semantics of HTTP methods and responses. [RFC 9110, HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html)
- Specifies MCP stdio and Streamable HTTP framing. [MCP Transports, 2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)
- Defines discovery, tool calls, and result and error fields. [MCP Tools, 2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)
- Documents the pinned Python SDK release and its client and server APIs. [MCP Python SDK 1.30.0](https://pypi.org/project/mcp/1.30.0/)

Verified on: 2026-12-28
