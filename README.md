# fyf-hindi-vetting

Checks Hindi text for Urdu/Persian-origin words and stiff academic Sanskrit, using one shared word register
(`hindi_vetting/hindi_register.json`) that also holds approved loanwords, finance terms and word-choice rules.

## Use it in a repo

**1. In CI (recommended).** Add `.github/workflows/hindi.yml`:

```yaml
name: Hindi
on:
  pull_request:
    paths: ['**/*.hi.md']
jobs:
  hindi:
    uses: HABSGconsulting/fyf-hindi-vetting/.github/workflows/vet.yml@v1.9.0
    with:
      paths: 'content/**/*.hi.md'   # where your Hindi files live
      version: 'v1.9.0'             # keep the same as the tag above
```

Only Hindi files changed in the pull request are checked, so older files do not block new work.
Pin the tag: a register update reaches a repo only when you change the tag.

**2. Locally.**

```bash
pip install "git+https://github.com/HABSGconsulting/fyf-hindi-vetting@v1.9.0"
hindi-vet content/guides/my-guide.hi.md        # files or folders
hindi-vet content --json                       # machine-readable
```

Exit code is 1 for error-severity findings and 2 for a missing path. Use `--report-only` to gather findings without failing;
structured draft rules are excluded unless `--include-drafts` is supplied.

## Lexicon warnings (1.10)
The context lexicon (550 approved words in 1.10) picks a suggestion from the words around a term. Its findings are warnings and never fail a
run. A word the register already reports is left to the register. Use `--no-lexicon` to turn the lexicon off.

## Repo-specific exceptions

Put a `hindi_register.local.json` in the repo root. It is picked up automatically:

```json
{
  "keep_as_is": ["बाज़ार"],
  "urdu_to_hindi": { "उदाहरणशब्द": "सुझाव" }
}
```

Supported keys: `keep_as_is`, `exact_only` (lists) and `urdu_to_hindi`, `stiff_academic` (word -> suggestion).

## Improving the shared register

1. The check flags a word you want to allow (or misses one you want flagged).
2. Edit `hindi_vetting/hindi_register.json` in a pull request here, add a line to `CHANGELOG.md`, bump `__version__`
   in `hindi_vetting/core.py`.
3. After merge, tag a release (for example `v1.9.0`). Repos adopt it by changing their pinned tag.

## How matching works

- Folds only क़/ख़/ग़/ज़/फ़ nukta variants; keeps ड़ and ढ़ distinct.
- Preserves legacy register matching while structured rules move to explicit forms.
- Skips front matter, link targets and approved words and phrases (whole matches only).
- Checks each part of a hyphenated compound.
- The language rules are in [`EDITORIAL_POLICY.md`](EDITORIAL_POLICY.md).
- Structured rules run in this order: tier 0 preserve, tier 2 phrase, tier 1 exact/inflected, then tier 3 advisory.
- Longer phrase/preserve matches lock their spans so shorter rules cannot fire inside them.

New reviewed rules live in the `rules` array of `hindi_vetting/hindi_register.json`; they support
domain scopes, explicit surface forms, examples/counterexamples and provenance. Only `approved` rules
run by default. Draft rules are inspected with `--include-drafts`. The learner continues to store
unreviewed dictionary candidates under `words` in `hindi_vetting/hindi_register.pending.json` and
reports those as non-failing warnings.

Run `hindi-vet --validate-register` before releasing. The flat legacy dictionaries remain supported
for compatibility, but still use suffix inference and do not yet carry per-entry provenance.

## Self-updating register

New words are found automatically; a human only reviews them.

1. **Weekly** (`learn.yml`, Mondays) the workflow clones every repo in `consumers.json`, collects Devanagari words the register has
   never seen, looks up their origin on Wiktionary (cached in `etymology_cache.json`, up to 1,500 lookups per run) and records
   Persian/Arabic/Urdu/Turkic ones in `hindi_register.pending.json`, then opens a pull request.
2. Until reviewed, pending words are shown by `hindi-vet` as **warnings** and never fail a build.
3. In the pull request, add a `suggestion` (pure Hindi/Sanskrit word) or set `"keep": true`, then run `hindi-learn promote`.
4. On merge, `release.yml` tags the new version and moves the floating `v1` tag. Repos that call the workflow with `@v1` get the
   new words with no change on their side.

Setup (once): add repository secret `HINDI_CORPUS_TOKEN` (fine-grained token, **Contents: read** on the consumer repos) and enable
*Settings > Actions > General > Allow GitHub Actions to create and approve pull requests*. To add a repo, add it to `consumers.json`.

Limits: the origin comes from Wiktionary, so rare words may be `unknown` (never flagged) and a few can be wrong; that is why a person reviews every pull request.
