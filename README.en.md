# Tennis Match Analysis

An independent Codex skill for singles video review and point charting. Combine cut segments, inspect serve and finish frames, check annotated points and generate JSON plus a filterable offline report. The reports and skill instructions are in Chinese.

## Preview limits and checkpoints in v1.2.0

Keep full review sheets and audio local. Before sending any preview, run `python3 tennis-match-analysis/scripts/preview_budget.py --work work reserve work/crop.jpg`. Send only on exit code 0. Both skills share a local ledger in the same work directory. The default estimates switch to smaller batches at 30 MiB and stop media at 45 MiB. These are precautions. Actual request limits vary. Without readable session history, the helper uses a smaller allowance. Save review tables with `checkpoint.py save` and verify the snapshot with `checkpoint.py verify` before resuming unresolved points. See the [workflow](tennis-match-analysis/references/previews.md).

Download and extract the [release](https://github.com/gongchensu/tennis-match-analysis/releases/latest). Use Python 3.10 or newer. Run `python3 install.py --video` on macOS or Linux, or `py -3.12 install.py --video` on Windows. The default location is `~/.agents/skills`. Python 3.12 is recommended. Omit `--video` to install offline for charting only. Use `--root` to set a different parent directory. An existing installation requires explicit `--upgrade` and will be backed up.

In a fresh chat, ask Codex to use `$tennis-match-analysis` with your match video, point list, clothing cues and known score. The skill also accepts a point,start,end CSV in video seconds or timestamps. See the [commands](README.md) and [field definitions](tennis-match-analysis/SKILL.md).

The scripts extract frames and aggregate reviewed events. They require evidence from the analyst or a point log to score shots. A missing event is unknown. Keep clip length separate from rally length and sample estimates separate from full-match results. Video playback in the report uses local files.

## Scoring in v1.1.1

Start at the first point of a set and review each winner and evidence field. Run `python3 tennis-match-analysis/scripts/scoreboard.py chart.csv scores.json --names A B --review review.html`. Standard advantage scoring is the default. Use `--no-ad` for a deciding point and `--tiebreak 10` for a ten-point tiebreak at 6-all. The local review page exports a point,winner,evidence CSV. Replay with `--changes changes.csv --save-chart revised.csv` and new output paths. Optional provisional decisions require `--preview` and stay out of confirmed win counts. Use the JSON with tennis-rally-cut v1.3.0 or later for overlays.


## Reviewing finishes

Use `stats chart.csv stats.json --check-winners` before publishing. For a winner or ace, record the final contact (`last_hitter`) and in-bounds result (`last_result=in`). Separately verified finishes may use `finish_checked=yes`. Conflicting evidence still fails validation. A confirmed point winner alone does not verify the finish. The report includes aces in winners and double faults in unforced errors. Each point counts once. The JSON keeps exclusive raw counts as well as the inclusive totals.
