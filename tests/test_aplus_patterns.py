import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'plugins/chenyu-yunying/skills/chenyu-aplus-fengge/scripts/patterns.py'
spec = importlib.util.spec_from_file_location('patterns', SCRIPT)
patterns = importlib.util.module_from_spec(spec)
spec.loader.exec_module(patterns)


def row(i, brand, yes=True, **kw):
    asin = f'B{i:09}'
    result = dict(asin=asin, brand=brand, site='FR', category='cloth', date='2026-01-01',
                  url='https://www.amazon.fr/dp/' + asin, family=asin, template=asin,
                  signal=dict(kind='rank', scope='tablecloths', value=10),
                  observations={'image.scene': dict(seen=yes, note='frame 1')})
    return {**result, **kw}


def run(rows, **kwargs):
    data = dict(features={'image.scene': 'scene', 'copy.short': 'short text'}, samples=rows)
    return {r['feature']: r for r in patterns.aggregate(data, **kwargs)['results']}


class PatternTests(unittest.TestCase):
    def test_chain_and_conflict(self):
        rows = [row(1, 'A', family='set'), row(2, 'A', family='set', template='common'),
                row(3, 'A', False, template='common'), row(4, 'B')]
        r = run(rows)['image.scene']
        self.assertEqual((r['groups'], r['known'], r['hits']), (2, 1, 1))
        self.assertEqual(len(r['evidence']['conflict'][0]), 3)

    def test_bulk_brand_cannot_outvote_multiple_brands(self):
        rows = [row(i, 'One') for i in range(10)] + [row(20, 'Two', False), row(21, 'Three', False)]
        r = run(rows)['image.scene']
        self.assertAlmostEqual(r['brand_mean'], 1/3)
        self.assertEqual(r['known'], 12)
        self.assertEqual(r['supporting_brands'], ['one'])
        self.assertNotEqual(r['tier'], '优先验证')

    def test_unknown_text_and_separate_pools(self):
        rows = [row(1, 'A'), row(2, 'B', site='US'), row(3, 'C', signal=None),
                row(4, 'D', category='bag'), row(5, 'E', observations={})]
        r = run(rows, site='FR', category='cloth')
        self.assertEqual(r['image.scene']['known'], 1)
        self.assertEqual(r['copy.short']['known'], 0)
        self.assertIsNone(r['copy.short']['brand_mean'])
        self.assertEqual(run(rows, reference=True)['image.scene']['supporting_brands'], ['c'])

    def test_brand_and_design_dedup(self):
        rows = [row(1, 'A', template='x'), row(2, 'B', template='x'), row(3, 'Generic'),
                row(4, 'C'), row(5, 'c '), row(6, 'D'), row(7, 'E')]
        r = run(rows)['image.scene']
        self.assertEqual((r['hits'],r['known_brands'],r['tier']), (6,3,'优先验证'))
        self.assertEqual(r['supporting_brands'], ['c','d','e'])

    def test_invalid_evidence(self):
        for rows in ([row(1,'A'),row(1,'A')],[row(1,'A',signal=dict(kind='stars',scope='rating',value=5))],
                     [row(1,'A',yes='false')], [row(1,'A',template='')]):
            with self.assertRaises(ValueError):
                run(rows)
