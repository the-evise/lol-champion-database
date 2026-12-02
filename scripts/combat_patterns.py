"""Build source-attributed combat profiles from maintained editorial annotations."""
import collections
import csv
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
ROLES = {'top', 'jungle', 'mid', 'bottom', 'support'}
CSV_FIELDS = ['champion_id', 'role', 'tag', 'prominence', 'confidence', 'condition',
              'evidence', 'source_url', 'source_locator', 'source_evidence_sha256', 'reviewed_at']


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def load_profiles():
    path = DATA / 'champion_combat_patterns.json'
    return read_json(path)['champions'] if path.exists() else {}


def attach_profile(champion, profiles):
    profile = profiles.get(champion['id'])
    if profile:
        champion['gameplay']['combat_patterns'] = profile


def flat_features(profile):
    return {'combat_primary': profile['primary'] if profile else '',
            'combat_tags': '|'.join(profile['tags']) if profile else ''}


def build_profiles():
    taxonomy = read_json(DATA / 'combat_pattern_taxonomy.json')
    metadata = read_json(DATA / 'combat_source_metadata.json')
    grouped = collections.defaultdict(list)
    with (DATA / 'combat_pattern_annotations.tsv').open(encoding='utf-8') as stream:
        for row in csv.DictReader(stream, delimiter='\t'):
            grouped[row['champion_id']].append(row)
    if set(grouped) != set(metadata['champions']):
        raise ValueError('Combat annotations must match reviewed champion IDs')
    profiles = {}
    for champion_id, source_info in metadata['champions'].items():
        role = source_info['role']
        if role not in ROLES:
            raise ValueError(f'{champion_id}: invalid role')
        rows = sorted(grouped[champion_id], key=lambda r: int(r['position']))
        if not 1 <= len(rows) <= 3 or [int(r['position']) for r in rows] != list(range(1, len(rows) + 1)):
            raise ValueError(f'{champion_id}: require 1–3 consecutive tag positions')
        tags = [r['tag'] for r in rows]
        if len(set(tags)) != len(tags) or not set(tags) <= set(taxonomy['tags']):
            raise ValueError(f'{champion_id}: duplicate or unknown combat tags')
        patterns = []
        for index, row in enumerate(rows):
            if row['confidence'] not in {'high', 'medium'}:
                raise ValueError(f'{champion_id}: unsupported confidence')
            if not 5 <= len(row['evidence'].split()) <= 45:
                raise ValueError(f'{champion_id}: require a brief evidence paraphrase')
            source = metadata['sources'][row['source_id']]
            if source['role'] is not None and source['role'] != role:
                raise ValueError(f'{champion_id}: source role does not match profile')
            span = {'locator': row['source_locator'], 'sha256': row['source_evidence_sha256']}
            if span not in source['evidence_spans']:
                raise ValueError(f'{champion_id}: unresolved evidence span')
            if not re.fullmatch(r'[0-9a-f]{64}', span['sha256']):
                raise ValueError(f'{champion_id}: invalid evidence fingerprint')
            patterns.append({
                'tag': row['tag'], 'prominence': 'primary' if index == 0 else 'secondary',
                'confidence': row['confidence'], 'condition': row['condition'] or None,
                'evidence': row['evidence'], 'source_id': row['source_id'],
                'source_name': source['name'], 'source_url': source['url'],
                'source_locator': row['source_locator'],
                'source_evidence_sha256': span['sha256'],
            })
        profiles[champion_id] = {
            'role': role, 'primary': tags[0], 'tags': tags, 'patterns': patterns,
            'reviewed_at': metadata['reviewed_at'], 'verified_patch': None,
            'method': 'editorial_interpretation_of_sourced_combat_descriptions',
            'source_quality_notes': source_info['source_quality_notes'],
            'caveat': 'Role-specific, non-exhaustive strategy snapshot. Conditional tags apply only to the stated form or build; tags are not strength rankings or validated quiz scores.',
        }
    return {'schema_version': '1.0.0', 'reviewed_at': metadata['reviewed_at'],
            'taxonomy': taxonomy['tags'], 'champions': profiles}


def combat_markdown(profile):
    if not profile:
        return ''
    taxonomy = read_json(DATA / 'combat_pattern_taxonomy.json')['tags']
    text = '\n## Combat patterns\n\n'
    text += f"Guide role: {profile['role']}. Editorial interpretations; primary means emphasis, not measured strength.\n\n"
    text += '| Pattern | Emphasis | Why it fits | Condition |\n|---|---|---|---|\n'
    for pattern in profile['patterns']:
        label = taxonomy[pattern['tag']]['label']
        text += f"| {label} | {pattern['prominence']} | {pattern['evidence']} | {pattern['condition'] or '—'} |\n"
    urls = dict.fromkeys((p['source_name'], p['source_url']) for p in profile['patterns'])
    text += '\n' + ' · '.join(f'[{name}]({url})' for name, url in urls)
    text += f" · Reviewed {profile['reviewed_at']}.\n"
    text += '\n[Tag definitions, evidence and matching limits](../COMBAT_PATTERNS.md).\n'
    return text


