# Tuning the AI review prompts

Prompts are files in `prompts/`: `review-rules.md` (Smoothie developer rules) and `review-general.md` (bugs, leaks, undefined behaviour). `rules.json` is a copy of smoothie-sim's table of forbidden blocking calls; the unit tests fail if it drifts from `../smoothie-sim/rules.json`, so change it in smoothie-sim first.

Use [V2 history](../replay/v2.json) or [V1 history](../replay/v1.json) to compare the original objection with the accepted revision. Read the linked review before scoring a match. A finding elsewhere in the diff can have the same category.

Run `python3 scripts/replay_review.py --help` for the options. Use `--prs replay/v2.json` or `--prs replay/v1.json` with `--repo` pointing to a checkout containing all the commits, or `--diff-dir` pointing to files named by the full head hash followed by `.diff`. Use a new output directory per run. The replay rejects bytes that disagree with the recorded hash. Merged controls use the three-dot Git diff. For V1 objection snapshots use the GitHub compare diff for the recorded base and head. Two older conversation labels have no confirmed objection commit.

Start with `--no-model`. Record deterministic hits, false blocks and misses separately from model findings. Keep a fresh holdout set for each tuning pass. A model finding needs a quoted changed line. Preserve uncertainty and follow the [review privacy rules](ai-privacy.md).
