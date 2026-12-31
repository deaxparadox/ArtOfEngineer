# Show result availability on the freight order read

Acme's dispatcher opens F-1042 and needs to know whether a result is available. The existing summary contains the order ID and invoice number. Legacy dashboards send either no `include` or an explicit blank. They must keep receiving the exact two summary fields.

## Decision

Allow `GET /orders/{id}?include=result_state` when the feature is enabled. It returns the summary plus `result_state`. A committed result for the order's authenticated tenant and ID gives `ready`. Absence gives `pending`. The field describes availability and does not promise execution progress or a completion time. The scoped read creates no business effects.

Check result existence inside the order query, matching both tenant and ID. This uses the current tables and avoids a new lifecycle record or a separate client request. A separate endpoint becomes useful if the UI needs an independent caching or refresh policy. A push or event-history design requires subscription, replay and visibility guarantees if the product later needs them.

## Evidence and rollout

Repair blank query handling in a separate change. Test exact legacy fields, disabled and enabled requests, pending and ready states, and two tenants with the same display ID. Rehearse both revisions against the original schema file. Deploy server support with the option disabled, then enable a cohort only when client routing and version support are confirmed. Coordinate client fallback before withdrawing server support.

The load and freshness of production polling are open questions. Verify query and connection-pool demand at the expected polling rate, and confirm how storage visibility affects readiness. A local SQLite check establishes the response behavior exercised by the fixture.
