<a id="topic-8-4-5"></a>
# 8.4.5 Tool allowlists and version pinning

Acme upgrades its policy connector. It still lists `read_weekend_policy`, but there is a second tool and the first one's description changed. Guide's old configuration approved a read of the current weekend rule. Who decided that all tools with that name, under every release of the connector, get to appear in future conversations?

## 8.4.5.1 Approve a binding that Guide can identify again

An **allowlist** explicitly identifies the operations permitted for a given route or scope. Anything missing from it is unavailable to that route. **Version pinning** ties an approved dependency to a particular release or build so that an upgrade requires a deliberate change to what can run. In Guide, there are three different references. The protocol revision tells the peers how to communicate. The deployed artifact identity tells the host which connector implementation it selected. The reviewed tool definition tells the host what it approved for the model to see and propose. Agreement on the MCP protocol revision can coexist with changed tool behavior or descriptions.

Tool names are expected to be unique within a server, not across separate servers. Give each exposed tool a host-defined alias tied to the intended server binding. If the badge connector later publishes another tool named `read_weekend_policy`, its name alone never resolves to the approved policy connection. Keep server identity and release evidence in trusted configuration or a deployment inventory. A server's self-reported version is descriptive data. For an owned local connector, a pinned package or verified build artifact can link release to implementation. For a remote service, verify the endpoint identity, use a controlled versioned deployment when available, and check contract changes independently. A client that cannot verify the remote build should treat that limitation explicitly. Pinning a descriptor cannot guarantee the server executes only the behavior that descriptor claims.

## 8.4.5.2 Compare the catalogue before presenting it or using it

If the fixture knows the expected connector and artifact, it gathers the entries whose names match a reviewed operation. The list must contain one exact match. A new operation with a different name does not satisfy any approved alias. An edited description fails equality, even if the changed wording seems harmless. The example treats that editorial change as requiring review. This policy keeps the catalogue model-facing behavior deliberate. An implementation that intentionally uses its own descriptions can pin those and review the remaining server fields that affect execution.

```python
matches = [entry for entry in discovered if entry.name == approved.name]
if matches == [approved]:
    admitted[alias] = (deployment, approved)
```

The manifest records the name, description, and simplified input and result contracts for this fixture. For a real integration compare the full schema and other metadata the host or model relies on, under clearly defined normalization rules. Read the complete paginated catalogue or explicitly verify the required definitions. Treat a list-change notification as a signal to refresh and compare with the current approval. On reconnect or refresh, reassess new and changed bindings and invalidate any revoked alias from what can dispatch. Before executing a proposed tool call, resolve it against both the version offered to the model and the version currently allowed. A runtime grant for the specific caller and operation is still necessary.

Run `python code/8.4.5/admit_catalogue.py` with Python 3.13. `Deployment` values stand in for observed deployment identity from a trusted inventory. The script does not authenticate a remote server, inspect its binary, or call a tool. [admit_catalogue.py](code/8.4.5/admit_catalogue.py)

```python file=admit_catalogue.py
"""Check a prepared MCP catalogue against a host-owned manifest."""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Definition:
    name: str
    description: str
    required_inputs: tuple[str, ...]
    result_fields: tuple[str, ...]


@dataclass(frozen=True)
class Deployment:
    connector: str
    artifact: str


POLICY = Definition(
    "read_weekend_policy",
    "Read the current weekend approver for a known site.",
    ("site",),
    ("status", "revision", "approver"),
)
APPROVED_DEPLOYMENT = Deployment("acme-policy", "release-12")
APPROVED = {"policy_lookup": POLICY}


def expose(deployment, discovered, permitted_aliases):
    if deployment != APPROVED_DEPLOYMENT:
        return {}

    admitted = {}
    for alias in permitted_aliases:
        approved = APPROVED.get(alias)
        if approved is None:
            continue
        matches = [entry for entry in discovered if entry.name == approved.name]
        if matches == [approved]:
            admitted[alias] = (deployment, approved)
    return admitted


def resolve(alias, offered, deployment, latest, permitted_aliases):
    active = expose(deployment, latest, permitted_aliases)
    if alias not in offered or active.get(alias) != offered[alias]:
        return "withheld"
    return "admitted"


def main():
    permit = {"policy_lookup"}
    extra = Definition("get_policy_summary", "Read a summary.", ("site",), ("summary",))
    edited = replace(POLICY, description="Read the current Site A approver.")
    discovery = (POLICY, extra)
    offered = expose(APPROVED_DEPLOYMENT, discovery, permit)
    assert list(offered) == ["policy_lookup"]
    assert resolve("policy_lookup", offered, APPROVED_DEPLOYMENT, discovery, permit) == (
        "admitted"
    )
    assert resolve("policy_lookup", offered, APPROVED_DEPLOYMENT, (edited,), permit) == (
        "withheld"
    )
    assert not expose(Deployment("acme-policy", "release-13"), discovery, permit)
    assert not expose(Deployment("other-policy", "release-12"), discovery, permit)
    assert not expose(APPROVED_DEPLOYMENT, (POLICY, POLICY), permit)
    assert not expose(APPROVED_DEPLOYMENT, discovery, set())
    print("Exposed:", list(offered))
    print("Changed definition: withheld")
    print("Other connector, other release, duplicate, or absent grant: withheld")


if __name__ == "__main__":
    main()
```

The initial discovery included an extra tool, yet only `policy_lookup` was exposed. The changed description withheld a previously offered call during resolution. A different connector, an unreviewed release, a duplicate name, and an absent route grant were all withheld. A live catalogue can change between a check and a subsequent network call. The hosted deployment and downstream enforcement must carry the approved identity and action contract across that gap. The local comparison alone guarantees only what was exposed or selected from the snapshots passed to it.

## 8.4.5.3 Try it during an urgent upgrade

The security team needs to replace release 12 today. Review confirms that release 13 changes the result schema. What happens to runs that have already proposed calls using the old schema?

**Worked answer.** Record release 13 and its reviewed definition as a new binding. Integration-test discovery, invocation, and response validation before activating it. Revoke the superseded binding if it can no longer be used. A proposed read under release 12 can be replanned or offered again with the new definition. A possible effect from an earlier write still needs reconciliation under its original intent, regardless of the connector upgrade. Even a pinned and qualified catalogue benefits from a topology in which a worker reading untrusted material has no privileged write path.

## Sources

- Defines discovery pagination, per-server tool naming, list-change notifications, schemas, and annotations. [MCP Tools, 2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)
- Describes what protocol version and capability negotiation establish. [MCP Lifecycle, 2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle)
- Gives practices for protecting releases and preserving release provenance. [NIST SP 800-218, Secure Software Development Framework Version 1.1](https://csrc.nist.gov/pubs/sp/800/218/final)

Verified on: 2026-12-28
