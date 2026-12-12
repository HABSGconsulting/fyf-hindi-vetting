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
    uses: HABSGconsulting/fyf-hindi-vetting/.github/workflows/vet.yml@v1.6.1
    with:
      paths: 'content/**/*.hi.md'   # where your Hindi files live
      version: 'v1.6.1'             # keep the same as the tag above
```

Only Hindi files changed in the pull request are checked, so older files do not block new work.
Pin the tag: a register update reaches a repo only when you change the tag.

**2. Locally.**

```bash
pip install "git+https://github.com/HABSGconsulting/fyf-hindi-vetting@v1.6.1"
hindi-vet content/guides/my-guide.hi.md        # files or folders
hindi-vet content --json                       # machine-readable
```

Exit code is 1 when anything is flagged.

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
3. After merge, tag a release (for example `v1.7.0`). Repos adopt it by changing their pinned tag.

## How matching works

- Ignores the nukta, so ज़्यादा, ज्यादा and the single-character form all match.
- Catches common inflections (सालों, नुकसानों) except for words listed in `exact_only`.
- Skips front matter, link targets and approved multi-word phrases.