def export_csv(records, profiles):
    with (DATA / 'champion_combat_patterns.csv').open('w', newline='', encoding='utf-8') as stream:
        out = csv.DictWriter(stream, fieldnames=CSV_FIELDS, lineterminator='\n')
        out.writeheader()
        for champion in records:
            profile = profiles[champion['id']]
            for pattern in profile['patterns']:
                row = {key: pattern.get(key) for key in CSV_FIELDS}
                row.update(champion_id=champion['id'], role=profile['role'], reviewed_at=profile['reviewed_at'])
                out.writerow(row)
    # Preserve the existing portable catalog columns when adding derived features.
    path = DATA / 'champions.csv'
    with path.open(encoding='utf-8') as stream:
        reader = csv.DictReader(stream)
        rows = list(reader)
        fields = list(reader.fieldnames)
    for field in ['combat_primary', 'combat_tags']:
        if field not in fields:
            fields.append(field)
    with path.open('w', newline='', encoding='utf-8') as stream:
        out = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow({**row, **flat_features(profiles.get(row['id']))})


def main():
    data = build_profiles()
    profiles = data['champions']
    records = read_json(DATA / 'champions.json')
    expected = {c['id'] for c in records}
    if set(profiles) != expected:
        raise ValueError('Combat profile coverage must exactly match the champion roster')
    write_json(DATA / 'champion_combat_patterns.json', data)
    for champion in records:
        attach_profile(champion, profiles)
        write_json(DATA / 'champions' / (champion['id'] + '.json'), champion)
        dossier = ROOT / 'docs/champions' / (champion['id'] + '.md')
        text = dossier.read_text(encoding='utf-8')
        if '\n## Combat patterns\n' in text:
            start = text.index('\n## Combat patterns\n')
            end = text.find('\n## ', start + 5)
            text = text[:start] + (text[end:] if end >= 0 else '')
        anchor = '\n## Game phases\n' if '\n## Game phases\n' in text else '\n## Linked stories and media'
        if anchor not in text:
            raise ValueError(f"{champion['id']}: missing dossier insertion point")
        text = text.replace(anchor, combat_markdown(profiles[champion['id']]) + anchor, 1)
        dossier.write_text(text, encoding='utf-8')
    write_json(DATA / 'champions.json', records)
    export_csv(records, profiles)
    index = '# Champion combat pattern index\n\n'
    index += 'One reviewed guide role per champion. Tags are editorial interpretations, not provider labels or strength rankings. '
    index += 'Read [definitions and matching limits](COMBAT_PATTERNS.md); conditions are part of the match.\n\n'
    index += '| Champion | Guide role | Primary | Secondary | Conditions |\n|---|---|---|---|---|\n'
    labels = data['taxonomy']
    for champion in records:
        profile = profiles[champion['id']]
        secondary = ', '.join(labels[t]['label'] for t in profile['tags'][1:]) or '—'
        conditions = '; '.join(f"{labels[p['tag']]['label']}: {p['condition']}" for p in profile['patterns'] if p['condition']) or '—'
        index += f"| [{champion['name']}](champions/{champion['id']}.md) | {profile['role']} | {labels[profile['primary']]['label']} | {secondary} | {conditions} |\n"
    (ROOT / 'docs/COMBAT_INDEX.md').write_text(index, encoding='utf-8')
    counts = collections.Counter(p['tag'] for c in profiles.values() for p in c['patterns'])
    coverage = {
        'reviewed_at': data['reviewed_at'], 'champion_count': len(records),
        'profile_count': len(profiles), 'tag_assignments': sum(counts.values()),
        'tag_counts': dict(sorted(counts.items())),
        'conditional_assignments': sum(p['condition'] is not None for c in profiles.values() for p in c['patterns']),
        'profiles_with_source_quality_notes': sum(bool(c['source_quality_notes']) for c in profiles.values()),
        'missing_champion_ids': sorted(expected - set(profiles)),
        'scope': 'One reviewed guide role per champion; roster unchanged; quiz scoring not implemented.',
    }
    write_json(DATA / 'combat_coverage.json', coverage)
    print(f"Built {len(profiles)} combat profiles and {sum(counts.values())} tag assignments")


if __name__ == '__main__':
    main()
