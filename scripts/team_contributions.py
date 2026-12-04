"""Build role-specific team contribution profiles from reviewed annotations."""
import collections
import csv
import json
import pathlib
import re

from combat_patterns import ROLES, read_json, write_json

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
CSV_FIELDS = ['champion_id', 'role', 'tag', 'prominence', 'confidence', 'condition',
              'mechanism', 'evidence', 'source_url', 'source_locator',
              'source_evidence_sha256', 'source_reviewed_at', 'evidence_origin', 'reviewed_at']


def load_profiles():
    path = DATA / 'champion_team_contributions.json'
    return read_json(path)['champions'] if path.exists() else {}


def attach_profile(champion, profiles):
    profile = profiles.get(champion['id'])
    if profile:
        champion['gameplay']['team_contributions'] = profile


def flat_features(profile):
    return {'team_primary': profile['primary'] if profile else '',
            'team_tags': '|'.join(profile['tags']) if profile else ''}


def build_profiles():
    taxonomy = read_json(DATA / 'team_contribution_taxonomy.json')['tags']
    metadata = read_json(DATA / 'team_source_metadata.json')
    grouped = collections.defaultdict(list)
    with (DATA / 'team_contribution_annotations.tsv').open(encoding='utf-8') as stream:
        for row in csv.DictReader(stream, delimiter='\t'):
            grouped[row['champion_id']].append(row)
    if set(grouped) != set(metadata['champions']):
        raise ValueError('Team annotations must match reviewed champion IDs')
    profiles = {}
    for champion_id, source_info in metadata['champions'].items():
        role = source_info['role']
        if role not in ROLES:
            raise ValueError(f'{champion_id}: invalid guide role')
        rows = sorted(grouped[champion_id], key=lambda r: int(r['position']))
        if not 1 <= len(rows) <= 4 or [int(r['position']) for r in rows] != list(range(1, len(rows) + 1)):
            raise ValueError(f'{champion_id}: require 1–4 consecutive contribution positions')
        tags = [r['tag'] for r in rows]
        if len(set(tags)) != len(tags) or not set(tags) <= set(taxonomy):
            raise ValueError(f'{champion_id}: duplicate or unknown team contribution')
        contributions = []
        for index, row in enumerate(rows):
            if row['confidence'] not in {'high', 'medium'}:
                raise ValueError(f'{champion_id}: invalid confidence')
            if not 5 <= len(row['evidence'].split()) <= 45:
                raise ValueError(f'{champion_id}: require a brief evidence paraphrase')
            source = metadata['sources'][row['source_id']]
            if source['role'] is not None and source['role'] != role:
                raise ValueError(f'{champion_id}: evidence role mismatch')
            span = {'locator': row['source_locator'], 'sha256': row['source_evidence_sha256']}
            if span not in source['evidence_spans'] or not re.fullmatch(r'[0-9a-f]{64}', span['sha256']):
                raise ValueError(f'{champion_id}: unresolved evidence fingerprint')
            mechanism = row['mechanism'] or None
            if (row['tag'] == 'objective_taking' and mechanism not in {'finishing_tool', 'damage_speed'}) or (row['tag'] != 'objective_taking' and mechanism is not None):
                raise ValueError(f'{champion_id}: objective taking requires a specific mechanism')
            if row['evidence_origin'] not in {'team_contribution_review', 'shared_combat_evidence_reviewed_for_team_use'}:
                raise ValueError(f'{champion_id}: unknown evidence origin')
            contributions.append({
                'tag': row['tag'], 'prominence': 'primary' if index == 0 else 'secondary',
                'confidence': row['confidence'], 'condition': row['condition'] or None,
                'mechanism': mechanism, 'evidence': row['evidence'],
                'source_id': row['source_id'], 'source_name': source['name'], 'source_url': source['url'],
                'source_locator': row['source_locator'], 'source_evidence_sha256': span['sha256'],
                'source_reviewed_at': source['reviewed_at'], 'evidence_origin': row['evidence_origin'],
            })
        profiles[champion_id] = {
            'role': role, 'primary': tags[0], 'tags': tags, 'contributions': contributions,
            'reviewed_at': metadata['reviewed_at'], 'verified_patch': None,
            'method': 'editorial_interpretation_of_sourced_team_jobs',
            'source_quality_notes': source_info['source_quality_notes'],
            'caveat': 'One guide role; non-exhaustive team jobs. Preserve form/build conditions and objective mechanisms. Primary means editorial emphasis, not measured strength or a validated quiz weight.',
        }
    return {'schema_version': '1.0.0', 'reviewed_at': metadata['reviewed_at'],
            'taxonomy': taxonomy, 'champions': profiles}


