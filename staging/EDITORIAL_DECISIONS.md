# Editorial decisions and open traps

Running record of editorial observations. `Decided` means a rule to follow, `Open` needs a ruling, `Trap to Watch`
is a way the pipeline can go wrong. Nothing here changes the register or any batch by itself.
Counts from private repositories are never recorded here; they stay in `.cache/` (gitignored).

## Word rulings

| Topic | Status | Notes | Action needed |
|---|---|---|---|
| `नक़दी`, `नकद`, `नगद` | Decided | `नकद` and `नगद` share the Arabic root *naqd* with `नक़दी`, so they are never pure-Hindi suggestions. Split by context: `रोकड़` / `रोकड़ राशि`, `रोकड़ प्रवाह`, `तुरंत भुगतान`. | Add the `तुरंत भुगतान` context; add `नगद` to the loanword list. |
| `बदल`, `बदलना` | Open | Kaikki marks both as Arabic. Verify the link for `बदलना` itself. Separate noun and verb senses: `परिवर्तन`, `प्रतिस्थापन`, `अदला-बदली`, `परिवर्तित होना/करना`. `अदला-बदली` is built on `बदल`, so it needs the same check. | Rule before any ordinary verb is flagged. |
| `वापसी`, `वापस` | Decided | `वापसी` is split by sense; see "Rulings before Stage 3" (2026-12-25). `वापस` keeps the 2026-12-22 and 2026-12-23 rulings. | None. |
| `कि`, `या`, `सकता` | Trap to Watch | Kaikki homograph or origin tags collide with core Hindi conjunctions and auxiliaries. | Never draft them as replacements. |
| `कम` | Trap to Watch | Very common and grammatical; needs the gap tokens `ही`, `भी`, `नहीं`, `तो`. | Review every context before promotion. |
| `आम` | Trap to Watch | The fruit sense must be protected. | See "Found while checking". |
| `सामान` | Trap to Watch | Do not suggest Arabic `माल`. Feminine plural suggestions need an agreement check. | Keep agreement check on. |
| `किराया` | Open | `आवास-शुल्क` for rent, `भाड़ा` for hire or fare. | Rule on the split. |
| `तेज़ी`, `तेज़ी से`, `ख़राब`, `नाज़ुक`, `ग़लत`, `बाज़ी` | Trap to Watch | Meaning depends on context. | No flat 1:1 rule. |
| `दराज` | Decided | No `दराज़` or `घर्रा` in suggestions. | None. |
| `क़लम` | Decided | `लेखनी`. | None. |
| `गैर-`, `बे-`, `ना-`, `कम-`, `बद-`, `ला-` compounds | Decided | Draft whole compounds. Never a standalone `गैर → पराए` (the live register still has that entry). `गैर-बैंकिंग` waits for a GoI/RBI terminology check. | Check RBI usage; decide on the register entry. |

## Institutional terms

| Topic | Status | Notes | Action needed |
|---|---|---|---|
| Official noun plus `(English)`, e.g. `अधिकोष (Bank)` | Decided | Valid when no simpler native Hindi word exists. | Bare or transliterated English gets flagged once bracket-aware matching exists. |

## Part of speech, gender, variants and Indic words

| Topic | Status | Notes | Action needed |
|---|---|---|---|
| `खरीदारी` and `खरीदार` | Decided | `क्रय` for the act, `क्रेता` for the person. | Keep separate entries. |
| `ज़िम्मेदारी` (f.) → `उत्तरदायित्व` (m.) | Decided | Gender changes. | Agreement check. |
| `पेशे` and `पेशी` | Trap to Watch | Profession against court appearance. | Keep forms apart. |
| `कानून`, `कारोबार`, `किताब`, `मौसम` | Trap to Watch | Plurals and adjectives must survive. | Check forms when promoting. |
| `बहीखाता`/`बही-खाता`, `स्टॉप-लॉस`/`स्टॉपलॉस` | Decided | Spelling variants are one entry. | None. |
| `तात्कालिक`, `तुरंत` | Decided | Indic: keep out of `urdu_to_hindi` as sources. `फौरन → तुरंत` is correct. | None. |

## Loanwords inside register suggestions (cleanup list)

