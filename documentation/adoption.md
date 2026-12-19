# Adopting smoothie-gate in Smoothieware

Keep the check advisory until the exact release has passed independent fork tests. Both firmware generations have run on test repositories with same-repository contributions. Those runs predate the branch and replay changes.

## Install on a test repository first

1. Use [the three workflow templates](../workflow-templates/dual-firmware/) as the source. Install identical copies of gate-dispatch.yml, gate-build.yml and gate-report.yml in .github/workflows on the trusted default branch. The gate test suite compares the two directories byte for byte.
2. Follow [trusted configuration](workflow-templates.md#trusted-configuration). Set the repository identity, workflow ID and default branch from the target repository. Configure the contribution branch separately.

| Repository | profile | allowed_base_branches |
| --- | --- | --- |
| Smoothieware/SmoothieV2 | v2-prime | ["unstable"] |
| Smoothieware/Smoothieware | v1-lpc1768 | ["edge"] |

3. Check the [GitHub event policy](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target). Public repositories block `pull_request_target` by default. Scope an active event policy to `.github/workflows/gate-dispatch.yml` and `.github/workflows/gate-report.yml`, allowing `pull_request_target` and `workflow_dispatch`. Keep the worker outside this exception. A startup failure with no jobs can indicate a missing policy. Read the run annotations.
4. Grant the dispatcher read access to repository contents and pull requests and permission to dispatch Actions. Keep contributor code inside the isolated worker. Only the trusted reporter publishes checks, pictures and comments. Review [model privacy](ai-privacy.md) before enabling inference.
5. Open an authorized test contribution from a separate fork. Inspect the check on the firmware head, the linked evidence and the single report comment. Push again, change the target branch and confirm stale reports cannot approve the new comparison. Verify failure and recovery with a compiler error and unavailable model.

The dispatcher observes base edits even when leaving the configured branches. Policy rejects an unlisted base before starting a worker. On a base edit, a separate reporter job cancels superseded checks for the same head after verifying the originating run. A failed withdrawal can leave a previously published success visible. Do not rely on that check for merge protection until supersession has been verified on GitHub.

When changing trusted branches, use the optional top-level `withdrawal_revisions` object in `GATE_POLICY_JSON`. Map each verified former workflow commit (full hash) to its former default branch name. Only cancellation accepts these entries. Remove them once obsolete successes are reconciled.

## Roll back

Disable dispatch first. Reconcile outstanding runs and publication journals before retrying uncertain writes. Restore the previous tested workflow files, variables, dependency pins and runtime digest together. Verify the restored combination on a harmless change before re-enabling automatic dispatch. Maintain the release and rollback record separately for each repository.
