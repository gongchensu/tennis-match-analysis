import unittest
from match import FIELDS, stats
from scoreboard import apply_changes
from report import build

def point(**kw):
    base = dict.fromkeys(FIELDS, "")
    base.update(point="1", server="B", near="B", winner="A", evidence="verified by player")
    base.update(kw)
    return base

class FinishTests(unittest.TestCase):
    def test_wrong_side_and_long_ball(self):
        for last, result in [("B","in"), ("B","out"), ("A","out"), ("","net")]:
            with self.assertRaises(ValueError):
                stats([point(finish="winner", last_hitter=last, last_result=result)])
        r = point(finish="unforced",last_hitter="B",last_result="out")
        a = stats([r])["all"]
        self.assertEqual((a["A"]["winners_including_aces"], a["B"]["unforced"]), (0,1))
        self.assertEqual(a["A"]["points"]["n"], 1)
        self.assertEqual(stats([point(finish="out",last_hitter="B",last_result="out")])["all"]["classified"],0)

    def test_reclassify_without_changing_score(self):
        r = point(finish="winner",last_hitter="A",last_result="in",stroke="FH")
        new, log = apply_changes([r],[dict(point="1",winner="A",finish="unforced",
                                    last_hitter="B",last_result="out",evidence="B hit long")])
        self.assertEqual((log[0]["previous_finish"],log[0]["finish"]),("winner","unforced"))
        self.assertEqual((new[0]["stroke"],new[0]["last_hitter"],new[0]["last_result"]),("","B","out"))
        self.assertEqual(r["finish"],"winner")

    def test_second_serve_ace_is_one_point(self):
        r=point(point="2",server="A",serve="2",returned="miss",finish="ace",
                last_hitter="A",last_result="in")
        a=stats([r])["all"]["A"]
        self.assertEqual((a["winner"],a["ace"],a["winners_including_aces"]),(0,1,1))
        self.assertEqual((a["points"]["n"],a["second_won"]["n"]), (1,1))
        self.assertIn("二发ACE（计入制胜分）", build([r],["甲","乙"]))

    def test_missed_return_and_double_fault(self):
        r=point(winner="B",finish="forced",returned="miss",last_hitter="A",last_result="net")
        df=point(point="3",serve="DF",finish="df",last_hitter="B",last_result="fault")
        s=stats([r,df])["all"]
        self.assertEqual(s["A"]["forced"],1)
        self.assertEqual(s["B"]["winners_including_aces"],0)
        self.assertEqual(s["B"]["unforced_including_df"],1)
        self.assertEqual(s["classified"],2)

    def test_check_unreviewed_winner(self):
        r = point(finish="winner")
        with self.assertRaises(ValueError):
            stats([r], check_winners=True)
        stats([dict(r, finish_checked="yes")], check_winners=True)
        stats([dict(r, last_hitter="A", last_result="in")], check_winners=True)
        with self.assertRaises(ValueError):
            stats([dict(r, finish_checked="yes", last_result="out")], check_winners=True)

    def test_no_inherited_review_after_new_classification(self):
        r = point(finish="unforced", finish_checked="yes")
        new, _ = apply_changes([r], [dict(point="1", winner="A", finish="winner",
                                          evidence="Recheck the landing")])
        self.assertEqual(new[0]["finish_checked"], "")
        with self.assertRaises(ValueError):
            stats(new, check_winners=True)
