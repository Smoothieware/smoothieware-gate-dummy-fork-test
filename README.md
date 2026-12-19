<h1 align="center">smoothie-gate</h1>
<p align="center"><strong>Someone opened a Smoothieware pull request and you need to know what it costs before you merge it?</strong><br>An automatic check that builds the PR, measures flash and RAM, reviews the code with AI and replays G-code through the simulator.</p>
<p align="center"><sub>GitHub Actions · C++ firmware · Python · GPL-3.0</sub></p>
<p align="center"><a href="#status">Status</a> · <a href="#what-the-gate-checks">Checks</a> · <a href="#how-it-reports">Report</a> · <a href="#setup">Setup</a> · <a href="#limits">Limits</a> · <a href="CLAUDE.md">Contributor notes</a></p>

> This README is the short version. Full documentation: [documentation/](documentation/README.md).

Use smoothie-gate to compare a firmware change with its base on [SmoothieV2](https://github.com/Smoothieware/SmoothieV2) Prime or [Smoothieware](https://github.com/Smoothieware/Smoothieware) V1 LPC1768. You get two build comparisons, a code review and a motion report.

On Linux with Python 3, run `bin/smoothie-gate run --help` from this checkout to see the available profiles. See [installation](documentation/install.md) for the remote compiler and simulator dependencies.

## Status

Local testing through ni-build covered four firmware builds per profile. V2 Prime matched all 30 motion references. The 26 V1 traces matched, but their human reviews remain open. A release check with an unreviewed reference reports incomplete coverage.

Historical GitHub tests used same-repository contributions. Keep the current workflows off production repositories until independent fork tests establish isolation and publication on the correct revision. See [adoption](documentation/adoption.md) and [limits](documentation/limits.md).

## What the gate checks

| Check | What it does | Fails the run? |
| --- | --- | --- |
| **Build** | Compile both revisions in Release and Debug. | A candidate build failure counts against the change only when the base builds. |
| **Size** | Build the PR and its base twice, optimized (default) and unoptimized (debugging). Report flash and RAM totals and the signed byte difference for both. Small growth is acceptable; the report shows the symbols that grew. | No. Informs. |
| **Code review** | Scan added lines against the firmware rules. Optional model review checks for defects such as leaks and missed error paths. | Only a confirmed deterministic violation blocks. |
| **Simulator** | Compare both firmware revisions with the stored reference and each other. | A confirmed unexplained mismatch fails. A flaky result leaves the comparison incomplete. |

### Simulator coverage

The V1 reference set covers Cartesian, delta, CoreXY and SCARA machines and uses including printing, milling, laser motion, tool changes, homing, probing and arcs. Each case has a G-code file, machine configuration and recorded step trace. V2 has a separate case set; some references have been reviewed, while scenario coverage remains incomplete. Neither simulator validates physical hardware.

### What it reuses

smoothie-sim already builds the real Smoothieware core for the PC, checks planner blocks and step timing, finds blocking waits, compares RAM and flash, and has a manual GitHub Actions workflow with a PR comment option. smoothie-gate calls those pieces instead of reimplementing them. See the [smoothie-sim README](https://github.com/arthurwolf/smoothie-sim).

## How it reports

The [local report](documentation/reading-the-report.md) shows the verdict and details for each stage. The GitHub reporter aims to update one comment per pull request and link the full artifact. Here is the layout of the optimized size table.

| Build | Flash (bytes) | RAM (bytes) |
| --- | --- | --- |
| Optimized, base | measured | measured |
| Optimized, PR | measured | measured |
| Change | `+N` or `-N` | `+N` or `-N` |

The same table is produced for the unoptimized build.

## Setup

For local use, follow [installation](documentation/install.md) and [local runs](documentation/local-run.md). For GitHub, review [the three workflows](documentation/workflow-templates.md) and [adoption](documentation/adoption.md).

- Permission to comment on pull requests.
- Optional [model review](documentation/ai-review.md) tries Copilot first on GitHub. Kilo fallback requires public code and an authenticated paid proxy.
- Separate untrusted build and trusted reporting jobs, with an execution boundary that prevents pull request code from tampering with the results. The current workflows need further security work and a real fork test.

## Limits

- The AI review gives advice and makes mistakes. A clean review does not mean the code is correct, and a flagged line is a question for a human, not a verdict.
- The simulator does not model SD, USB, network, spindle or panel hardware, and its step timing is approximate. See the [smoothie-sim limits](documentation/limits.md).
- Size numbers are only comparable when base and PR use the same toolchain version and build settings.
- Model review can send the diff and pull request text to a third party. Use `--no-model` for local checks without inference. See [privacy](documentation/ai-privacy.md).

## Project, help, and licence

Report problems in this repository's issue tracker with the PR link and the run log. Documentation: [documentation/](documentation/README.md). Contributor and agent notes: [CLAUDE.md](CLAUDE.md). Changes: [CHANGELOG.md](CHANGELOG.md).

smoothie-gate is [GPL-3.0-or-later](LICENSE), matching Smoothieware and smoothie-sim.
