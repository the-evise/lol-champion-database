# Dependence on teammates

Every champion has a Low, Medium or High rating for one reviewed Mobalytics guide role. These are authored interpretations of the guide's tools, limitations and game plan. **Mobalytics does not publish these dependence ratings.** They are ordinal categories, not percentages or a measured ratio.

| Rating | Meaning |
|---|---|
| Low | Can pursue a meaningful default plan through comparatively independent picks, duels or side pressure. |
| Medium | Has independent tools, but grouped damage, committed entries or important phases materially benefit from allied help. |
| High | The core reviewed plan regularly needs allies to supply damage, protection, setup or coordinated follow-up. |

Low does not mean winning alone. High does not mean weak. Everyone needs teammates to win a normal game. The rating asks how much the champion's core contribution relies on others acting with them, rather than evaluating the player's ability, current balance or success rate.

## Review method

The December 4, 2026 review assessed all 173 champions individually using the same guide role as the combat and team-contribution profiles. Strategy sections were retrieved for the team-contribution review that day and reused for this assessment; all 173 extracted-text fingerprints match the earlier combat manifest. Sources are linked in every profile and dossier. Full source prose is not redistributed.

Low ratings require evidence of an independent plan. Medium ratings require evidence of both independence and a relevant limitation or cooperation demand. High ratings use direct reliance statements or the context of a core plan whose utility, control or damage window is converted by allies. A generic recommendation to group is not sufficient by itself. A limitation such as immobility helps explain a rating alongside the rest of the kit and plan; it is not an automatic scoring formula.

Reasons are brief editorial paraphrases. Evidence entries identify the supporting section and paragraph by locator and SHA-256. `independence` and `reliance_or_limitation` describe how a paragraph was used; a limitation paragraph does not necessarily state teammate dependence explicitly. The overall label is an inference from the combined evidence. Confidence describes that inference, separately from the dependence level. Aurelion Sol and Locke have low-confidence, provisional labels.

We assess the overall reviewed game plan, without averaging phase ratings. Early weakness, item dependence, mechanical difficulty and dependence on enemy composition do not independently determine a label. Nidalee's difficulty does not prevent a Low rating; Sylas's enemy-ultimate options are not counted as an allied requirement. A champion's role is part of the assessment: support Pantheon's High rating does not apply automatically to Top Pantheon.

## Conditions matter

The `condition` field narrows a profile to a stated plan where necessary, such as tank Malphite, AD-oriented Kog'Maw or engage-oriented Jarvan IV. Read `context_notes` for mixed forms and alternate builds, especially Kayn, Gnar, Gragas and Malphite. A single label is a useful quiz feature, but cannot describe every build, phase or team composition.

Source-quality notes are retained from the combat review, with additional warnings in profile context. Outdated or misplaced details are excluded from the reasoning where identified, including Jungle-gank advice in Trundle's Top guide, old Yuumi ability advice and imprecise Mordekaiser healing-reduction wording. `verified_patch` remains null: the source snapshot and editorial review dates do not establish current-patch verification.

## Data and access

| File / field | Purpose |
|---|---|
| `data/teammate_dependence_editorial.json` | Authored ratings, reasons, context and pinned evidence |
| `data/teammate_dependence_rubric.json` | Ordered labels and cooperation-need definitions |
| `data/dependence_source_metadata.json` | Reviewed source URLs, dates and retained paragraph fingerprints |
| `data/champion_teammate_dependence.json` | Generated full profiles, keyed by champion ID |
| `gameplay.teammate_dependence` | The same profile embedded in each champion record |
| `data/champion_teammate_dependence.csv` | One row per champion with role, reason and context |
| `data/dependence_coverage.json` | Coverage, rating counts and provisional IDs |
| [Champion index](DEPENDENCE_INDEX.md) | All 173 ratings and explanations |

Regenerate with `python scripts/teammate_dependence.py`. The standard source build also attaches the committed profiles. Rebuild SQL with `python scripts/build.py --sqlite-only`; the `champion_teammate_dependence` table stores one champion-role rating, reason, condition, cooperation needs and evidence. Full context is also preserved in the champion JSON column.

```bash
python scripts/explore.py --teammate-dependence low --role jungle
python scripts/explore.py --teammate-dependence high --team-contribution peel --role support --json
```

The browser has a dependence filter and a section on each profile. Ratings are loaded through a small separate index so the existing compact catalog remains below its size budget. Combining a dependence filter with a position requires that position to match the reviewed role, as well as a client-listed position.

## Quiz use

Use this as one preference feature: independent action versus coordinated contribution. Keep the three labels ordered, but do not assume equal numeric distances. Match within the requested, reviewed role and preserve conditions and low-confidence warnings. A later quiz should explain the reason, combine this with combat patterns and team contribution, and validate its recommendation weights with users. This change adds descriptive data and browsing; it does not implement quiz scoring.