def team_markdown(profile):
    if not profile:
        return ''
    labels = read_json(DATA / 'team_contribution_taxonomy.json')['tags']
    text = '\n## Team contributions\n\n'
    text += f"Guide role: {profile['role']}. Primary indicates editorial emphasis, not measured strength.\n\n"
    text += '| Contribution | Emphasis | Team benefit | Condition |\n|---|---|---|---|\n'
    for item in profile['contributions']:
        text += f"| {labels[item['tag']]['label']} | {item['prominence']} | {item['evidence']} | {item['condition'] or '—'} |\n"
    urls = dict.fromkeys((p['source_name'], p['source_url']) for p in profile['contributions'])
    text += '\n' + ' · '.join(f'[{name}]({url})' for name, url in urls)
    text += f" · Annotation review: {profile['reviewed_at']}.\n\n"
    text += '[Definitions, conditions and evidence](../TEAM_CONTRIBUTIONS.md).\n'
    return text


def export_csv(records, profiles):
    with (DATA / 'champion_team_contributions.csv').open('w', newline='', encoding='utf-8') as stream:
        out = csv.DictWriter(stream, fieldnames=CSV_FIELDS, lineterminator='\n')
        out.writeheader()
        for champion in records:
            profile = profiles[champion['id']]
            for item in profile['contributions']:
                row = {key: item.get(key) for key in CSV_FIELDS}
                row.update(champion_id=champion['id'], role=profile['role'], reviewed_at=profile['reviewed_at'])
                out.writerow(row)
    path = DATA / 'champions.csv'
    with path.open(encoding='utf-8') as stream:
        reader = csv.DictReader(stream)
        rows, fields = list(reader), list(reader.fieldnames)
    fields += [field for field in ['team_primary', 'team_tags'] if field not in fields]
    with path.open('w', newline='', encoding='utf-8') as stream:
        out = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow({**row, **flat_features(profiles.get(row['id']))})


def main():
    data = build_profiles()
    profiles, labels = data['champions'], data['taxonomy']
    records = read_json(DATA / 'champions.json')
    expected = {c['id'] for c in records}
    if set(profiles) != expected:
        raise ValueError('Team profile coverage must exactly match the champion roster')
    write_json(DATA / 'champion_team_contributions.json', data)
    for champion in records:
        attach_profile(champion, profiles)
        write_json(DATA / 'champions' / (champion['id'] + '.json'), champion)
        dossier = ROOT / 'docs/champions' / (champion['id'] + '.md')
        text = dossier.read_text(encoding='utf-8')
        if '\n## Team contributions\n' in text:
            start = text.index('\n## Team contributions\n')
            end = text.find('\n## ', start + 5)
            text = text[:start] + (text[end:] if end >= 0 else '')
        anchor = '\n## Combat patterns\n' if '\n## Combat patterns\n' in text else '\n## Game phases\n'
        if anchor not in text:
            raise ValueError(f"{champion['id']}: missing dossier insertion point")
        text = text.replace(anchor, team_markdown(profiles[champion['id']]) + anchor, 1)
        dossier.write_text(text, encoding='utf-8')
    write_json(DATA / 'champions.json', records)
    export_csv(records, profiles)
    index = '# Champion team contribution index\n\n'
    index += 'One reviewed guide role per champion. Read [definitions and matching limits](TEAM_CONTRIBUTIONS.md). '
    index += 'Primary means editorial emphasis. Conditions are part of the match; unlisted jobs are unknown, not impossible.\n\n'
    index += '| Champion | Guide role | Primary | Secondary | Conditions |\n|---|---|---|---|---|\n'
    for champion in records:
        profile = profiles[champion['id']]
        secondary = ', '.join(labels[t]['label'] for t in profile['tags'][1:]) or '—'
        conditions = '; '.join(f"{labels[p['tag']]['label']}: {p['condition']}" for p in profile['contributions'] if p['condition']) or '—'
        index += f"| [{champion['name']}](champions/{champion['id']}.md) | {profile['role']} | {labels[profile['primary']]['label']} | {secondary} | {conditions} |\n"
    (ROOT / 'docs/TEAM_INDEX.md').write_text(index, encoding='utf-8')
    items = [p for c in profiles.values() for p in c['contributions']]
    counts = collections.Counter(p['tag'] for p in items)
    write_json(DATA / 'team_coverage.json', {
        'reviewed_at': data['reviewed_at'], 'champion_count': len(records), 'profile_count': len(profiles),
        'tag_assignments': len(items), 'tag_counts': dict(sorted(counts.items())),
        'conditional_assignments': sum(p['condition'] is not None for p in items),
        'objective_mechanisms': dict(collections.Counter(p['mechanism'] for p in items if p['tag'] == 'objective_taking')),
        'profiles_with_source_quality_notes': sum(bool(c['source_quality_notes']) for c in profiles.values()),
        'missing_champion_ids': sorted(expected - set(profiles)),
        'scope': 'One reviewed guide role per champion; roster unchanged; quiz scoring not implemented.',
    })
    print(f'Built {len(profiles)} team profiles and {len(items)} contribution assignments')


if __name__ == '__main__':
    main()
