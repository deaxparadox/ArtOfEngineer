# Release and recovery rehearsal

## Local checks

Use the variables and checkpoints in the [lab guide](README.md). Run from the `result-state` branch after the two patches. Use a detached worktree, a second checkout sharing the repository's history, to preserve the old code for comparison.

```sh
git worktree add --detach "$freight_workspace/old" legacy-fixed
"$freight_python" -B "$freight_lab/check_mixed_versions.py" \
    "$freight_workspace/old" "$freight_workspace/repo"
git worktree remove "$freight_workspace/old"
```

The checker seeds one file using the repaired old code. Both versions return the same summary for blank include. Updated code with the flag on returns ready for F-1042 on opt-in, while an old server or an updated server with the flag off returns the documented unsupported error. The old code can still read the file afterward.

To run the local fixture manually, use `"$freight_python" -B serve.py` for the default-off app or add `--result-state` to enable it. The command binds to an available loopback port and prints its address. In another local shell, paste the printed address when asked.

```sh
printf 'Loopback address: '
read -r freight_url
curl -fsS -H 'Authorization: Bearer lab-acme' "$freight_url/orders/ord-1?include="
curl -fsS -H 'Authorization: Bearer lab-acme' "$freight_url/orders/ord-1?include=result_state"
```

The first query returns F-1042's two-field summary. Run the second query with the flag on to see `result_state: ready`. The flag-off server returns 400 for the second query. Stop the fixture with Ctrl-C.

## Example rollout sequence

These are release decisions for the scenario. The lab verifies the local code and compatibility, and has no production fleet.

1. Release the blank-include repair independently. Check omitted and blank summaries and the unchanged unsupported error.
2. Deploy the new binary with opt-in disabled. Verify that pre-existing data is readable. No database migration or background write is introduced.
3. Confirm all replicas serving the pilot recognize the option before the client sends it. Enable the smallest routed cohort and verify the pending and ready samples and legacy response. Examine error rate and latency for the opt-in path and its comparable legacy cohort, and database query and pool wait.
4. Expand only after the agreed health window and workload checks. Keep the client and server switch owners and the stop condition in the release notes.

## Recovery rehearsal

In the rollout, stop new opt-in requests or move the pilot onto a supported path first. Confirm legacy summaries and check the legacy error rate. Disable server enablement after the affected clients fall back to summary. If the new binary needs to be removed, redeploy the repaired old one. There is no schema change to reverse. A reverted flag does not withdraw a response already delivered.

For a version-control rehearsal in the disposable fixture, make an inverse commit on a separate branch.

```sh
git switch -c recovery feature-ready
git revert --no-edit feature-ready
"$freight_python" -B -m unittest -v
"$freight_python" -B "$freight_lab/probe_legacy.py"
git switch result-state
```

The tested recovery retains the four legacy-fixed tests and restores HTTP 200 for blank include. It reverses the feature commit without undoing the compatibility repair.
