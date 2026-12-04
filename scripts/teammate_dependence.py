"""Build ordinal, role-specific teammate dependence from reviewed editorial data."""
import collections
import csv
import re

from combat_patterns import ROOT, DATA, ROLES, read_json, write_json

LEVELS = {'low', 'medium', 'high'}
CAVEAT = ('Editorial ordinal assessment, not a Mobalytics rating or a percentage. '
          'One guide role; builds, forms, matchup and game state can change cooperation needs. '
          'Low does not mean solo winning, and high does not mean weak. Not a validated quiz weight.')


def load_profiles():
    path = DATA / 'champion_teammate_dependence.json'
    return read_json(path)['champions'] if path.exists() else {}


def attach_profile(champion, profiles):
    if champion['id'] in profiles:
        champion['gameplay']['teammate_dependence'] = profiles[champion['id']]


def flat_features(profile):
    return {'teammate_dependence': profile['rating'] if profile else '',
            'dependence_confidence': profile['confidence'] if profile else ''}


def build_profiles():
    editorial = read_json(DATA / 'teammate_dependence_editorial.json')
    metadata = read_json(DATA / 'dependence_source_metadata.json')
    rubric = read_json(DATA / 'teammate_dependence_rubric.json')
    profiles = {}
    for cid, row in editorial['champions'].items():
        if row['role'] not in ROLES or row['rating'] not in LEVELS or row['confidence'] not in LEVELS:
            raise ValueError(f'{cid}: invalid dependence role, rating or confidence')
        if len(set(row['needs'])) != len(row['needs']) or not set(row['needs']) <= set(rubric['needs']):
            raise ValueError(f'{cid}: invalid cooperation needs')
        if row['rating'] != 'low' and not row['needs']:
            raise ValueError(f'{cid}: medium/high rating needs an explicit allied requirement')
        if not 15 <= len(row['rationale'].split()) <= 85:
            raise ValueError(f'{cid}: require a brief authored rationale')
        if row['condition'] is not None and not row['condition'].strip():
            raise ValueError(f'{cid}: empty build condition')
        signals = {e['signal'] for e in row['evidence']}
        required = {'independence'} if row['rating'] == 'low' else {'independence', 'reliance_or_limitation'} if row['rating'] == 'medium' else {'reliance_or_limitation'}
        if not required <= signals or not signals <= {'independence', 'reliance_or_limitation'}:
            raise ValueError(f'{cid}: missing evidence for rating reasoning')
        evidence = []
        for item in row['evidence']:
            if item['source_id'] != f'mobalytics:combat:{cid}':
                raise ValueError(f'{cid}: evidence belongs to another champion')
            source = metadata['sources'][item['source_id']]
            span = {'locator': item['source_locator'], 'sha256': item['source_evidence_sha256']}
            if source['role'] != row['role']:
                raise ValueError(f'{cid}: evidence role mismatch')
            if span not in source['evidence_spans'] or not re.fullmatch('[0-9a-f]{64}', span['sha256']):
                raise ValueError(f'{cid}: unresolved dependence evidence fingerprint')
            evidence.append({**item, 'source_name': source['name'], 'source_url': source['url'],
                             'source_reviewed_at': source['reviewed_at']})
        profiles[cid] = {**row, 'evidence': evidence, 'reviewed_at': editorial['reviewed_at'],
                         'verified_patch': None, 'method': 'editorial_ordinal_interpretation_of_cooperation_needs',
                         'caveat': CAVEAT}
    return {'schema_version': '1.0.0', 'reviewed_at': editorial['reviewed_at'],
            'rating_order': rubric['rating_order'], 'champions': profiles}


def dependence_markdown(profile):
    if not profile:
        return ''
    rubric = read_json(DATA / 'teammate_dependence_rubric.json')
    needs = ', '.join(rubric['needs'][n] for n in profile['needs']) or 'Comparatively independent default plan'
    text = '\n## Teammate dependence\n\n'
    text += f"**{profile['rating'].title()}** · {profile['role']} guide · {profile['confidence']} confidence.\n\n{profile['rationale']}\n\n"
    text += f'Cooperation needs: {needs}.\n\n'
    if profile['condition']:
        text += f"Scope: {profile['condition']}\n\n"
    for note in profile['context_notes']:
        text += note + '\n\n'
    urls = dict.fromkeys((e['source_name'], e['source_url']) for e in profile['evidence'])
    text += ' · '.join(f'[{name}]({url})' for name, url in urls)
    text += f" · Annotation review: {profile['reviewed_at']}.\n\n"
    text += '[Rating rubric, evidence and quiz limits](../TEAMMATE_DEPENDENCE.md).\n'
    return text


