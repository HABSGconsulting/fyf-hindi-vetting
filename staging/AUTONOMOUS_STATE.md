# Autonomous run state
Branch `feat/v1.10-lexicon-pipeline`. Resume by reading this file.

## Done
- Earlier tracks: leak guard, compound agreement, `बदलना` cues, guide ranks 1-50, batches 001-022.
- 2026-12-23: maintainer rulings, familiar-word gloss, doubled-word gate (`doubles.py`), ranks 51-100,
  deepening and pruning of batches 008-022, promotion pack regenerated.

- Accuracy pass: one `(English)` gloss rule, government glossary fixes, `CLEARED_REVIEW.md`, cutover plan.

## Waiting for the maintainer
- Approve or strike lines in `rare_word_glosses.tsv`.
- Check `GOV_GLOSSARY_CHECKLIST.md` against RBI, SEBI, IRDAI, MCA and tax sources.
- Read `V1.10_CUTOVER_PLAN.md` and answer its two decisions. Do not execute it without a go-ahead.

## Not to do without a ruling
- No flat-register write mode. Keep the word-origins JSON uncommitted. Do not draft the remaining queue words.
- Do not touch `main`, `v1`, PR #3 or the live register.
