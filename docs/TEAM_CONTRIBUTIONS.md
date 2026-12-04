# Champion team contributions

All **173 champions in the existing roster** have a team contribution profile with one primary and up to three secondary jobs: **464 assignments across 14 categories**. [Browse every champion](TEAM_INDEX.md).

Annotation review: December 4, 2026. Profiles cover one reviewed guide role per champion. These are non-exhaustive interpretations for future preference matching, not measured strength, frequency, current-patch performance or validated quiz scores.

## Categories

| Tag | Team benefit |
|---|---|
| `initiation` | Create a coordinated fight opening for allies to follow. |
| `frontline` | Absorb or divert pressure and occupy space ahead of teammates. |
| `peel` | Interrupt threats or disengage to preserve allied carries. |
| `ally_enabling` | Supply heals, shields, buffs, rescue, revival or coordinated repositioning. |
| `pick_setup` | Catch an exposed opponent to create a kill opportunity or numbers advantage. |
| `burst_damage` | Supply concentrated damage during a combo or finishing window. |
| `sustained_damage` | Maintain damage with repeated attacks, spells or damage-over-time effects. |
| `backline_access` | Reach or threaten enemy carries behind the initial frontline. |
| `ranged_pressure` | Reduce enemy health or discourage an approach before a committed fight. |
| `area_control` | Restrict contested space with effects, terrain, traps or displacement. |
| `objective_taking` | Supply kit-based neutral-objective damage or a finishing tool. |
| `siege_pressure` | Help pressure or defend structures with tower damage, wave clear or harassment. |
| `side_lane_pressure` | Threaten side structures or defenders while teammates operate elsewhere. |
| `vision_information` | Scout, reveal or manage vision with a champion-specific ability. |

These categories answer what a champion contributes to the team. Combat patterns describe how their exchanges and fights work. Some concepts share evidence: a crowd-control initiation can support both layers. The team layer adds map pressure, information, objective tools, frontline space and access to enemy carries. It does not merely copy combat primaries into team primaries.

Primary means the selected editorial emphasis, not the strongest champion in a category. A champion with a single retained contribution is not less useful than one with four: evidence coverage and the desired level of detail differ. An unlisted job is unknown or outside this pass, not an assertion that it is impossible.

## Evidence

All 173 Mobalytics guide pages were retrieved again on December 4. Their extracted strategy descriptions matched the existing reviewed fingerprints. Relevant combat evidence was reused where it directly established a team job; additional guide paragraphs support objectives, side pressure, frontline presence, backline access, structure pressure and information.

Each assignment has an original evidence paraphrase, exact source URL, section/paragraph locator and supporting paragraph SHA-256. `evidence_origin` distinguishes shared combat evidence reviewed for team use from new contribution annotation. Categories and prominence are our interpretations, not Mobalytics-authored tags. They were not inferred solely from class, lane or coarse ratings.

Six supplementary pages support retained evidence: Riot's Aurelion Sol, Aurora, Lillia and Zeri champion pages; Riot's Hwei ability deep dive; and Mobalytics' Nidalee counterplay page. Hwei's allied-support paragraph was read again for this pass. Retained supplementary evidence keeps its earlier source review date unless re-read; `source_reviewed_at` and the profile's annotation `reviewed_at` are separate. No videos or stream impressions were needed.

`high` confidence means direct tactical support in the selected passage; `medium` means a broader interpretation or a guide with known limitations. Neither is statistical confidence. Guide quality notes retain known stale or generic passages, and questionable mechanics are excluded from the annotation rationale. Paragraph hashes may include surrounding source wording: the narrower evidence paraphrase defines the retained claim. `verified_patch` remains null.

## Conditions and matching boundaries

- Apply the profile only to its reviewed role. Pantheon's profile covers Support, not every listed Pantheon position.
- Preserve form and build conditions. Kayn's backline access and burst describe Shadow Assassin; frontline and peel describe Darkin. Gnar's initiation/frontline and tank-build alternatives also retain their conditions.
- Distinguish objective damage from finishing. `objective_taking` uses `mechanism: damage_speed` or `finishing_tool`. Cho'Gath, Kalista and Nunu have a kit-based finishing interpretation; rapid objective damage does not automatically imply a reliable last hit or a safe solo attempt.
- Generic Smite access does not earn an objective tag. Generic support warding does not earn an information tag. Merely farming a side wave does not earn side pressure.
- Backline access does not establish reliable initiation or survival. Frontline durability does not establish team coordination or sufficient damage.
- Do not turn the convenience `tags` union into an unconditional quiz vector. Resolve form/build preferences or omit the conditional contribution from scoring. Keep difficulty tolerance, teammate dependence and player experience as separate inputs.

## Files and queries

- [Domain JSON](../data/champion_team_contributions.json): definitions and all profiles.
- [CSV](../data/champion_team_contributions.csv): one row per contribution, with conditions and objective mechanisms.
- [Editorial TSV](../data/team_contribution_annotations.tsv): maintained annotations.
- [Source metadata](../data/team_source_metadata.json): source review dates, roles, quality notes and retained evidence spans.
- [Vocabulary](../data/team_contribution_taxonomy.json) and [coverage](../data/team_coverage.json).

Full records embed the profile at `gameplay.team_contributions`. The main champion CSV adds `team_primary` and `team_tags`; use the detailed export for conditions. Champion dossiers and the visual browser show source-linked explanations. Browser and CLI contribution filters can combine with combat patterns and position; each selected profile must match the reviewed role.

```sh
python scripts/explore.py --team-contribution peel --role support
python scripts/explore.py --team-contribution side_lane_pressure --combat-pattern extended_fights --role top
```

```sql
SELECT c.name, t.role, t.prominence, t.condition, t.mechanism, t.evidence
FROM champion_team_contributions t
JOIN champions c ON c.id=t.champion_id
WHERE t.tag='objective_taking'
ORDER BY t.mechanism, c.name;
```

## Maintenance

After reading new evidence, update the editorial TSV and source metadata, then run:

```sh
python scripts/team_contributions.py
python scripts/build.py --sqlite-only
python scripts/build_web.py
python scripts/validate.py
python -m unittest discover -s tests
node tests/test_combat_web.js
node tests/test_team_web.js
```

The normal source build reattaches maintained profiles. New champions receive no invented fallback; validation flags the coverage gap. Updating this layer preserves existing lore, combat profiles and phase ratings. Quiz scoring and alternate-role coverage remain separate work.
