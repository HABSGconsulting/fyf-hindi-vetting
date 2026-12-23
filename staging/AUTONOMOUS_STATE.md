# Autonomous run state
Branch `feat/v1.10-lexicon-pipeline`. Resume by reading this file.

## Done
- Earlier tracks: leak guard, compound agreement, `बदलना` cues, guide ranks 1-50, batches 001-022.
- 2026-12-23: maintainer rulings, familiar-word gloss, doubled-word gate (`doubles.py`), ranks 51-100,
  deepening and pruning of batches 008-022, promotion pack regenerated.

- Accuracy pass: one `(English)` gloss rule, government glossary fixes, `CLEARED_REVIEW.md`, cutover plan.

- v1.10 cutover built (`engine.py`, `lexicon/`, `promote.py`, `approvals.tsv`); lexicon ships empty.

## Waiting for the maintainer
- Review and merge PR #3.
- Review `approvals.tsv`, then run `promote.py`.
- Check `GOV_GLOSSARY_CHECKLIST.md`.

## Not to do without a ruling
- No flat-register write mode. Keep the word-origins JSON uncommitted. Do not draft the remaining queue words.
- Do not touch `main`, `v1`, PR #3 or the live register.
