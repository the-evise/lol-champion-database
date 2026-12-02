import csv
import json
import pathlib
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from combat_patterns import attach_profile, build_profiles
from build import build_sqlite


class CombatPatternTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / 'data/champion_combat_patterns.json').read_text())
        cls.records = json.loads((ROOT / 'data/champions.json').read_text())
        cls.profiles = cls.data['champions']

    def test_complete_reproducible_evidence_and_embedded_records(self):
        self.assertEqual(build_profiles(), self.data)
        self.assertEqual(set(self.profiles), {c['id'] for c in self.records})
        for champion in self.records:
            profile = self.profiles[champion['id']]
            self.assertEqual(champion['gameplay']['combat_patterns'], profile)
            self.assertEqual(profile['tags'], [p['tag'] for p in profile['patterns']])
            self.assertEqual(profile['primary'], profile['tags'][0])
            self.assertEqual(sum(p['prominence'] == 'primary' for p in profile['patterns']), 1)
            self.assertEqual(len(profile['tags']), len(set(profile['tags'])))
            self.assertIsNone(profile['verified_patch'])
            for pattern in profile['patterns']:
                self.assertIn(pattern['tag'], self.data['taxonomy'])
                self.assertTrue(pattern['source_url'].startswith('https://'))
                self.assertRegex(pattern['source_evidence_sha256'], r'^[0-9a-f]{64}$')
            dossier = (ROOT / 'docs/champions' / (champion['id'] + '.md')).read_text()
            self.assertEqual(dossier.count('\n## Combat patterns\n'), 1)
            self.assertEqual(dossier.count('\n## Game phases\n'), 1)
        unknown = {'id': 'UnreviewedChampion', 'gameplay': {}}
        attach_profile(unknown, self.profiles)
        self.assertNotIn('combat_patterns', unknown['gameplay'])

    def test_forms_supports_and_role_scope(self):
        # Form-specific behaviours must not become unconditional matching inputs.
        kayn = {p['tag']: p for p in self.profiles['Kayn']['patterns']}
        self.assertIn('Shadow Assassin', kayn['burst']['condition'])
        self.assertIn('Rhaast', kayn['extended_fights']['condition'])
        gnar = {p['tag']: p for p in self.profiles['Gnar']['patterns']}
        self.assertIn('Mini', gnar['poke']['condition'])
        self.assertIn('Mega', gnar['engage']['condition'])
        self.assertEqual(self.profiles['Soraka']['primary'], 'ally_enabling')
        self.assertEqual(self.profiles['Braum']['primary'], 'peel')
        self.assertEqual(self.profiles['Pantheon']['role'], 'support')
        self.assertEqual(self.profiles['Diana']['role'], 'mid')

    def test_portable_and_sqlite_exports_preserve_conditions(self):
        with (ROOT / 'data/champion_combat_patterns.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        expected = sum(len(p['patterns']) for p in self.profiles.values())
        self.assertEqual(len(rows), expected)
        with (ROOT / 'data/champions.csv').open() as stream:
            for row in csv.DictReader(stream):
                self.assertEqual(row['combat_tags'].split('|'), self.profiles[row['id']]['tags'])
        sources = json.loads((ROOT / 'data/sources.json').read_text())['sources']
        with tempfile.TemporaryDirectory() as temp:
            path = pathlib.Path(temp) / 'combat.sqlite'
            build_sqlite(path, self.records, sources)
            build_sqlite(path, self.records, sources)
            with sqlite3.connect(path) as con:
                self.assertEqual(con.execute('SELECT COUNT(*) FROM champion_combat_patterns').fetchone()[0], expected)
                self.assertEqual(con.execute('SELECT COUNT(*) FROM champion_phases').fetchone()[0], len(self.records) * 3)
                condition = con.execute("SELECT condition FROM champion_combat_patterns WHERE champion_id='Kayn' AND tag='burst'").fetchone()[0]
                self.assertIn('Shadow Assassin', condition)
                self.assertEqual(con.execute('PRAGMA foreign_key_check').fetchall(), [])

    def test_cli_combines_pattern_with_reviewed_role(self):
        result = subprocess.run([sys.executable, str(ROOT / 'scripts/explore.py'),
                                 '--combat-pattern', 'pick', '--role', 'top', '--json'],
                                check=True, capture_output=True, text=True)
        rows = json.loads(result.stdout)
        self.assertTrue(rows)
        self.assertNotIn('Pantheon', {c['id'] for c in rows})
        self.assertTrue(all(c['gameplay']['combat_patterns']['role'] == 'top' for c in rows))


if __name__ == '__main__':
    unittest.main()
