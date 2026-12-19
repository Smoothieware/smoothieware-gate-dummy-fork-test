# Reading the report

The top line is the worst status of all checks: pass, skipped (ignored when other checks ran), warn, error, fail.

- **fail**: the candidate fails to compile against a working base, the deterministic scan proves a violation, or repeated simulation confirms an unexplained difference against a reviewed reference. Fix it or explain it.
- **warn**: advice. Size growth above the threshold, an AI finding. A maintainer decides.
- **skipped**: a check could not run, for example the AI model was unreachable. The reason is in the details.
- **error**: a required check lacks evidence. Check the baseline build, reference reviews and stage diagnostics before drawing conclusions about the change.

Size tables compare the base and candidate in Release (-O2) and Debug (-O0). The V1 Debug measurement uses an enlarged flash region. Negative remaining space means the image exceeds physical capacity. Never flash a measurement build.

## Memory map and legend

Read the byte counts before the bars. Blue shows memory used by both revisions, orange shows growth and green shows space freed. The V2 usage bars include alignment gaps. The change bars compare allocated bytes. A bank can overflow even with no change in allocated bytes. The default warning thresholds are more than 64 extra flash bytes or 4 extra static RAM bytes. Size alone gives advice.

For V1 the simulator calls its shared memory layout `lpc1769`. The gate builds `LPC1768/main.elf` and uses the LPC1768 limits of 512 KiB flash, 32 KiB main RAM and 32 KiB AHB RAM.

## Message to the contributor

At the bottom, an AI-written message thanks the contributor and lists what must change and what is nice to have, with short suggested code or diffs. The suggestions can be naive and are only general directions. It is advice: it never changes the overall status, and it is left out when the model is unavailable.

## Step charts (simulator section)

Each case with differing steps expands to one chart. All panels of the "Whole case" part share one time axis (ms from the start of the case). Blue is the reference (base firmware), orange is this pull request, red marks a difference. "Speed" is mm/s per motor, "Position drift" is the number of steps this PR is ahead (+) or behind (-). The zoom shows STEP pulses and the DIR level as a logic analyzer would, with a circle on the first pulse that moved; the violet band in the top part shows where the zoom sits. The numbers table repeats the totals and the worst blocks.
