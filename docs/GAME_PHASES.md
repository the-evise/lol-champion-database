# Champion game phases

All 173 champions in the existing roster have one role-specific Mobalytics guide profile, reviewed December 1, 2026. Each contains an original, brief summary for early, mid and late game, plus a low/medium/high potential label. These are strategy-guide assessments, not statistical performance estimates. This task does not refresh the champion roster or its existing Riot/Wiki snapshot.

| Source label | Potential |
|---|---|
| Weak | Low |
| Average | Medium |
| Strong | High |

The source's phase windows are approximately 0–15, 15–25 and 25+ minutes. They are display conventions rather than hard transitions: levels, purchases, matchup and game state matter. A low rating does not mean a champion is useless during that phase.

## Files and queries

- `data/champion_phases.json`: compact domain export keyed by champion ID, with source role, URL, review date and all three phases.
- `data/champions.json` and `data/champions/<ID>.json`: embedded under `gameplay.game_phases` for single-record access.
- `data/champion_phases.csv`: 519 rows, one per champion and phase, for spreadsheets and analysis.
- `data/phase_summaries.tsv`: authored summaries; no full guide text.
- `data/phase_guide_metadata.json`: source labels, retrieved role, source URL, content fingerprint and quality notes.
- `docs/champions/<ID>.md`: readable three-row table and source link.
- SQLite `champion_phases`: queryable records rebuilt with `python scripts/build.py --sqlite-only`.

```sql
SELECT c.name, p.role, p.potential, p.summary
FROM champion_phases p JOIN champions c ON c.id = p.champion_id
WHERE p.phase = 'late' AND p.potential = 'high'
ORDER BY c.name;
```

## Scope and source quality

Only the role displayed in the retrieved guide is covered. For example, Pantheon's current profile covers Support, not Top. Do not apply it to every listed position. Default guide routes can change role over time; the stored role and fingerprint describe the reviewed page.

Mobalytics guides sometimes reuse generic advice or contain inconsistent ability references. Summaries omit obvious ability-slot mistakes and unsupported guarantees. Affected profiles have `source_quality_notes`, also displayed in the UI. The source's explicit strength labels are retained even when surrounding prose sounds more positive or negative. The ratings have not been independently validated, and `verified_patch` is null rather than pretending the guide text was verified against a current patch. The review date records our reading date, not the guide's publication or update date.

The game-plan fingerprint hashes the normalized, extracted phase text; full guide bodies are kept out of the repository. Small source labels and original paraphrases are attributed with individual guide links. Read the linked guide for its full context.

## Maintenance

After reviewing changed guide pages, update their metadata and authored TSV summaries, then run:

```sh
python scripts/game_phases.py
python scripts/build.py --sqlite-only
python scripts/build_web.py
python -m unittest discover -s tests
```

The normal source rebuild also reattaches the maintained phase profiles and includes them in champion dossiers. New champions remain without a phase profile until a guide has been reviewed; the coverage test then identifies the gap. Never silently invent a label for missing guide data.

Skin matching is on hold. Existing skin records remain archived for now; these gameplay profiles do not use skin tags or skin interpretations.