def main():
    data = build_profiles()
    profiles = data['champions']
    records = read_json(DATA / 'champions.json')
    expected = {c['id'] for c in records}
    if set(profiles) != expected:
        raise ValueError('Dependence coverage must exactly match champion roster')
    write_json(DATA / 'champion_teammate_dependence.json', data)
    fields = ['champion_id', 'role', 'rating', 'confidence', 'needs', 'rationale', 'condition', 'context_notes', 'source_urls', 'reviewed_at']
    with (DATA / 'champion_teammate_dependence.csv').open('w', newline='', encoding='utf-8') as stream:
        out = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n'); out.writeheader()
        for c in records:
            p = profiles[c['id']]
            out.writerow({**{k: p[k] for k in ['role', 'rating', 'confidence', 'rationale', 'condition', 'reviewed_at']},
                          'champion_id': c['id'], 'needs': '|'.join(p['needs']), 'context_notes': ' | '.join(p['context_notes']),
                          'source_urls': '|'.join(dict.fromkeys(e['source_url'] for e in p['evidence']))})
    for c in records:
        attach_profile(c, profiles)
        write_json(DATA / 'champions' / (c['id'] + '.json'), c)
        path = ROOT / 'docs/champions' / (c['id'] + '.md')
        text = path.read_text(encoding='utf-8')
        if '\n## Teammate dependence\n' in text:
            start = text.index('\n## Teammate dependence\n'); end = text.find('\n## ', start + 5)
            text = text[:start] + (text[end:] if end >= 0 else '')
        anchor = '\n## Team contributions\n'
        if anchor not in text:
            raise ValueError(f"{c['id']}: missing dossier insertion point")
        path.write_text(text.replace(anchor, dependence_markdown(profiles[c['id']]) + anchor, 1), encoding='utf-8')
    write_json(DATA / 'champions.json', records)
    path = DATA / 'champions.csv'
    with path.open(encoding='utf-8') as stream:
        reader = csv.DictReader(stream); rows = list(reader); fields = list(reader.fieldnames)
    fields += [k for k in flat_features(None) if k not in fields]
    with path.open('w', newline='', encoding='utf-8') as stream:
        out = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n'); out.writeheader()
        out.writerows({**r, **flat_features(profiles[r['id']])} for r in rows)
    index = '# Teammate dependence index\n\n'
    index += 'One reviewed role per champion. [Rubric and quiz limits](TEAMMATE_DEPENDENCE.md). Ratings are editorial, ordinal and conditional, not percentages.\n\n'
    index += '| Champion | Guide role | Dependence | Confidence | Reason | Scope / context |\n|---|---|---|---|---|---|\n'
    for c in records:
        p = profiles[c['id']]; context = ' '.join(filter(None, [p['condition'], *p['context_notes']])) or '—'
        index += f"| [{c['name']}](champions/{c['id']}.md) | {p['role']} | {p['rating'].title()} | {p['confidence']} | {p['rationale']} | {context} |\n"
    (ROOT / 'docs/DEPENDENCE_INDEX.md').write_text(index, encoding='utf-8')
    write_json(DATA / 'dependence_coverage.json', {'reviewed_at': data['reviewed_at'], 'champion_count': len(records),
               'profile_count': len(profiles), 'rating_counts': dict(collections.Counter(p['rating'] for p in profiles.values())),
               'confidence_counts': dict(collections.Counter(p['confidence'] for p in profiles.values())),
               'conditional_profiles': sum(p['condition'] is not None for p in profiles.values()),
               'provisional_champion_ids': [cid for cid, p in profiles.items() if p['confidence'] == 'low'],
               'missing_champion_ids': sorted(expected - set(profiles)), 'scope': CAVEAT})
    print(f'Built {len(profiles)} teammate dependence profiles')


if __name__ == '__main__':
    main()
