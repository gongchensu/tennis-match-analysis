# Tennis Match Analysis

An independent Codex skill for singles video review and point charting. Combine cut segments, inspect serve and finish frames, check annotated points and generate JSON plus a filterable offline report. The reports and skill instructions are in Chinese.

Download and extract the [release](https://github.com/gongchensu/tennis-match-analysis/releases/latest). Use Python 3.10 or newer. Run `python3 install.py --video` on macOS or Linux, or `py -3.12 install.py --video` on Windows. The default location is `~/.agents/skills`. Python 3.12 is recommended. Omit `--video` to install offline for charting only. Use `--root` to set a different parent directory. An existing installation requires explicit `--upgrade` and will be backed up.

In a fresh chat, ask Codex to use `$tennis-match-analysis` with your match video, point list, clothing cues and known score. The skill also accepts a point,start,end CSV in video seconds or timestamps. See the [commands](README.md) and [field definitions](tennis-match-analysis/SKILL.md).

The scripts extract frames and aggregate reviewed events. They require evidence from the analyst or a point log to score shots. A missing event is unknown. Keep clip length separate from rally length and sample estimates separate from full-match results. Video playback in the report uses local files.
