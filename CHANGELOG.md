# Changelog

## 1.7.0
- `hindi-learn discover|promote|bump`: finds new Persian/Arabic/Urdu/Turkic-origin words (Wiktionary etymology, cached) and keeps them in `hindi_register.pending.json`.
- Pending words appear as warnings in `hindi-vet`, never failures.
- Weekly `learn.yml` opens a review pull request; `release.yml` tags releases and moves the floating `v1` tag.

## 1.6.1
- Reusable workflow accepts several space-separated pathspecs (for example `content/hi/**/*.md i18n/hi.yaml`).
- v1.6.0 only accepts a single pathspec; use 1.6.1 or later.

## 1.6.0
- Packaged as `fyf-hindi-vetting` (pip-installable, `hindi-vet` command, reusable GitHub workflow).
- Per-repo exceptions via `hindi_register.local.json` (keep_as_is, exact_only, extra rules).

## 1.5.0
- Matching ignores the nukta (ज़्यादा and ज्यादा are the same word) and catches inflected forms (सालों, नुकसानों).
- `exact_only` is now honoured.
- Compiled once: about 400x faster. `--json` output. Self-tests.

## 1.4.0
- Register version before packaging.
