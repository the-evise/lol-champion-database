import csv
import json
import pathlib
import sqlite3
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from game_phases import build_profiles, POTENTIAL, attach_profile
from build import build_sqlite


class GamePhaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / 'data/champion_phases.json').read_text())
        cls.records = json.loads((ROOT / 'data/champions.json').read_text())
        cls.metadata = json.loads((ROOT / 'data/phase_guide_metadata.json').read_text())

    def test_complete_and_reproducible_profiles(self):
        self.assertEqual(build_profiles(), self.data)
        self.assertEqual(set(self.data['champions']), {c['id'] for c in self.records})
        for champion in self.records:
            profile = self.data['champions'][champion['id']]
            self.assertEqual(profile, champion['gameplay']['game_phases'])
            self.assertEqual(set(profile['phases']), {'early', 'mid', 'late'})
            for phase, value in profile['phases'].items():
                label = self.metadata['champions'][champion['id']]['ratings'][phase]
                self.assertEqual(value['source_rating'], label)
                self.assertEqual(value['potential'], POTENTIAL[label])
                self.assertTrue(5 <= len(value['summary'].split()) <= 40)
            self.assertIsNone(profile['verified_patch'])

    def test_contrasting_examples_and_role_scope(self):
        profiles = self.data['champions']
        self.assertEqual([profiles['Kayle']['phases'][p]['potential'] for p in ['early','mid','late']], ['low','medium','high'])
        self.assertEqual([profiles['Elise']['phases'][p]['potential'] for p in ['early','mid','late']], ['high','high','low'])
        self.assertEqual(profiles['Pantheon']['role'], 'support')
        self.assertTrue(profiles['AurelionSol']['source_quality_notes'])
        self.assertTrue(profiles['Taliyah']['source_quality_notes'])
        dummy = {'id': 'Unknown', 'gameplay': {}}
        attach_profile(dummy, profiles)
        self.assertNotIn('game_phases', dummy['gameplay'])

    def test_csv_and_sqlite_exports(self):
        with (ROOT / 'data/champion_phases.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 3 * len(self.records))
        sources = json.loads((ROOT / 'data/sources.json').read_text())['sources']
        with tempfile.TemporaryDirectory() as temp:
            path = pathlib.Path(temp) / 'phases.sqlite'
            build_sqlite(path, self.records, sources)
            build_sqlite(path, self.records, sources)
            with sqlite3.connect(path) as con:
                self.assertEqual(con.execute('SELECT COUNT(*) FROM champion_phases').fetchone()[0], len(rows))
                self.assertEqual(con.execute("SELECT potential FROM champion_phases WHERE champion_id='Kayle' AND phase='late'").fetchone()[0], 'high')
                self.assertEqual(con.execute('PRAGMA foreign_key_check').fetchall(), [])


if __name__ == '__main__':
    unittest.main()
