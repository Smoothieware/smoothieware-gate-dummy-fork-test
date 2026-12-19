# Updating a reference trace

Keep the original reference and reproduce the difference on both revisions. Check the first changed pulse, direction, timing and command response against the intended firmware change. If the base also disagrees with the stored trace, investigate the baseline first.

Set `CASES` to the case directory for the selected generation, `CASE` to one case name, `SIM` to the matching candidate simulator and `OUT` to a new scratch output directory. Run on the isolated build host.

Use an existing empty output folder outside the case tree. Set `CASE` to the case name, `REVISION` to the full firmware commit and `REASON` to the intended change. The recorder leaves the original intact. Review the proposed `<case>.trace` and its digest in `reference-proposal.json` before copying a trace to `expected.trace`. A proposal cannot count as a gate result.

```sh
python3 scripts/sim_stage.py --sim "$SIM" --cases "$CASES" --out "$OUT" --only "$CASE" --record --reason "$REASON" --revision "$REVISION"
```

Include the proposed trace and reason with the firmware change. When references live in the gate repository, link a companion gate change to the exact firmware base and head. Keep the old gate revision available. Record the simulator digest and independent review in [case metadata](adding-a-case.md). A contributor cannot approve the replacement by supplying a new trace in the firmware tree.

The current comparison uses one trusted reference for both revisions. Replacing it before the firmware lands would make the old base disagree. Keep the discrepancy visible and the gate advisory until maintainers review the transition. Verify the new baseline against the accepted firmware before switching the trusted gate and controller pins together. Revert both pins together if verification fails. Automated approval across two reference versions remains unverified.