Status: Open. Words to remove from suggestions: `मद`, `वसूली`, `बदल` (for `तब्दील`), `खराब`, `कमी`, `खाली`,
`रोज़`, `बंद`, `ऐनक`, `आदत`, `तरह`, `हद`, `शर्ट`. The live register has suggestions containing `बदल`, `ऐनक`,
`शर्ट`, `बंद`, `खाली`, `खराब`, `कमी`, `पूरी तरह`, `रोज़`, `हद` and `आदत`. No draft suggestion contains a listed word.
`मद` here means the Arabic accounting word, not Sanskrit `मद` (pride).

## Unverified etymologies (Open, `needs_review`)

`तिजोरी`, `दिवालिया`, `मलबा`, `घटिया`, `बहीखाता`, `बारात`, `रूपी`, and the forms `कारोबारियाँ`, `मौसमियों`.

## Technical, pipeline and licensing guardrails

| Topic | Status | Notes |
|---|---|---|
| Matching | Decided | Whole-word `keep_as_is` masking, hyphen splitting, drafts never override errors, cached regex. |
| Files | Decided | Use `git ls-files` for Hindi file names; a missing path exits non-zero. |
| Validation | Decided | Run the validator unpiped or under `set -euo pipefail` (`scripts/lexicon/run_checks.sh`). |
| Counterexamples | Decided | Never a copy with the replacement swapped in. |
| Inflections | Decided | Cross-check against Kaikki's attested `forms`; keep the `ई`-ending plural fix. |
| `padkosh` | Trap to Watch | OCR text, so check spelling. No law, banking or tax subjects: mark `pending_manual_rbi_tax_legal`. |
| Licences | Decided | Keep our MIT text apart from CC-BY-SA material and © CSTT terms. Never copy glosses. |
| Hindi WordNet | Open | Parked until its licence is confirmed. |
| Corpus counts | Decided | Counts from private repositories stay in `.cache/`. `staging/corpus_priority.json` is untracked and gitignored. |
| `release.yml` | Trap to Watch | A push to `main` touching `hindi_vetting/**` or `pyproject.toml` releases automatically. |

## Found while checking these notes

| Topic | Status | Notes | Action needed |
|---|---|---|---|
| `नगद` | Trap to Watch | Not in the pipeline's loanword lists, so the validator would pass it as a suggestion. | Add it. |
| Draft sense `आम का पेड़ → आम्र वृक्ष` | Open | It replaces the Indic fruit word, against the rule to protect the fruit sense. | Remove the sense. |
| Draft sense `मद में चूर → अहंकार में डूबा` | Open | This `मद` is Sanskrit "pride", not the Arabic accounting word, so nothing needs replacing. | Remove the sense. |

## Etymology and loanword rulings (maintainer, 2026-12-22)

These override the pipeline's Kaikki tags where they differ.

| Word | Ruling | Status | Where Kaikki differs |
|---|---|---|---|
| `भाड़ा` | Indic. `भाड़े का घर` preferred over `भाटक का घर`. | Decided | agrees |
| `दूरी` | From Indic `दूर` (cognate with Persian *dūrī*): not a loanword. | Decided | tags it Persian |
| `हल्का`/`हलका` (< Sanskrit *laghu*) and `हलक़ा` (Arabic, circle) | Keep strictly apart. | Trap to Watch | — |
| `रंग` | Generally Indic (Sanskrit *raṅga*): exclude. | Decided | tags it both |
| `ताला` | Indic. `बंद` is Persian, so `तालाबंदी` is out: use `कार्य-ठहराव`/`कार्य-स्थगन` for lockout and shutdown. | Decided | — |
| `औसत`, `बिल्कुल`, `रास्ता`, `सिवा` | Borrowed: never inside a replacement. | Decided | no tag for `सिवा` |
| `बाल्टी` | Usually traced to Portuguese *balde*, not Persian. | Decided | — |
| `बदलना` | Arabic *badal* + `-ना`. `awaiting_user_ruling` before any core verb is flagged. | Open | agrees |
| `बीमा` | Commonly Persian *bīma* (a `भीम` theory also exists). `pending_manual_rbi_tax_legal` (IRDAI) instead of `आश्वासन पत्र`. | Open | agrees (Persian) |
| `अल्फ़ा` | Greek/English *Alpha*: English-in-brackets track. | Decided | tags it Arabic |
| `बंदरगाह` gender | Common usage is masculine. | Decided | tags `बंदरगाह` feminine |
| `बंदी` (captive) | Sanskrit: not caught by the `बंद` rule. | Trap to Watch | — |

