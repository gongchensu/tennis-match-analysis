"""Rebuild a singles scoreboard from reviewed points, in display order."""
import argparse
import csv
import json
from pathlib import Path

from match import FIELDS, check, read, seconds, validate

PLAYERS = "AB"
FORMAT = "tennis-scoreboard/1"


def apply_changes(rows, changes):
    """Apply all decisions before replay. Keep original inputs untouched."""
    result = [dict(row) for row in rows]
    index = {r["point"]: r for r in result}
    check(len(index) == len(result), "Repeated chart ID")
    seen = set()
    log = []
    for change in changes:
        p = change.get("point")
        winner = change.get("winner")
        reason = (change.get("evidence") or "").strip()
        check(p in index and p not in seen, f"Unknown or repeated correction #{p}")
        check(winner in ("A", "B") and reason, f"Need winner and evidence at #{p}")
        seen.add(p)
        row = index[p]
        previous = row.get("winner") or row.get("provisional")
        log.append(dict(point=p, previous=previous, winner=winner,
                        previous_evidence=row.get("evidence"), evidence=reason,
                        previous_finish=row.get("finish", "")))
        # The point winner can stay the same when an untouched shot becomes an error.
        if change.get("finish") and change["finish"] != row.get("finish"):
            for key in ("last_hitter", "last_result", "stroke"):
                row[key] = ""
            if row.get("finish") == "df":
                row["serve"] = ""
            if row.get("finish") in ("ace", "return") or change["finish"] in ("ace", "df"):
                for key in ("returned", "shots", "third", "return_side"):
                    row[key] = ""
        # A reversed outcome invalidates dependent shot annotations.
        if previous != winner:
            for key in ("finish", "stroke", "returned", "third", "shots", "serve",
                        "return_side", "net", "front", "last_hitter", "last_result"):
                row[key] = ""
        if ("finish_checked" in row or "finish_checked" in change) and (
                previous != winner or change.get("finish") or change.get("finish_checked")
                or change.get("last_hitter") or change.get("last_result")):
            row["finish_checked"] = "yes" if change.get("finish_checked") == "yes" else ""
        for key in FIELDS:
            if key not in ("point", "phase", "start", "end", "last_start", "segments",
                           "near", "server") and change.get(key):
                row[key] = change[key]
        log[-1]["finish"] = row.get("finish", "")
        row.update(winner=winner, evidence=reason, provisional="", corrected="yes")
    return validate(result), log


def display(raw, tiebreak):
    if tiebreak:
        return list(map(str, raw))
    if min(raw) >= 3:
        return ["AD" if n > min(raw) else "40" for n in raw]
    return [("0", "15", "30", "40")[n] for n in raw]


def replay(rows, names=("A", "B"), *, no_ad=False, preview=False, tb=7):
    validate(rows)
    check(len(names) == 2 and all(s.strip() for s in names), "Two names required")
    check(tb in (7, 10), "Expected 7 or 10 for set tiebreak")
    points, sets = [], []
    raw, games = [0, 0], [0, 0]
    label = None
    first = None
    uncertain = False
    for row in rows:
        p = row["point"]
        note = f" at #{p}"
        winner = row["winner"]
        guess = row.get("provisional", "")
        check(not guess or not any(row[k] for k in ("finish", "shots", "returned", "serve", "net", "stroke", "return_side", "third", "front")),
              "Keep tentative shot annotations in evidence only" + note)
        check(not (winner and guess), "Conflicting decision fields" + note)
        if not winner:
            check(preview and guess in ("A", "B") and row["evidence"].strip(),
                  "Review missing winner or evidence" + note)
            winner = guess
        if label is None:
            label = row.get("set") or str(len(sets) + 1)
            check(label.strip() and label not in {s["set"] for s in sets},
                  "Repeated set label" + note)
        check(not row.get("set") or row["set"] == label, "Check set boundary" + note)
        game = sum(games) + 1
        check(not row.get("game") or row["game"] == str(game),
              "Check game boundary or missing points" + note)
        tie = games == [6, 6]
        # Verify known servers within this set. A new set can be nonconsecutive.
        flip = (game - 1 + ((sum(raw) + 1) // 2 if tie else 0)) % 2
        if row["server"]:
            inferred = PLAYERS.index(row["server"]) ^ flip
            if first is None:
                first = inferred
            check(first == inferred, "Server conflicts with game order" + note)
        before = display(raw, tie)
        item = dict(point=p, set=label, game=game, games=games.copy(), score=before,
                    server=row["server"], tiebreak=tie, winner=winner,
                    evidence=row["evidence"], provisional=bool(guess),
                    corrected=row.get("corrected") == "yes", uncertain_before=uncertain,
                    start=seconds(row["start"]) if str(row["start"]) else None)
        uncertain |= bool(guess)
        i = PLAYERS.index(winner)
        raw[i] += 1
        game_end = max(raw) >= (tb if tie else 4) and (
            (no_ad and not tie) or abs(raw[0] - raw[1]) >= 2)
        set_end = False
        if game_end:
            games[i] += 1
            raw = [0, 0]
            set_end = tie or (max(games) >= 6 and abs(games[0] - games[1]) >= 2)
        item.update(after=display(raw, False if game_end else tie),
                    games_after=games.copy(), game_end=game_end, set_end=set_end)
        points.append(item)
        if set_end:
            sets.append(dict(set=label, games=games, provisional=uncertain))
            games, label, first, uncertain = [0, 0], None, None, False
    return dict(format=FORMAT, names=list(names), no_ad=no_ad, tiebreak_to=tb,
                sets=sets, points=points, preview=any(r["provisional"] for r in points))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chart", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--names", nargs=2, default=["A", "B"])
    parser.add_argument("--no-ad", action="store_true")
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--tiebreak", type=int, choices=(7, 10), default=7)
    parser.add_argument("--changes", type=Path)
    parser.add_argument("--save-chart", type=Path)
    parser.add_argument("--review", type=Path)
    parser.add_argument("--expect", nargs="+", help="Completed sets, e.g. 6-4 7-6")
    args = parser.parse_args()
    targets = [p.resolve() for p in (args.output, args.save_chart, args.review) if p]
    check(len(set(targets)) == len(targets) and not any(p.exists() for p in targets),
          "Choose distinct new output paths")
    rows = read(args.chart)
    changes = read(args.changes) if args.changes else []
    check(not args.changes or changes, "Empty changes file")
    rows, log = apply_changes(rows, changes)
    result = replay(rows, args.names, no_ad=args.no_ad, tb=args.tiebreak, preview=args.preview)
    result["changes"] = log
    scores = ["-".join(map(str, s["games"])) for s in result["sets"]]
    if args.expect:
        check(result["points"][-1]["set_end"] and scores == args.expect,
              f"Unexpected result or incomplete set. Reviewed sets: {scores}")
    if args.review:
        template = Path(__file__).with_name("score_review.html").read_text(encoding="utf-8")
        payload = json.dumps(result, ensure_ascii=False).replace("<", r"\u003c")
        with args.review.open("x", encoding="utf-8") as out:
            out.write(template.replace("SCORE_DATA", payload))
    if args.save_chart:
        fields = list(dict.fromkeys(k for row in rows for k in row))
        with args.save_chart.open("x", encoding="utf-8-sig", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2, ensure_ascii=False)
    print("Points", len(rows), "sets", scores, "corrections", len(log),
          "provisional", sum(p["provisional"] for p in result["points"]))


if __name__ == "__main__":
    main()
