# Guide incident drills

Four postmortems from local exercises on Guide, a fictional policy assistant. The requests, tenant policies, and failures were synthetic. Each report records what the exercise observed and the evidence that verified recovery.

| Drill | First evidence to inspect |
| --- | --- |
| [Slow policy lookup](slow-policy-lookup.md) | A successful HTTP response and a slow child span |
| [Policy lookup unavailable](policy-lookup-unavailable.md) | A temporary failure response and a matching terminal outcome |
| [Approval passage lost during selection](approval-passage-lost.md) | A source found in search that disappears from the answer context |
| [Badge claim omitted during rendering](badge-claim-omitted.md) | Full evidence and a missing claim |

The companion runner is `code/6.8.3/run_drills.py` in the textbook workspace. It imports the FastAPI and LangGraph fixtures from `code/6.8.1` and `code/6.8.2`. The experiment used Python 3.13 with in-process requests and local trace export. The exact lookup duration varies across runs. The reports describe proposed follow-ups with example role owners.
