import json
import unittest
from pathlib import Path


class VideoBriefTests(unittest.TestCase):
    def test_website_contract_and_references(self):
        plugin = Path(__file__).resolve().parents[1] / 'plugins/chenyu-yunying'
        skill = plugin / 'skills/chenyu-shipinyaoqiu'
        self.assertIn(skill.name, (plugin / 'skills/chenyu-yunying/SKILL.md').read_text())
        rules = json.loads((skill / 'references/standards.json').read_text())
        self.assertEqual(rules['schema'], 1)
        self.assertEqual(set(rules['placements']), {'amazon', 'sb', 'sp', 'social'})
        items = rules['categories']
        self.assertEqual(len({item['id'] for item in items}), len(items))
        self.assertGreaterEqual(len(items), 19)
        self.assertEqual([item['id'] for item in items if not item['keywords']], ['general'])
        for item in items:
            self.assertTrue(all(item[key] for key in ('question', 'shoot', 'demo', 'risk')))
            self.assertEqual(len(set(item['frames'])), 4)
        self.assertEqual(len({item['name'] for item in rules['checks']}), 12)
        self.assertIn('桌布', next(row for row in items if row['id'] == 'table')['keywords'])