## Awaiting your ruling (`awaiting_user_ruling`)

`बदलना`, `चाय`, `टी`, `कॉफ़ी`, `सेब`, `अचार`, `गिलास`, `प्याज़`, `जनवरी`, `शर्ट`, `अलमारी`, `कैंची`, `कैंडल`, `तौलिया`,
`बाल्टी`, `लिफ़्ट`, `स्टेशन`, `रडार`, `माउस`, `हज़ार`. `दिवालिया` stays `needs_review` (check IBC wording:
`दिवाला` / `शोधन-अक्षम`).

## Corpus counts

Superseded on 2026-12-25 by ruling 5 below: no private count is tracked, in any file. History is not rewritten.

## Matching rules

| Topic | Status | Notes |
|---|---|---|
| Longest match | Decided | A sense does not fire inside a sibling sense's longer phrase (`when.not_within`). The register engine cannot express this yet. |
| Blocks | Decided | A blocked neighbour stays only if a sibling flags that phrase, a counterexample shows another meaning, or `scripts/lexicon/data/block_notes.tsv` gives a reason. |

## Cross-entry pass (after `9328ec6`)
- A compound wins over a single word inside it (global longest match). The validator now fails any other collision between two entries.
- Two real conflicts were fixed with a longer phrase: `साफ़ इनकार किया` and `फ़सल बीमा कराना/कराते`.
- `धनवापसी` contains `वापसी`, so it is a source word; `प्रतिदान` is preferred.
- Spelling is `उष्ण`, not `ऊष्ण`.
- `बंदरगाह`: Kaikki tags it feminine, common usage is masculine. Treated as masculine and kept `needs_review`.
- All `बीमा` compounds use the `सुरक्षा-अनुबंध` placeholder and `gov_glossary_check: pending_manual_rbi_tax_legal`.
- Loanword scan: a `क`/`ग` swapped spelling counts only if it is itself a listed loanword.
- All live-register loanword hits have a draft entry with a loan-free suggestion.

## Engine and first dry run
- `--staging-rules` runs draft rules alone, as advice. It never fails a build and does not consult the approved register. Default behaviour is unchanged.
- Indic homographs (`जान`, `आम`, `मद` and loan words that are also Indic words) get no all-senses fallback.
- `बिना` ("without") is Indic; only `इस/उस/किस बिना पर` is flagged.
- `जबकि` is excluded, under the same ruling as `कि`.
- `जाता/जाती/जाते` are verb forms, not `ज़ात`.

## Wording rulings (maintainer, 2026-12-22)
- `बाज़ार` → `विपणि`; `हाट` only in local-market phrases. `सब्ज़ी` is Persian, so the phrase becomes `शाक का हाट`. `काला बाज़ार` → `अवैध विपणि`.
- `फंड` → `निधि`; `कंपनी` → `समवाय` (`प्रमंडल`); `बैंक` → `अधिकोष`; `एसआईपी` → `व्यवस्थित निवेश योजना`.
- `म्यूचुअल फंड` → `पारस्परिक निधि`, simpler `साझा निधि`. To flip: swap preferred and alternative on that one row.
- `ख़रीदना` → `क्रय करना`, everyday `मोल लेना`.
- `वापसी` is chosen by context; `निवेश पर वापसी` → `निवेश पर प्रतिफल`; `पर वापसी` → `पुनरागमन`.
- `वापस` is flagged only with a paired verb. `वापस लेना` → `लौटा लेना` (heavier: `प्रत्याहरित करना`).
- `बदल/बदलना` → `परिवर्तित करना` or `होना`; both are offered when the neighbours do not decide.
- `कमीज़` → `शर्ट` (exception word), replacing `अंगरखा`.
- Known exception: `कैंडल` → `मोमदीप`, although `मोम` is of Persian origin. Loan-free alternative: `सिक्थदीप`.
- Not verified against a government glossary: `समवाय`, `पारस्परिक निधि`, `स्थानक`, `राजकोष विपत्र`, `आदेश बही`.
- English terms in brackets are shown at first mention in each file only.
- Official names are listed in `staging/statutory_names.txt`; one-off names use `<!-- hindi-ok: ... -->`.

