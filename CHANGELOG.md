# Changelog

## 1.10.2
- Fix: `की बदौलत` and `के ज़रिए` were rewritten with a doubled `की` or `के`. बदौलत now suggests `कृपा से`,
  ज़रिए suggests `सहारे`, so the `की` / `के` already in the sentence stays.

## 1.10.1
- Fix: `के बावजूद` was rewritten with a doubled `के`.
- Fix: बेसब्र now suggests a word the checker accepts.
- Remove dead or mistyped register entries; the deposit terms move to `finance_terms_hi`.
- Reusable workflow: installs the version it is pinned to, checks renamed files, matches root and top-level files,
  and asks only for read access.
- Releases run CI first. The floating `v1` tag is now moved by hand.
- The learner no longer runs on a schedule while it is redesigned.
- Staging reports keep match flags only.

## 1.10.0
- Context engine (`hindi_vetting/engine.py`) with 550 approved Wave A words in `hindi_vetting/lexicon/`. Lexicon
  findings are warnings only and never fail a run; a word the register reports is left to the register.
- `--no-lexicon` runs the register alone. `--lexicon DIR` tries another lexicon. `--validate-register` also checks it.
- `scripts/lexicon/promote.py` promotes only entries approved in `staging/approvals.tsv`.
- Register cleanup, so suggestions use no Urdu, Persian or borrowed words: `Fixed Deposit`, `Recurring Deposit`,
  `बिल्कुल`, `चश्मा`, `रोज़मर्रा`, `तब्दील`, `अक़लमंदी`, `कदर`, `कैद`, `फुर्सत`, `बदतर`, `ख़ामी`, `बावजूद`,
  `संज्ञानात्मक`, `विवेकपूर्ण` have new suggestions.
- Register rules removed: `कमीज़` (suggested `शर्ट`), `प्रवृत्ति` and `पूर्णतः` (both are pure Hindi).
- `गैर-बैंकिंग` is allowed as written; its warning is gone.

## 1.9.0
- Add context-aware tiered replacement and preserve rules, selective nukta matching, and register integrity validation.
- Keep learner-generated pending words in their existing warning-only format while supporting structured draft rules.
- Add `EDITORIAL_POLICY.md` (strict pure Hindi, English in brackets, audit of `keep_as_is`).
- Each part of a hyphenated compound is checked, including गैर- compounds. Words before a danda are matched.
- `keep_as_is` matches whole words and phrases only.
- Explicit pure-Hindi forms for plurals and derived words of कानून, कारोबार, किताब, मौसम, ख़रीदार, ज़िम्मेदारी.
  An inflected form no longer resolves to an `exact_only` word (पेशे now suggests व्यवसाय).
- तेज़ी से → तीव्रता से is an approved phrase rule; तेज़ी → उछाल / तीव्र वृद्धि.
- New suggestions: ख़राब → बुरा, नाज़ुक → संवेदनशील, क़लम → लेखनी, फौरन → तुरंत, ग़लत → अनुचित / अशुद्ध,
  ग़लती → भूल / त्रुटि, बाज़ी → दाँव, घटिया → निकृष्ट, कर्ज़ → ऋण, यकीन → विश्वास.
- Intentionally new against v1.8.0: कारोबारी is flagged inside कारोबारी दिनों, and words before । or ॥ are flagged.
- Settled गैर- compounds have pure-Hindi rules (अशासकीय, अवैध, अनर्जक, अनावश्यक, अनुत्तरदायी, अनुपस्थित).
  गैर-बैंकिंग is a warning until official terminology is checked. Other गैर- compounds still flag bare गैर.
- पेशी is no longer matched (it can mean muscle or a court appearance; queued for v1.10).
- No longer flagged: तुरंत and तात्कालिक (Indic words), दराज (awaiting a pure-Hindi equivalent), and नौकरी and कानूनी
  (approved in `keep_as_is`, queued for v1.10).
- Draft rules only add findings; they never hide or downgrade an approved one.
- The CLI exits with code 2 on a missing path; the reusable workflow handles Hindi and spaced filenames and
  defaults to the `v1` tag.

## 1.8.0
- Flags common Urdu/Persian words the register missed: फ़ायदेमंद, हालांकि (anusvara spelling), माहौल, तलाश, बावजूद, चूंकि, हालात, मामले, ख़बरें, आमतौर, मुक़ाबले, हद, पेश, जल्द, बारीकी, ताकि, शुरुआत, शुरुआती, पैदा, चीज़, तरफ़, साफ़.
- पेश, हद, जल्द and साफ़ match exactly only (so पेशेवर, हदें-like forms are not caught by inflection).
- हिस्सेदारी and हिस्सेदार kept as finance terms (stake, shareholder).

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
