<a id="topic-8-4-1"></a>
# 8.4.1 What MCP is (concept)

Guide's chat app has a tool for Acme's Site A policies. The operations console now needs the same tool, and both applications need to find new tools when the policy team publishes them. Today each application carries its own adapter, list of operations, and assumptions about the result. The policy service changes a field and one adapter keeps reading the old one. Both apps need the same policy. The repeated work is agreeing how they find the capability, call it, and interpret what came back.

## 8.4.1.1 Follow the connection from Guide to the policy service

The **Model Context Protocol (MCP)** specifies how a model-facing application connects to external providers of data and operations. It defines messages for opening a connection, discovering features, and using the features a server exposes. The protocol has three roles.

```text
Guide host
  policy client  <-> policy MCP server  -> policy service
  records client <-> records MCP server -> badge service
```

The **host** is the application that decides which servers to connect to and how their data enters a conversation or workflow. It can run a chat interface, a deterministic workflow, or both. An MCP **client** manages a protocol connection to one server. The **server** implements capabilities that the client can ask for. It may be a subprocess supplied by the host's installation or a separate network service. Here the policy MCP server translates an MCP operation into a read from Acme's existing policy service. Guide controls what it shares with the model and with each server. The host retains the full conversation and sends only the context required for each authorized operation.

## 8.4.1.2 Establish what the connection can do

Guide first sends `initialize` with a protocol version and its supported capabilities. The server replies with the agreed version when it supports the requested one, or reports another version it supports. Guide decides whether it can use that version. The peers also declare which optional features they support. Guide sends `notifications/initialized` once initialization succeeds. Now the client can ask for the operations that fit the negotiated connection. A declaration that a server supports tools means it understands tool operations. The caller's grant to read a policy or create a draft is a separate check.

MCP uses **JSON-RPC 2.0**, a message format for requesting a named operation and receiving a corresponding result or error. A request has an ID that links it to its reply. A **notification** has no request ID and expects no response. The **transport** carries those messages. This revision specifies standard input and output, called **stdio**, for local subprocesses and **Streamable HTTP** for HTTP connections. A JSON-RPC request ID correlates one request and reply. It does not identify a user or make a repeated write safe.

## 8.4.1.3 Pick the right kind of capability

| Capability | What it supplies | Guide example |
| --- | --- | --- |
| Resource | Addressable data or context identified by a URI, or Uniform Resource Identifier | The exact text for Acme policy revision `W10` |
| Tool | A named operation with a declared input schema | Look up the applicable Saturday policy for a site and date |
| Prompt | A discoverable template the client can retrieve and fill with arguments | A review checklist selected by a coordinator |

Guide can read a resource when it already knows the revision URI. If it knows the site and date but needs the policy service to resolve the correct revision, a tool can perform that lookup. A review checklist template is useful when the coordinator explicitly starts a review. For each feature, the host chooses what to expose or invoke through a UI, workflow, or model. The abstractions describe different kinds of interaction. They do not decide permission, provenance, or whether a returned document is current.

For a Saturday question, start with a host that has established Acme and Site A. It discovers `read_weekend_policy` on the policy connection, sends an authorized request, and gets back `W10` and the approver role. The operations console can use the same protocol lifecycle from ordinary application code. The policy service remains responsible for returning the correct version and limiting access. [8.3.7](QA-8.3.7-tool-design.md#topic-8-3-7) explains the runtime contract that sits behind this common interface.

## 8.4.1.4 Try it with two independent servers

The policy connection lists a read tool. The badge connection lists no tools, but it declares resource support and supplies a URI for the selected badge. Can Guide read both facts using the same discovery method?

**Worked answer.** The host can obtain both facts, but the client uses the feature each server advertises. It lists and calls the policy tool on one connection. It reads the badge resource on the other after checking the visit and caller scope. Keep the provenance for both results. Each fact has a different authority, and the protocol gives Guide a regular way to reach both. The next lesson puts this path next to the ordinary HTTP call that the policy adapter can make underneath.

## Sources

- Defines the roles of host, client, and server in the 2025-11-25 specification. [MCP Architecture](https://modelcontextprotocol.io/specification/2025-11-25/architecture)
- Documents protocol version and capability negotiation and the initialized notification. [MCP Lifecycle](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle)
- Defines JSON-RPC messages and summarizes supported server features. [MCP Base Protocol](https://modelcontextprotocol.io/specification/2025-11-25/basic)
- Defines stdio and Streamable HTTP. [MCP Transports](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)

Verified on: 2026-12-28