## Cleanup rulings (maintainer, 2026-12-22, after `60b0b1e`)
- Correction: `मोमदीप` is withdrawn because `मोम` is Persian. `कैंडल` → `सिक्थदीप` (`दीपक`); candlestick chart → `दीपक आरेख (Candlestick)`.
- Correction: `कमीज़` → `शर्ट` is withdrawn (Persian to bare English). `कमीज़` is parked; the live register still suggests `शर्ट`.
- `पर वापसी` → `पर लौटना`. `वापसी` for data, money taken out and capital → `निकासी`.
- `वापस` is always flagged; with no paired verb the default is `पुनः`.
- `तरलता वापस लेना` → `तरलता निकालना` (`समेटना`, `अवशोषण`); `धन वापस ले जाना` → `धन निकाल ले जाना`.
- `बदलाव` → `परिवर्तन`. `बदलना`: `ने`, `को`, `देना` or passive give `परिवर्तित करना`; `जाना` or a bare question gives `होना`; both only when nothing decides.
- For your manual check: the Hindi text of the Companies Act appears to use `कंपनी`, not `समवाय`. Not verified here.

## Autonomous run from `de73858`
- Git history is left as it is (maintainer). A leak guard now fails validation on copied guide text; it replaced four short copies.
- `स्तर पर वापसी का/की/के` → `पुनर्प्राप्ति`; a `पर वापसी` not followed by a genitive stays `पर लौटना`.
- A noun used before another noun (`बाज़ार मूल्य`) raises no agreement warning.
- `बदलना` cues added: `लगा/लगी/लगे`, `अपना/अपनी`, and a few fixed neighbour nouns. Everything else keeps two choices.
- Bare `वापस → पुनः`: no repeated verb pattern that a phrase would improve; `पुनः` is kept.
- **Promotion:** the live register's `कमीज़ → शर्ट` (Persian to bare English) must be removed or replaced then. `कमीज़` has no draft.
- Audit 11-20: `पैमाना` means a chart or measuring scale in this text, so `मापक्रम` (`मापनी`) replaces `मापदंड`, which means a criterion. `इसके बाद` and its kin were not flagged at all; now `इसके पश्चात`.
- Parked for your ruling: `बंदूक़` (no everyday pure-Hindi word; `तुपक` is Turkish) and `मुहावरा` (the school grammar term itself). `कमीज़` stays parked.
- Wave 2 batches 008-013 are drafted from queue words that the guides do not use; wording there is unreviewed.

## Rulings (maintainer, 2026-12-23)
- `Fixed Deposit` → `सावधि निक्षेप (Fixed Deposit)`; `Recurring Deposit` → `आवर्ती निक्षेप (Recurring Deposit)`. RBI and banks also use `सावधि जमा`; manual check pending.
- `कमीज़` joins `शर्ट` as a clothing exception. The live `कमीज़ → शर्ट` rule is deleted on promotion.
- `मुहावरा` → `वाग्धारा` (`रूढ़ वाक्यांश`); it is not `लोकोक्ति`.
- `बंदूक़` → `आग्नेयास्त्र` (`नालास्त्र`, `शस्त्र`), the standard Sanskrit form, confirmed after your follow-up, domain `general`, low priority.
- Familiar-word gloss: hard pure words carry the everyday Persian or Arabic word once, from `familiar_words.tsv`. The list of words is my choice; strike any you disagree with.
- Ten suggestions that were themselves Persian or Arabic had passed validation (`सुपुर्दगी`, `तख़्तपोश`, `तगादा`, `मोरचा`, `राय`, `निखालिस`, `भागीदार`, `पट्टेदार`, `भाटकदार`). Replaced and added to `loan_words.txt`.

