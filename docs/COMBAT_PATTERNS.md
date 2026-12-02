# Champion combat patterns

All **173 champions in the existing roster** have one reviewed role-specific combat profile, with **373 tag assignments** across ten patterns. Each has one primary and up to two secondary patterns. [Browse the full champion table](COMBAT_INDEX.md).

Reviewed December 2, 2026. This is a strategy interpretation for future preference matching, not a strength ranking or a validated quiz model. The champion roster and existing early/mid/late ratings were not refreshed in this pass.

## Vocabulary

| Tag | Meaning |
|---|---|
| `poke` | Wear enemies down with ranged harassment before committing. |
| `short_trades` | Take a brief exchange, then disengage or wait for another rotation. |
| `burst` | Concentrate damage into a combo, assassination or finishing window. |
| `extended_fights` | Continue contributing through repeated attacks, spell cycles or combat sustain. |
| `all_in` | Commit onto a target and keep fighting at close range. |
| `engage` | Create an opening with initiation or crowd control that allies can follow. |
| `pick` | Catch an isolated, exposed or mispositioned opponent. |
| `peel` | Interrupt, displace or disengage threats to protect allied carries. |
| `ally_enabling` | Support teammates through healing, shielding, buffs or survival tools. |
| `zone_control` | Make an area or route dangerous with effects, terrain, traps or control threats. |

`all_in` and `engage` are separate: committing onto a target does not necessarily mean a champion can start a coordinated team fight. `burst` and `pick` are also separate: damage timing differs from choosing an exposed target. Protection and enabling let supports have meaningful profiles without assigning them artificial damage patterns.

Primary means the editorial emphasis of this profile. It is not a measured frequency, superiority, exclusivity or a numerical quiz weight. The list is deliberately non-exhaustive: not listing a tag does not establish that a champion cannot perform it.

## Evidence and source quality

All 173 Mobalytics guide pages were retrieved and their strengths, weaknesses, phase plans and power-spike descriptions inspected. The annotations were authored per champion; classes and keyword matches were not used to automatically classify champions. Specific supporting paragraphs were then located and fingerprinted for traceability.

Mobalytics supplies the descriptions, **not these standardized tags**. Every assignment includes an original brief evidence paraphrase, source URL, section/paragraph locator, confidence and SHA-256 of the supporting extracted paragraph. Source text stays outside the committed repository.

Seven supplementary pages resolve sparse or questionable descriptions: Mobalytics' Aurora combo page and Nidalee counterplay page; Riot's Aurelion Sol, Aurora, Lillia and Zeri champion pages; and Riot's Hwei ability deep dive. Video or stream evidence was unnecessary for this pass. The Hwei article describes his design at release; it supports broad patterns, not current numeric tuning.

Several guides include generic advice, old mechanics, missing ability-slot labels or internal inconsistencies. Source-quality notes identify affected profiles, and questionable statements were excluded from the tag rationale. For example, Aurelion Sol's old E-charge instruction and Zeri's older anti-shield advice were not used. Supporting paragraph fingerprints can include surrounding source wording; the original evidence paraphrase defines the narrower claim retained.

Confidence records how directly the selected passage supports the pattern: `high` for explicit tactical support, `medium` for broader interpretation or a guide with known quality limitations. It is neither statistical confidence nor independent gameplay validation. `verified_patch` remains null. A review date is our reading date, not the source's update date.

## Role, form and build scope

Each profile applies to the role displayed by its retrieved guide. For example, Pantheon covers Support, Diana covers Mid, and Heimerdinger covers Top. A champion's other roster positions do not inherit that role's profile.

Conditional annotations carry a human-readable `condition`: Gnar's poke is Mini-form and engage is Mega-form; Kayn's burst is Shadow Assassin, while sustained fighting and peel describe Darkin; Kog'Maw's poke is more prominent in an AP-oriented build. Conditions must be preserved in result explanations.

For quiz scoring, do not flatten conditional tags into unconditional abilities. Resolve a form/build preference or explicitly present the condition; otherwise omit that conditional assignment from scoring. The top-level `tags` array is a convenience union for browsing, and its membership alone is not a complete scoring input. Source coverage currently permits broad matching in one role per champion, not an all-role recommender.

## Data access

- [Domain JSON](../data/champion_combat_patterns.json): vocabulary and champion profiles.
- [CSV](../data/champion_combat_patterns.csv): one row per tag, including role, evidence and condition.
- [Coverage](../data/combat_coverage.json): counts and gaps.
- [Editorial TSV](../data/combat_pattern_annotations.tsv): maintained annotations; `position` orders primary then secondary patterns.
- [Source metadata](../data/combat_source_metadata.json): reviewed URLs, roles, quality notes and evidence fingerprints.
- [Vocabulary JSON](../data/combat_pattern_taxonomy.json): stable identifiers and definitions.

Profiles are embedded at `gameplay.combat_patterns` in aggregate and individual champion JSON. The main champion CSV includes `combat_primary` and `combat_tags`; use the dedicated CSV or JSON when conditions matter. Champion Markdown dossiers include the pattern table. The visual browser has a combat-pattern filter and source-linked explanations; combining a pattern and position matches the reviewed guide role.

```sh
python scripts/explore.py --combat-pattern peel --role support
python scripts/explore.py --champion Kayn --json
```

```sql
SELECT c.name, p.tag, p.prominence, p.condition, p.evidence
FROM champion_combat_patterns p
JOIN champions c ON c.id = p.champion_id
WHERE p.role = 'support' AND p.tag = 'peel'
ORDER BY c.name;
```

## Maintenance

Update the authored TSV and source metadata after reading a changed source, then rebuild:

```sh
python scripts/combat_patterns.py
python scripts/build.py --sqlite-only
python scripts/build_web.py
python scripts/validate.py
python -m unittest discover -s tests
node tests/test_combat_web.js
```

The normal source build reattaches maintained combat profiles and preserves them in JSON, the main CSV, dossiers and SQLite. A new champion has no invented fallback profile: coverage validation identifies the gap until annotations have been reviewed. The normal validator also detects stale exports after an annotation change. Full biography research, personality scores, alternate-role coverage and quiz scoring remain separate work.
