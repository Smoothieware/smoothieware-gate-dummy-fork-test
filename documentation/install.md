# Install

smoothie-gate is a Python 3 controller with external build and simulator dependencies.

1. Clone this repository and [smoothie-sim](https://github.com/arthurwolf/smoothie-sim) side by side, so that `../smoothie-sim` exists. Another place works if you set `SMOOTHIE_SIM` or pass `--sim-dir`.
2. Have a Smoothieware git checkout (the repository you want to check).
3. For a local run you need `ni-build`, which sends the ARM and simulator compiles to a remote build machine. Hosted workers use a digest-pinned container. For a Rust-backed smoothie-sim, set `SMOOTHIE_SIM_CHECKS` to the absolute path of the matching release checker. V2 also requires the matching `lib-smoothie` checkout beside the simulator. See [local runs](local-run.md).
4. Optional: put `bin/` on your `PATH` to get the `smoothie-gate` command.

Check the install with `python3 -B tests/run_all.py`; all tests should pass.
