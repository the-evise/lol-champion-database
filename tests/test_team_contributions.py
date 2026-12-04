import csv
import json
import pathlib
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import team_contributions as team
from build import build_sqlite


class TeamContributionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / 'data/champion_team_contributions.json').read_text())
        cls.profiles = cls.data['champions']
        cls.records = json.loads((ROOT / 'data/champions.json').read_text())

    def test_coverage_reproducibility_and_exports(self):
        self.assertEqual(team.build_profiles(), self.data)
        self.assertEqual(set(self.profiles), {c['id'] for c in self.records})
        for champion in self.records:
            profile = self.profiles[champion['id']]
            self.assertEqual(champion['gameplay']['team_contributions'], profile)
            self.assertEqual(profile['tags'], [p['tag'] for p in profile['contributions']])
            self.assertEqual(profile['primary'], profile['tags'][0])
            self.assertEqual(sum(p['prominence'] == 'primary' for p in profile['contributions']), 1)
            self.assertIsNone(profile['verified_patch'])
            self.assertTrue(all(p['source_url'].startswith('https://') for p in profile['contributions']))
            dossier = (ROOT / 'docs/champions' / (champion['id'] + '.md')).read_text()
            for heading in ['Team contributions', 'Combat patterns', 'Game phases']:
                self.assertEqual(dossier.count('\n## ' + heading + '\n'), 1)
        with (ROOT / 'data/champions.csv').open() as stream:
            for row in csv.DictReader(stream):
                self.assertEqual(row['team_tags'].split('|'), self.profiles[row['id']]['tags'])
        unknown = {'id': 'UnreviewedChampion', 'gameplay': {}}
        team.attach_profile(unknown, self.profiles)
        self.assertNotIn('team_contributions', unknown['gameplay'])

    def test_conditions_and_objective_mechanisms(self):
        kayn = {p['tag']: p for p in self.profiles['Kayn']['contributions']}
        self.assertIn('Shadow Assassin', kayn['backline_access']['condition'])
        self.assertIn('Rhaast', kayn['frontline']['condition'])
        self.assertTrue(next(p for p in self.profiles['Gnar']['contributions'] if p['tag']=='frontline')['condition'])
        for id in ['Chogath','Kalista','Nunu']:
            item = next(p for p in self.profiles[id]['contributions'] if p['tag']=='objective_taking')
            self.assertEqual(item['mechanism'], 'finishing_tool')
        item = next(p for p in self.profiles['Karthus']['contributions'] if p['tag']=='objective_taking')
        self.assertEqual(item['mechanism'], 'damage_speed')
        self.assertIn('vision_information', self.profiles['Ashe']['tags'])
        self.assertNotIn('vision_information', self.profiles['Janna']['tags'])
        self.assertNotIn('objective_taking', self.profiles['LeeSin']['tags'])

    def test_rejects_duplicate_tags_role_mismatch_and_unspecified_mechanism(self):
        with tempfile.TemporaryDirectory() as temp:
            data = pathlib.Path(temp)
            for name in ['team_contribution_taxonomy.json','team_source_metadata.json']:
                shutil.copyfile(ROOT / 'data' / name, data / name)
            with (ROOT / 'data/team_contribution_annotations.tsv').open() as stream:
                reader = csv.DictReader(stream, delimiter='\t')
                original, fields = list(reader), list(reader.fieldnames)
            for error in ['duplicate','role','mechanism']:
                rows = [dict(row) for row in original]
                metadata = json.loads((ROOT / 'data/team_source_metadata.json').read_text())
                if error == 'duplicate': rows[1]['tag'] = rows[0]['tag']
                if error == 'role': metadata['champions']['Aatrox']['role'] = 'support'
                if error == 'mechanism': next(row for row in rows if row['tag']=='objective_taking')['mechanism'] = ''
                (data / 'team_source_metadata.json').write_text(json.dumps(metadata))
                with (data / 'team_contribution_annotations.tsv').open('w', newline='') as stream:
                    out = csv.DictWriter(stream, fieldnames=fields, delimiter='\t'); out.writeheader(); out.writerows(rows)
                with self.subTest(error=error), patch.object(team, 'DATA', data), self.assertRaises(ValueError):
                    team.build_profiles()

    def test_sqlite_rebuild_preserves_all_gameplay_layers(self):
        sources = json.loads((ROOT / 'data/sources.json').read_text())['sources']
        expected = sum(len(p['contributions']) for p in self.profiles.values())
        with (ROOT / 'data/champion_team_contributions.csv').open() as stream:
            self.assertEqual(len(list(csv.DictReader(stream))), expected)
        with tempfile.TemporaryDirectory() as temp:
            path = pathlib.Path(temp) / 'team.sqlite'
            build_sqlite(path, self.records, sources); build_sqlite(path, self.records, sources)
            with sqlite3.connect(path) as con:
                self.assertEqual(con.execute('SELECT COUNT(*) FROM champion_team_contributions').fetchone()[0], expected)
                self.assertEqual(con.execute('SELECT COUNT(*) FROM champion_phases').fetchone()[0], len(self.records) * 3)
                self.assertEqual(con.execute('SELECT COUNT(*) FROM champion_combat_patterns').fetchone()[0], sum(len(c['gameplay']['combat_patterns']['patterns']) for c in self.records))
                self.assertEqual(con.execute('PRAGMA foreign_key_check').fetchall(), [])
                self.assertEqual(con.execute("SELECT mechanism FROM champion_team_contributions WHERE champion_id='Nunu' AND tag='objective_taking'").fetchone()[0], 'finishing_tool')

    def test_combined_cli_filters_use_the_reviewed_role(self):
        result = subprocess.run([sys.executable, str(ROOT / 'scripts/explore.py'), '--team-contribution', 'pick_setup', '--combat-pattern', 'pick', '--role', 'top', '--json'], check=True, capture_output=True, text=True)
        records = json.loads(result.stdout)
        self.assertTrue(records)
        self.assertNotIn('Pantheon', {c['id'] for c in records})
        self.assertTrue(all(c['gameplay']['team_contributions']['role']=='top' and c['gameplay']['combat_patterns']['role']=='top' for c in records))


if __name__ == '__main__':
    unittest.main()