## Accuracy pass (maintainer, 2026-12-23)
- One `(English)` gloss rule. Urdu and Persian glosses are removed; `familiar_words.tsv` is deleted.
- `बंदूक़` -> `अग्निअस्त्र (Gun)` (`आग्नेयास्त्र` alternative). `कमीज़` -> `ऊपरी वस्त्र (Shirt)`. `शर्ट` stays an exception.
- `दलाल` -> `विपणन मध्यस्थ`; `दलाल स्ट्रीट` is a protected name. `बीमा` -> `सुरक्षा-अनुबंध (Insurance)` pending IRDAI.
- `ब्रोकिंग` -> `आढ़त सेवा`; `अनक्लेम्ड` -> `अगृहीत` (GoI's `दावा रहित` contains an Arabic word).
- `फ्यूचर्स` -> `भावी अनुबंध`; `अग्रिम अनुबंध` is kept for forwards. `बॉन्ड` -> `बंधपत्र`; `ऋणपत्र` is debenture.
- `मार्जिन` -> `सुरक्षा-राशि`; `ईएमआई` -> `समान मासिक भुगतान`; `एनएवी` uses `परिसंपत्ति`; `जर्नल` -> `दैनिक बही`.
- `रिटर्न`, `प्रीमियम`, `पॉलिसी`, `बोनस` are split by context. Where no cue is present, `प्रीमियम` and `पॉलिसी`
  offer all meanings and the writer chooses.
- Bonus: `अतिरिक्त लाभांश` for investors (`अधिलाभ` can read as super-profit). For employees the draft uses
  `अतिरिक्त पारिश्रमिक`, because a salary bonus is not a dividend. That second term is Claude's choice.

## Release decisions and word rulings (maintainer, 2026-12-23)
- PR #3 (v1.9.0) stays separate; the maintainer reviews and merges it before v1.10.0 cuts over.
- v1.10.0: Wave A is `warning` only; existing register rules stay `error`. Wave A may become `error` in v1.11.0.
- `गुमशुदा` -> `खोया हुआ`; Arabic `ला-` words are on the loanword list.
- `बंदूक़` -> `आग्नेयास्त्र (Gun)`. `विपणि (Market)` at first mention. `कमीज़` -> `ऊपरी वस्त्र (Shirt)`; `शर्ट` stays.
- Approved bracket words: Lift, Candle, Station, Idiom, Common Cold, Constipation, Spectacles, Port.
- `जंग लगना` -> `किट्ट लगना (Rust)`; `कसर पूरी करना` -> `पूर्ति करना`; `तौबा करना` -> `सदैव के लिए त्याग देना`
  (all still marked for review). `ख़स्ता` fires only on condition and building phrases.
- `बाल्टी` -> `डोल` (`द्रोणी`).
- Ruling: `गैर-बैंकिंग` stays as written; no replacement. At cutover the register's pending warning must become a
  `keep_as_is` entry, not just be deleted, or the bare `गैर` rule would flag the word.
- `बाज़ार` reviewed by the maintainer: review marks cleared on all its senses (`विपणि (Market)` and its phrases).

## Maintainer review of `approvals.tsv` (2026-12-23)
- Indic exclusions, removed from the drafts: `प्रवृत्ति`, `पूर्णतः` (pure Sanskrit; `सफ़ाया करना -> पूर्णतः हटाना` keeps it).
- Sanskrit `तेज` (radiance) is guarded by `सूर्य का`, `मुख का`, `चेहरे पर` and similar.
- Wording changes from the maintainer's list are applied in `authoring/`. `लत` left out of `नशा` (the loanword check
  cannot confirm it). `मुक़दमों -> वाद-प्रकरणों`, because plain `वादों` is also the plural of `वादा`.
- `गुज़र` is flagged only as `गुज़र-बसर`; `बतौर` only in listed phrases, so the word order comes out right.
- Merged spellings: the 11 listed pairs, plus `कदर/क़द्र`, `किस्त/किश्त`, `ख़र्च/ख़र्चा`, `ख़याल/ख्याल`, `आईना/आइना`,
  `लम्हा/लमहा`, `अल्गोरिदम/ऐल्गोरिदम`, `मोहर/मुहर`, `मुल्ज़िम/मुलज़िम`, `रोशनी/रौशनी`. `नक़द/नक़दी` and `जल्दी/जल्द`
  are different words.
- New validator checks: postposition added by a replacement, duplicate source in one entry, near-duplicate lemmas.

## Maintainer rulings before the 1.10.0 pull request (2026-12-24)
- `पसंद करना -> अच्छा मानना` (`सराहना`, `प्रिय मानना`); `वरीयता देना`/`चुनना` only after `बजाय`, `अपेक्षा`, `तुलना`.
- `नौबत -> ऐसी अवस्था` (`दुर्दशा`).
- `इत्मीनान -> आश्वस्ति` (`निश्चिंतता`), with `इत्मीनान हुआ -> आश्वस्ति हुई`; `इत्मीनान से -> धैर्यपूर्वक`.
- `जारी करना` keeps offering both choices when there is no clue.

