"""Local singles charting. Python 3.10+. Only sheets needs OpenCV and NumPy."""
import argparse
import csv
import json
import math
import statistics
from pathlib import Path
from itertools import groupby

FIELDS = ("point phase start end last_start segments near server serve return_side "
          "returned shots net winner finish stroke evidence third front last_hitter last_result").split()
OPTIONS = dict(last_hitter="A B", last_result="in out net fault", near="A B", server="A B", serve="1 2 DF", return_side="FH BH",
               returned="in miss", third="yes no", front="yes no", net="A B both none", winner="A B",
               finish="ace df return winner forced unforced net out other", stroke="FH BH volley overhead serve")
OTHER = {"A": "B", "B": "A"}


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def seconds(value):
    parts = str(value).strip().split(":")
    check(1 <= len(parts) <= 3, "Bad timestamp")
    n = 0
    for i, token in enumerate(parts):
        x = float(token)
        check(math.isfinite(x) and x >= 0 and (i == 0 or x < 60), "Bad time " + str(value))
        n = n * 60 + x
    return round(n, 5)


def read(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def seed(rows):
    groups = []
    previous = -1
    for r in rows:
        if (r.get("类型") or "").strip() in ("热身", "热身回合", "warmup"):
            continue
        key = str(r.get("回合编号") or r.get("point") or "").strip()
        check(key, "Point ID required")
        start = seconds(r.get("成片开始") or r["start"])
        end = seconds(r.get("成片结束") or r["end"])
        check(start >= previous and end > start, "Overlap or reversed timestamp at " + key)
        previous = end
        groups.append((key, start, end))
    seen = set()
    for key, group in groupby(groups, lambda item: item[0]):
        check(key not in seen, "Split point " + key)
        seen.add(key)
        clips = list(group)
        row = dict.fromkeys(FIELDS, "")
        row.update(point=key, start=clips[0][1], end=clips[-1][2],
                   last_start=clips[-1][1], segments=len(clips))
        yield row


def validate(rows):
    check(rows, "No points")
    previous = -1
    seen = set()
    for r in rows:
        r.setdefault("third", "")
        r.setdefault("front", "")
        r.setdefault("last_hitter", "")
        r.setdefault("last_result", "")
        check(set(FIELDS).issubset(r) and None not in r and None not in r.values(), "Malformed chart")
        key = r["point"]
        check(key.strip() and key not in seen, "Missing or duplicate point " + key)
        seen.add(key)
        msg = "Invalid point " + key + " / "
        times = [r[f] for f in ("start", "last_start", "end", "segments")]
        if any(str(t) for t in times):
            check(all(str(t) for t in times), msg + "incomplete time")
            a, b, z = map(seconds, times[:3])
            check(previous <= a <= b < z and int(r["segments"]) > 0, msg + "time or segments")
            check((a == b) == (int(r["segments"]) == 1), msg + "last_start")
            previous = z
        for field, codes in OPTIONS.items():
            check(not r[field] or r[field] in codes.split(), msg + field)
        s, w, f, ret = (r[k] for k in ("server", "winner", "finish", "returned"))
        if any(r[k] for k in ("winner", "finish", "returned", "serve", "shots", "net", "stroke", "return_side", "third")):
            check(r["evidence"].strip(), msg + "need evidence")
        if any(r[k] for k in ("returned", "serve", "shots", "return_side", "third")) or f in ("ace","return","df"):
            check(s, msg + "need server")
        if r["front"]:
            check(r["near"] and r["evidence"].strip(), msg + "need near and evidence")
        if f:
            check(w, msg + "finish needs winner")
        hitter, result = r["last_hitter"], r["last_result"]
        if hitter or result:
            check(w and r["evidence"].strip(), msg + "record winner and last shot evidence")
            direct = f in ("winner", "ace")
            error = f in ("forced", "unforced", "net", "out", "return", "df")
            if direct or error:
                check(not hitter or hitter == (w if direct else OTHER[w]), msg + "last hitter / finish")
                check(not result or (result == "in") == direct, msg + "landing / finish")
            if hitter and result:
                check((hitter == w) == (result == "in"), msg + "last hitter / landing")
            if result and f in ("net", "out", "df"):
                check(result == ("fault" if f == "df" else f), msg + "last result")
            check(result != "fault" or f == "df", msg + "fault requires double fault")
        if f == "df" or r["serve"] == "DF":
            check(f == "df" and r["serve"] == "DF" and w == OTHER[s]
                  and not ret and not r["return_side"] and not r["shots"]
                  and r["net"] in ("","none") and r["stroke"] in ("","serve")
                  and not r["third"], msg + "double fault")
        if r["third"] == "yes":
            check(ret == "in", msg + "third needs a return in play")
        if ret == "miss":
            check(f in ("", "ace", "return", "other", "forced", "unforced", "net", "out"), msg + "unreturned serve finish")
        if f == "ace":
            check(s == w and ret == "miss" and not r["return_side"], msg + "ace")
        if f == "return":
            check(ret == "miss" and w == s, msg + "return error")
        if ret == "miss":
            check(w == s, msg + "unreturned")
        if r["shots"]:
            n = int(r["shots"])
            check(r["third"] != "no" or n <= 2, msg + "missing third shot")
            check(n >= 1 and (not ret or (ret == "in") == (n >= 2)), msg + "legal shots")
            check(not w or (s == w) == (n % 2 == 1), msg + "last legal shot / winner")
    return rows


def ratio(num, den):
    return dict(n=num, total=den, pct=round(100 * num / den, 1) if den else None)


def summarize(rows, player):
    srv = [r for r in rows if r["server"] == player]
    rec = [r for r in rows if r["server"] == OTHER[player]]
    def wins(rs):
        return ratio(sum(r["winner"] == player for r in rs), sum(bool(r["winner"]) for r in rs))
    def known(rs, key, val):
        return ratio(sum(r[key] == val for r in rs), sum(bool(r[key]) for r in rs))
    def duration(r):
        return seconds(r["end"]) - seconds(r["last_start"])
    timed = [r for r in srv if str(r["segments"])]
    times = list(map(duration, timed))
    out = dict(points=wins(rows), service_points=len(srv), reception_points=len(rec),
               single_clip=ratio(sum(int(r["segments"]) == 1 for r in timed), len(timed)),
               near_points=sum(r["near"] == player for r in rows),
               front_seen=known([r for r in rows if r["near"] == player], "front", "yes"),
               third_played=known(srv, "third", "yes"), timed=len(timed),
               return_in_count=sum(r["returned"] == "in" for r in rec),
               unknown_return=sum(not r["returned"] and r["serve"] != "DF" for r in rec),
               first_in=known(srv, "serve", "1"), serve_won=wins(srv), receive_won=wins(rec),
               first_won=wins([r for r in srv if r["serve"] == "1"]),
               second_won=wins([r for r in srv if r["serve"] in ("2", "DF")]),
               double_faults=known(srv, "serve", "DF"),
               returned=known(rec, "returned", "in"),
               net_won=wins([r for r in rows if r["net"] in (player, "both")]),
               net_points=sum(r["net"] in (player, "both") for r in rows),
               short_s=sum(t <= 6.00001 for t in times), long_s=sum(t >= 14.99999 for t in times),
               median_s=round(statistics.median(times), 2) if times else None)
    for side in ("FH", "BH"):
        out[side+"_return"] = known([r for r in rec if r["return_side"] == side], "returned", "in")
    for name, lo, hi in (("1_4",1,4), ("5_8",5,8), ("9_plus",9,math.inf)):
        out[name] = wins([r for r in rows if r["shots"] and lo <= int(r["shots"]) <= hi])
    for code in "winner ace forced unforced net out return".split():
        who = player if code in ("winner", "ace") else OTHER[player]
        out[code] = sum(r["finish"] == code and r["winner"] == who for r in rows)
    # Keep exclusive raw fields stable. These display totals include their subcategories.
    out["winners_including_aces"] = out["winner"] + out["ace"]
    out["unforced_including_df"] = out["unforced"] + out["double_faults"]["n"]
    return out


def stats(rows, *, check_winners=False):
    validate(rows)
    if check_winners:
        for r in rows:
            if r["finish"] in ("winner", "ace") and r.get("finish_checked") != "yes":
                check(r["last_hitter"] == r["winner"] and r["last_result"] == "in",
                      "Check final contact and landing before awarding winner at #" + r["point"])
    def block(group):
        return dict(count=len(group),
                    classified=sum(r["finish"] in ("ace", "winner", "forced", "unforced", "df") for r in group),
                    unknown_winner=sum(not r["winner"] for r in group),
                    unknown_server=sum(not r["server"] for r in group),
                    unknown_serve=sum(not r["serve"] for r in group),
                    unknown_net=sum(not r["net"] for r in group),
                    unknown_shots=sum(not r["shots"] and r["serve"] != "DF" for r in group),
                    **{p: summarize(group, p) for p in "AB"})
    return {"all":block(rows), "phases":{k:block([r for r in rows if r["phase"] == k])
            for k in dict.fromkeys(r["phase"] for r in rows) if k}}


def sheets(rows, video, directory, points):
    import cv2 as cv
    import numpy as np
    out = Path(directory)
    out.mkdir(exist_ok=True, parents=True)
    v = cv.VideoCapture(str(video))
    fps = v.get(cv.CAP_PROP_FPS)
    check(v.isOpened() and fps > 0, "Cannot read video")
    found = 0
    for i, r in enumerate(rows, 1):
        if points and r["point"] not in points:
            continue
        check(str(r["segments"]), "Timeline required for sheets")
        a, b, z = (seconds(r[k]) for k in ("start", "last_start", "end"))
        check(z * fps < v.get(cv.CAP_PROP_FRAME_COUNT) + 2, "Timeline exceeds video")
        groups = []
        for t, offsets in ((a, [0.3,1,1.6,2.2]), (b,[1.5,2.3,2.7,3.6]),
                           (z,[-2.2,-1.7,-1.2,-.9]),(z,[-.65,-.45,-.25,-.08])):
            tiles = []
            for dt in offsets:
                t1 = min(z-1/fps, max(a,t+dt))
                v.set(cv.CAP_PROP_POS_FRAMES, max(0,round(t1*fps)))
                ok, im = v.read()
                check(ok, "Frame missing at " + str(t1))
                h,w = im.shape[:2]
                im = cv.resize(im, (384, round(384*h/w)))
                cv.putText(im, f"#{r['point']} {t1:.2f}s", (6,19),0,.52,(0,245,255),1,cv.LINE_AA)
                tiles.append(im)
            groups.append(np.hstack(tiles))
        check(cv.imwrite(str(out / f"{i:05d}.jpg"), np.vstack(groups)), "Cannot save sheet")
        found += 1
    v.release()
    check(found, "No matching points")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="task", required=True)
    for name in ("init", "stats", "sheets"):
        s = subs.add_parser(name)
        s.add_argument("csv")
        if name == "stats":
            s.add_argument("--check-winners", action="store_true",
                           help="Require final contact and landing for unreviewed winners and aces")
        if name == "sheets":
            s.add_argument("video")
            s.add_argument("--points", nargs="+")
        s.add_argument("output")
    args = p.parse_args()
    rows = read(args.csv)
    if args.task == "init":
        if all(not r.get("start") and not r.get("end") and not r.get("成片开始") and not r.get("成片结束") for r in rows):
            generated = validate([{k: r.get(k, "") for k in FIELDS} for r in rows])
        else:
            generated = validate(list(seed(rows)))
        with open(args.output, "x", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(generated)
    elif args.task == "stats":
        result = stats(rows, check_winners=args.check_winners)
        with open(args.output, "x", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
    else:
        sheets(validate(rows), args.video, args.output, args.points)


if __name__ == "__main__":
    main()
