"""Attach the independently maintained, source-attributed game-phase profiles."""
import csv
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
PHASES = ('early', 'mid', 'late')
POTENTIAL = {'Weak': 'low', 'Average': 'medium', 'Strong': 'high'}


def load_profiles():
    path = ROOT / 'data/champion_phases.json'
    return json.loads(path.read_text())['champions'] if path.exists() else {}


def attach_profile(champion, profiles):
    profile = profiles.get(champion['id'])
    if profile:
        champion['gameplay']['game_phases'] = profile


def phase_markdown(profile):
    if not profile:
        return ''
    text = '\n## Game phases\n\n'
    text += f"Guide role: {profile['role']}. Potential is a guide assessment, not a measured win rate.\n\n"
    text += '| Phase | Potential | Brief plan |\n|---|---|---|\n'
    for phase in PHASES:
        value = profile['phases'][phase]
        text += f"| {phase.title()} | {value['potential'].title()} | {value['summary']} |\n"
    text += f"\n[Source: Mobalytics]({profile['source_url']}) · Reviewed {profile['reviewed_at']}.\n"
    return text


def build_profiles():
    metadata = json.loads((ROOT / 'data/phase_guide_metadata.json').read_text())
    with (ROOT / 'data/phase_summaries.tsv').open() as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    profiles = {}
    if len({row['id'] for row in rows}) != len(rows):
        raise ValueError('Duplicate editorial champion IDs')
    for row in rows:
        source = metadata['champions'][row['id']]
        phases = {}
        for phase in PHASES:
            label = source['ratings'][phase]
            summary = row[phase].strip()
            if not 5 <= len(summary.split()) <= 40:
                raise ValueError(f"{row['id']}: summary length outside 5–40 words")
            phases[phase] = {'potential': POTENTIAL[label], 'source_rating': label, 'summary': summary}
        profiles[row['id']] = {
            'role': source['role'], 'phases': phases,
            'source_name': 'Mobalytics', 'source_url': source['url'],
            'source_id': 'mobalytics:phases:' + row['id'],
            'reviewed_at': metadata['reviewed_at'],
            'summary_kind': 'original_brief_paraphrase',
            'rating_method': 'guide_label_mapping',
            'verified_patch': None,
            'source_quality_notes': source['quality_notes'],
            'caveat': 'Guide-based, role-specific snapshot; matchup, build and game state can change the plan. Guide freshness is not independently verified.'
        }
    return {
        'schema_version': '1.0.0', 'reviewed_at': metadata['reviewed_at'],
        'potential_mapping': POTENTIAL,
        'phase_windows_minutes': {'early': [0, 15], 'mid': [15, 25], 'late': [25, None]},
        'phase_window_note': 'Approximate guide display windows, not fixed gameplay boundaries.',
        'champions': profiles
    }


def main():
    data = build_profiles()
    profiles = data['champions']
    records = json.loads((ROOT / 'data/champions.json').read_text())
    if set(profiles) != {c['id'] for c in records}:
        raise ValueError('Phase profile coverage must exactly match the champion roster')
    def write(path, value):
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    write(ROOT / 'data/champion_phases.json', data)
    for champion in records:
        attach_profile(champion, profiles)
        write(ROOT / 'data/champions' / (champion['id'] + '.json'), champion)
        dossier = ROOT / 'docs/champions' / (champion['id'] + '.md')
        text = dossier.read_text()
        if '\n## Game phases\n' in text:
            start = text.index('\n## Game phases\n')
            end = text.find('\n## ', start + 5)
            text = text[:start] + (text[end:] if end >= 0 else '')
        text = text.replace('\n## Linked stories and media', phase_markdown(profiles[champion['id']]) + '\n## Linked stories and media')
        dossier.write_text(text)
    write(ROOT / 'data/champions.json', records)
    fields = ['champion_id', 'role', 'phase', 'potential', 'source_rating', 'summary', 'source_url', 'reviewed_at']
    with (ROOT / 'data/champion_phases.csv').open('w', newline='') as stream:
        out = csv.DictWriter(stream, fieldnames=fields)
        out.writeheader()
        for champion_id, profile in profiles.items():
            for phase, value in profile['phases'].items():
                out.writerow({'champion_id': champion_id, 'phase': phase, **value,
                              **{key: profile[key] for key in ['role', 'source_url', 'reviewed_at']}})
    print(f'Built {len(profiles)} profiles and {len(profiles) * 3} phase summaries')


if __name__ == '__main__':
    main()
