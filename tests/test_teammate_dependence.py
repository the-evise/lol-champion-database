import copy
import csv
import json
import pathlib
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import teammate_dependence as dep
from build import build_sqlite


class DependenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = dep.build_profiles()
        cls.records = dep.read_json(ROOT / 'data/champions.json')

    def test_exact_coverage_and_export_consistency(self):
        self.assertEqual(len(self.data['champions']), 173)
        self.assertEqual(set(self.data['champions']), {c['id'] for c in self.records})
        self.assertEqual(self.data, dep.read_json(ROOT / 'data/champion_teammate_dependence.json'))
        for c in self.records:
            self.assertEqual(c['gameplay']['teammate_dependence'], self.data['champions'][c['id']])
            self.assertEqual(c, dep.read_json(ROOT / f"data/champions/{c['id']}.json"))
            self.assertEqual((ROOT / f"docs/champions/{c['id']}.md").read_text().count('## Teammate dependence\n'), 1)

    def test_role_scope_confidence_and_conditions(self):
        p = self.data['champions']
        self.assertEqual(p['Nidalee']['rating'], 'low')
        self.assertEqual(p['Yuumi']['rating'], 'high')
        self.assertEqual(p['Pantheon']['role'], 'support')
        self.assertIsNotNone(p['Malphite']['condition'])
        self.assertTrue(p['Kayn']['context_notes'])
        self.assertEqual({cid for cid, v in p.items() if v['confidence'] == 'low'}, {'Locke', 'AurelionSol'})
        for c in self.records:
            v = p[c['id']]
            self.assertEqual(v['role'], c['gameplay']['team_contributions']['role'])
            self.assertIsNone(v['verified_patch'])
            self.assertEqual(v['reviewed_at'], '2026-12-04')
            self.assertTrue(all(e['source_reviewed_at'] == '2026-12-04' for e in v['evidence']))

    def test_reject_invalid_ratings_evidence_and_roles(self):
        original = dep.read_json
        for mutation, error in [
            (lambda r: r.update(rating='mid'), 'invalid dependence'),
            (lambda r: r.update(role='top'), 'role mismatch'),
            (lambda r: r['evidence'][0].update(source_evidence_sha256='0'*64), 'fingerprint'),
            (lambda r: r['evidence'][0].update(source_id='mobalytics:combat:Lux'), 'another champion'),
            (lambda r: r.update(evidence=[]), 'missing evidence'),
            (lambda r: r.update(needs=['win_rate']), 'cooperation needs'),
        ]:
            editorial = copy.deepcopy(original(dep.DATA / 'teammate_dependence_editorial.json'))
            mutation(editorial['champions']['Ahri'])
            with self.subTest(error=error), patch.object(dep, 'read_json', side_effect=lambda path: editorial if path.name == 'teammate_dependence_editorial.json' else original(path)):
                with self.assertRaisesRegex(ValueError, error):
                    dep.build_profiles()

    def test_csv_and_coverage(self):
        with (ROOT / 'data/champion_teammate_dependence.csv').open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), len(self.records))
        for row in rows:
            p = self.data['champions'][row['champion_id']]
            self.assertEqual((row['rating'], row['role'], row['condition']), (p['rating'], p['role'], p['condition'] or ''))
        coverage = dep.read_json(ROOT / 'data/dependence_coverage.json')
        self.assertEqual(coverage['rating_counts'], {'low': 52, 'medium': 71, 'high': 50})
        self.assertEqual(coverage['missing_champion_ids'], [])

    def test_sql_rebuild_and_constraints(self):
        sources = dep.read_json(ROOT / 'data/sources.json')['sources']
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / 'champions.sqlite'
            build_sqlite(path, self.records, sources)
            build_sqlite(path, self.records, sources)
            con = sqlite3.connect(pathlib.Path(folder) / 'champions.sqlite')
            self.assertEqual(con.execute('SELECT count(*) FROM champion_teammate_dependence').fetchone()[0], 173)
            self.assertEqual(con.execute('SELECT count(*) FROM champion_team_contributions').fetchone()[0], 464)
            self.assertEqual(con.execute('SELECT count(*) FROM champion_combat_patterns').fetchone()[0], 373)
            self.assertEqual(con.execute('SELECT count(*) FROM champion_phases').fetchone()[0], 519)
            evidence = con.execute("SELECT evidence_json FROM champion_teammate_dependence WHERE champion_id='Ahri'").fetchone()[0]
            self.assertEqual(json.loads(evidence), self.data['champions']['Ahri']['evidence'])
            with self.assertRaises(sqlite3.IntegrityError):
                con.execute("UPDATE champion_teammate_dependence SET rating='mid' WHERE champion_id='Ahri'")
            con.close()

    def test_cli_combines_reviewed_role_and_features(self):
        for level in dep.LEVELS:
            result = subprocess.check_output([sys.executable, str(ROOT / 'scripts/explore.py'), '--teammate-dependence', level, '--role', 'support', '--team-contribution', 'peel', '--json'], text=True)
            ids = {c['id'] for c in json.loads(result)}
            expected = {c['id'] for c in self.records if 'support' in c['gameplay']['positions']['client'] and c['gameplay']['teammate_dependence']['role'] == 'support' and c['gameplay']['teammate_dependence']['rating'] == level and 'peel' in c['gameplay']['team_contributions']['tags']}
            self.assertEqual(ids, expected)


if __name__ == '__main__':
    unittest.main()
