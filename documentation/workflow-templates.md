# Dual-firmware workflow candidates

The files under `workflow-templates/dual-firmware/` are installation candidates. They are the source for all three files in `.github/workflows/`. Tests compare the copies byte for byte. Historical tests on both generations predate the current dispatch changes. Install them in place of the legacy `gate-pr.yml` and `gate-comment.yml`. Neither successful lint nor local tests establish GitHub behavior, fork isolation or correct publication.

`gate-dispatch.yml` handles pull-request metadata with permission to dispatch an exact default-branch worker. It checks out trusted gate code only. Set `allowed_base_branches` to `["unstable"]` for SmoothieV2 or `["edge"]` for Smoothieware. Include master only by explicit policy. A change to the base branch triggers reevaluation. Keep the worker on the trusted default branch. Its one-shot dispatch receipt records an uncertain request before sending it; reconcile an uncertain outcome through GitHub before manually retrying. The uploaded receipt contains no full policy or credentials.

`gate-build.yml` requires a pull-request number and a comparison digest. Every authenticated pull request read resolves the target through its exact Git branch ref because pull request metadata can retain an earlier base. The dispatcher hashes the repository identities, number, target branch and both revisions. The worker and reporter recompute that value from GitHub and compare it with the run title before processing any artifact. A superseded run cannot publish a missing-artifact error on a newer head. Install dispatch, worker and reporter together and retrigger older unbound runs with a fresh event. The authenticated API adapter derives the current firmware repositories and revisions, and verifies the active workflow attempt. Base and head objects are checked out separately without persistent credentials. Source preparation exports exact committed blobs and a bounded textual diff, excluding dirty files and external filters. The head object store can read the trusted base object store through Git's alternate-object mechanism; no contributor command is used to fetch dependencies.

The worker retains and verifies gate, simulator, library and case inputs. Compiler downloads are bounded and their canonical archive hashes are verified before extraction. Compilation, measurement, replay and chart replay share one digest-pinned container runtime with no network, credentials, daemon socket or writable host output. The host's read-only GitHub token remains available to trusted freshness checks. The runner label `ubuntu-24.04` selects an operating-system series; it does not pin an immutable host image. The workflow records the actual host image version in its log.

The worker uploads selected JSON only after successful artifact preparation, including for a current failed check. Missing or stale results cannot become a successful job. Artifact names bind the run and attempt. A separate trusted reporter must authenticate the completed run and bounded archive again before publishing a check on the firmware head or editing a PR comment. The worker dispatches the reporter with `run_id` and `pr_number`. Reports share one concurrency group per pull request. The reporter checks the supplied number against the authenticated build before publication. Test the complete sequence on a fork before adoption.

## Trusted configuration

Repository variables select `GATE_REPO`, full-commit `GATE_REF`, `SIM_REPO`, full-commit `SIM_REF` and `GATE_POLICY_JSON`. The V2 profile also needs `SIM_LIBRARY_REPO`. Neither the dispatch nor the build candidate holds model credentials.

## What the report adds

Set `publisher_bot.id` and `publisher_bot.login` to the verified bot account and `publisher_bot.app_id` to the application that owns its checks. The reporter verifies the comment before publishing success. For failures it posts the failing check first. If a write has an uncertain outcome, compare the journal with the check’s external ID and the bot comment stamp before retrying. An existing check for the same attempt requires reconciliation. Each attempt uses a separate picture directory. After an uncertain upload the reporter checks the stored bytes before reusing a picture.

The report job runs no pull request code. It adds a model review, a message to the contributor and the size and step pictures. The pull request diff and text are passed to the model as untrusted data. Each addition is optional: if it fails, the report publishes without it and the pattern scan from the checks stays.

- Models: GitHub Copilot first (permission `copilot-requests: write`; optional secret `COPILOT_GITHUB_TOKEN`), then the Kilo Gateway free router when public visibility and the `AI_PAID_PROXY_URL` secret permit it. See [AI review](ai-review.md).
- `AI_BASE_URL`, `AI_MODELS` (repository variables) and `AI_API_KEY` (secret): optional, for another fallback service.
- A branch named `gate-images` must exist for the pictures. The report job therefore has `contents: write`.

The policy JSON supplies repository name and numeric identity, worker workflow ID and path, default branch, allowed base branches, and `profile` (`v1-lpc1768` or `v2-prime`). Its `pins` supply `gate_ref`, `sim_ref`, `controller_sha256`, `simulator_sha256`, `toolchain_sha256` and `runtime_image` as a repository reference with a SHA-256 digest. V2 additionally requires `shared_library_ref` and `shared_library_sha256`. These values must describe reviewed, reproducible inputs; the helpers reject mismatches rather than choosing new pins automatically.

The worker's installed filename must match the policy's workflow path, and its API workflow ID must match the policy. The dispatcher and worker must use the same trusted policy. Keep the worker run name unchanged: the authenticated API parser uses its strictly bounded pull-request-number format. Policy changes can invalidate outstanding runs, which then need a fresh dispatch.

## Acceptance before adoption

Verify the complete reporter and provision the pinned runtime before installation. Exercise both firmware profiles with known-good and known-bad changes, a real fork, a changed PR during execution, reruns and stale artifacts, missing artifacts, compiler/model outages, cancellation and hostile returned files. Verify the check's head revision, conclusion and single-comment update from actual GitHub API readback. Physical-board behavior remains outside simulator acceptance.

## Retention and recovery

All three workflow templates request seven days of artifact retention. Download any needed evidence before expiry. Pictures live on the separate `gate-images` branch. Artifact expiry does not remove them. Check for links from current comments before removing any pictures. An expired or rejected build artifact requires a fresh build. Do not recover a successful verdict from the comment alone.

## Lessons from the first real runs

- GitHub does not fire `workflow_run` for a run created with the Actions token. The dispatcher creates the build run that way, so `gate-report.yml` is started by `workflow_dispatch`: a last trusted job in `gate-build.yml` (only `actions: write`, no checkout, no pull-request code) asks for the report, and the reporter waits up to five minutes for that build run to complete, then authenticates the exact run through the API as before.
- The reporter needs `pull-requests: write` as well as `issues: write` to comment on a pull request. Without it the comment write returns HTTP 403 and the report ends as an uncertain outcome.
- GitHub may replace a check's `details_url` with its own check page; the publisher accepts that one alternative on readback and nothing else.
- A pull-request comment from the legacy gate has the report marker but no execution stamp, so the new reporter refuses to overwrite it. Delete the legacy bot comments when migrating.
- Pins must be computed from a fresh clone of the exact commit, not from a working tree: Git normalizes file modes (a 744 script becomes 755), which changes the simulator and controller digests.

## Rust simulator releases
For a simulator with `checkers/rust_exec.py`, build the matching Linux x86-64 release checker, verify it in the pinned runtime and on the runner, and set `pins.checker_sha256` to its lowercase SHA-256. Include the same executable at `checkers/smoothie-sim-checks` in the frozen simulator digest. Keep it outside the source checkout. Publish the verified binary at `https://assets.smoothieware.org/smoothie-gate/<digest>/smoothie-sim-checks` before enabling the workflows. Keep previous versions for rollback. Python-only releases omit this pin. A download failure stops the worker. The reporter can publish the authenticated deterministic result without optional model review.

On base edits a separate reporter job checks the bot, head, pull request and original workflow run before cancelling an obsolete check. It shares the report concurrency group and has no model credentials. Verify the old check and the new publication separately.
