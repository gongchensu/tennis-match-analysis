import unittest
from match import seed, stats, validate


class ChartTests(unittest.TestCase):
    def setUp(self):
        self.rows = list(seed([dict(point=p, start=a, end=b)
                               for p,a,b in [(1,0,3),(1,3,8),(2,8,14),(3,14,18)]]))
        self.rows[0].update(serve='DF', server='A', winner='B', finish='df', evidence='two net faults')
        self.rows[1].update(serve='1', server='B', winner='A', shots='2', returned='in',
                            net='both', phase='TB', return_side='FH', evidence='return winner')
        self.rows[2].update(server='A')

    def test_stats(self):
        s = stats(self.rows)
        self.assertEqual(s['all']['A']['second_won']['pct'],0)
        self.assertIsNone(s['all']['B']['returned']['pct'])
        self.assertEqual(s['all']['A']['serve_won']['total'],1)
        self.assertEqual(s['all']['A']['FH_return']['pct'],100)
        self.assertEqual(s['phases']['TB']['B']['net_won']['pct'],0)
        self.assertEqual(s['all']['A']['single_clip']['n'],1)
        self.assertEqual(s['all']['unknown_winner'],1)
        self.assertEqual(s['all']['unknown_serve'],1)

    def test_partial(self):
        row = self.rows[2]
        row.update(start='',end='',last_start='',segments='',server='',winner='A',evidence='scorecard')
        s = stats(self.rows)['all']
        self.assertEqual(s['unknown_shots'],1)
        self.assertEqual(s['A']['points']['n'],2)
        self.assertEqual(s['A']['service_points'],1)
        self.assertEqual(s['unknown_server'],1)
        row.update(server='A')
        self.assertEqual(stats([row])['all']['A']['single_clip']['total'],0)

    def test_prohibited(self):
        for patch in [dict(net='B'),dict(stroke='volley'),dict(third='yes')]:
            with self.assertRaises(ValueError):
                stats([dict(self.rows[0], **patch)])
        with self.assertRaises(ValueError):
            stats([dict(self.rows[1],third='no',shots='4')])

    def test_report(self):
        from report import build
        self.rows[1].update(near='A',front='yes',third='no')
        self.assertEqual(stats(self.rows)['all']['A']['front_seen']['pct'],100)
        html = build(self.rows,['<a>', 'B'],notes='<script>alert(1)</script>')
        self.assertIn('&lt;a&gt;',html)
        self.assertNotIn('<script>alert(1)',html)
        self.assertEqual(html.count('data-p='),3)
        self.assertIn("m.split(' ').includes", html)
        self.assertIn('data-t="0.0"',html)

    def test_bad(self):
        for values in (dict(winner='B'),dict(shots='1'),dict(evidence=''),dict(point='1'),dict(start='NaN')):
            with self.assertRaises(ValueError):
                validate([self.rows[0],dict(self.rows[1],**values)])

    def test_cut(self):
        rows = [{'回合编号':'x','成片开始':'00:00:01','成片结束':'00:00:02','start':'20','end':'40'}]
        self.assertEqual(list(seed(rows))[0]['start'],1)
        with self.assertRaises(ValueError):
            list(seed([dict(point=k,start=i,end=i+1) for i,k in enumerate('xyx')]))


if __name__ == '__main__':
    unittest.main()
