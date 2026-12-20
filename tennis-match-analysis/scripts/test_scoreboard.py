import unittest
from match import FIELDS, seed, stats
from scoreboard import apply_changes, replay


def chart(winners):
    result = []
    for i, w in enumerate(winners, 1):
        row = dict.fromkeys(FIELDS, "")
        row.update(point=str(i), winner=w, evidence="reviewed")
        result.append(row)
    return result


class ScoringTests(unittest.TestCase):
    def test_advantage_and_no_ad(self):
        points = replay(chart("ABABABABBB"))["points"]
        self.assertEqual(points[7]["score"], ["AD", "40"])
        self.assertEqual(points[8]["score"], ["40", "40"])
        self.assertEqual(points[9]["score"], ["40", "AD"])
        self.assertEqual(points[-1]["games_after"], [0, 1])
        self.assertTrue(replay(chart("ABABABA"), no_ad=True)["points"][-1]["game_end"])

    def test_tiebreak_and_sets(self):
        rows = chart("AAAABBBB"*6+"AB"*6+"AA"+"BBBB"*6)
        for r, s in zip(rows[48:], "ABBAABBAABBAAB"):
            r["server"] = s
        for i,r in enumerate(rows):
            r["set"] = "1" if i < 62 else "3"
        d = replay(rows)
        self.assertEqual(d["points"][61]["score"], ["7","6"])
        self.assertEqual([s["games"] for s in d["sets"]], [[7,6],[0,6]])
        self.assertEqual(d["points"][62]["games"], [0,0])
        self.assertFalse(replay(rows[:62], tb=10)["sets"])

    def test_unresolved_and_guesses(self):
        rows = chart("A")
        rows[0].update(winner="", provisional="B")
        with self.assertRaises(ValueError):
            replay(rows)
        self.assertTrue(replay(rows, preview=True)["preview"])
        self.assertEqual(stats(rows)["all"]["unknown_winner"], 1)
        rows[0]["provisional"] = ""
        with self.assertRaises(ValueError):
            replay(rows, preview=True)

    def test_paired_changes(self):
        old = chart("BBABB"+"BABBAAA"+"ABAAA")
        fixes = [(1,"A","return"),(3,"B","winner"),(7,"B","net"),
                 (8,"A","winner"),(14,"A","out"),(16,"B","out")]
        for i,r in enumerate(old):
            r.update(game=str(1 if i<5 else 2 if i<12 else 3),
                     server="B" if 5<=i<12 else "A")
        old[6].update(finish="winner", shots="2", returned="in")
        changes = [dict(point=str(i), winner=w, finish=f, evidence="confirmed",
                        returned="miss" if f=="return" else "") for i,w,f in fixes]
        rows, log = apply_changes(old, changes)
        self.assertEqual(len(log), 6)
        self.assertEqual(rows[6]["shots"], "")
        a,b = (replay(rs, no_ad=True)["points"] for rs in (old,rows))
        self.assertEqual([r["point"] for r,s in zip(a,b) if r["score"] != s["score"]],
                         ["2","3","8","15","16"])
        self.assertEqual(a[-1]["games_after"], b[-1]["games_after"])
        self.assertEqual(b[7]["score"], ["0","30"])
        self.assertEqual(b[15]["score"], ["40","0"])
        with self.assertRaises(ValueError):
            apply_changes(old, changes*2)
        with self.assertRaises(ValueError):
            apply_changes(old, [dict(point="99",winner="A",evidence="bad")])

    def test_retry_and_warmup(self):
        rows = list(seed([dict(point=p,start=i,end=i+1,类型=t)
                          for i,(p,t) in enumerate([("0","热身"),("1",""),("1",""),("2","")])]))
        for r in rows:
            r.update(winner="B", evidence="net", server="A")
        self.assertEqual(replay(rows)["points"][1]["score"], ["0","15"])
        rows[1]["server"] = "B"
        with self.assertRaises(ValueError):
            replay(rows)
        rows[1].update(server="A", game="2")
        with self.assertRaises(ValueError):
            replay(rows)


if __name__ == "__main__":
    unittest.main()