## Design review rulings (2026-12-25)

### The seven questions from the design review (all closed, 2026-12-25)
| # | Question | Status | Ruling |
|---|---|---|---|
| 1 | FYF policy only, or a general tool with profiles? | Decided | General architecture with profiles. `profiles/pure.json` is the default and holds FYF's strict pure-Hindi policy. Word facts, policy and engine are strictly separate. |
| 2 | May unreviewed words be warnings during the move? | Decided | Yes. Converted words stay `warning` on `v2` until a person has checked their gender and senses. Review order is by hit count (counts stay private). `v1` keeps its behaviour. |
| 3 | Who reviews the Hindi, and may a word be approved without review? | Decided | The maintainer is the sole editorial approver, working from compact review sheets. No entry becomes `approved` or `error` without that sign-off. |
| 4 | Should other repositories drop their own register copies? | Decided | Yes, in Stage 5, one repository at a time. `fyf-nifty-ui` and `FYF-guides` each get a baseline file first. The video pipeline is checked against the generated compatibility register before it switches. |
| 5 | May private-repository material enter this public repository? | Decided | Never: no paths, prose or counts. Files that held counts are stripped; git history is not rewritten. |
| 6 | CSTT term strings in public files | Decided | Copyrighted term strings stay out of tracked files. Match flags and CSTT match counts only. |
| 7 | Pull request #5 | Decided | Closed without merging. Its useful finance terms enter the v2 data later, through review. |

### Rulings after stage 1 (2026-12-25)
- `चाँद` and `महँगा` are Indic (tadbhav) and stay `off` in `profiles/pure.json`.
- Readable front matter fields (`title`, `linkTitle`, `subtitle`, `summary`, `description`) are checked; every other key
  is skipped. The three golden cases that expected `title` to be skipped were changed with this ruling.
- English plurals in Hindi script (`फंड्स`) are listed as `variants` and are flagged like the word itself.

### Rulings before Stage 3 (2026-12-25)
- `परंतु`, `अपितु`, `संज्ञानात्मक`, `विवेकपूर्ण` are pure Hindi: confirmed `off` in `profiles/pure.json` (Indic).
- `स्टॉक` / `स्टॉक्स`: `warning`, never `error` (two senses, SEBI glossary check pending). Shares: `अंश` / `अंश-पत्र`;
  goods held: `भंडार`. `स्टॉक मार्केट` -> `अंश विपणि (Stock Market)` as a longer match.
- `वापसी` (Persian, `वापस`): `warning`. Investment return: `प्रतिफल`; withdrawal: `आहरण` / `निकासी`; refund:
  `प्रतिदाय`; coming back: `लौटना` / `प्रत्यावर्तन`. A market recovery keeps the earlier `पुनर्प्राप्ति`.
- `बिल्कुल` -> `पूर्णतः` (`पूर्ण रूप से` as alternative).
- The other nine register-and-draft conflicts keep the v2 choice: `चूँकि` -> `यतः`, `बर्बादी` -> `विनाश`, `गोदाम` ->
  `भंडार-गृह`, `ईमानदारी` -> `सत्यनिष्ठा`, `बीमार` -> `अस्वस्थ`, `मगर` -> `किंतु`, `इरादा` -> `आशय`, `ज़रा` -> `तनिक`,
  `क़ब्ज़ा` -> `आधिपत्य`.

### v2.0 architecture (Decided)
- Data is JSON, with no new dependencies. No YAML.
- Facts live in `data/entries/`; policy (levels) lives in `profiles/pure.json`. `--explain` says why a word got its level.
- A hard validator cap: a word with several senses, or an Indic homograph, can never be an error.
- Lean paradigms that describe word forms only, plus `singular_only` and `forms_override`.
- Gender is stored on the lemma; part of speech on each sense.
- `strict_nukta` per entry; safe folding of half-nasals and chandrabindu.
- Match precedence: protected name, then longest active entry, then leftmost. A test covers a disabled entry masking a shorter one.
- English-term glosses and rare-Hindi glosses are separate rules. Neither suppresses a finding after the first mention.
- `FYF-guides` gets a baseline in Stage 5.
- A frozen golden test set (must flag, must not flag) is agreed before building, and differences are reviewed before release.
