# Promotion preview (nothing promoted)

## Plan

| wave | what | entries | guide hits |
|---|---|---:|---:|
| A | Safe pure-Hindi rules, with the live-register loanword fixes | 719 | 1163 |
| B | Warning first: gender or form changes, or 100+ guide hits | 382 | 7679 |
| C | Bracketed-English finance and technical terms | 237 | 843 |

Deferred, outside all waves: 121 rare or literary entries with no guide hit.

## Readiness by wave

| wave | guide hits | share | entries with hits | need context conditions | needs review | gov check |
|---|---:|---:|---:|---:|---:|---:|
| A | 1163 | 12% | 117 | 211 | 88 | 0 |
| B | 7679 | 79% | 126 | 182 | 125 | 27 |
| C | 843 | 9% | 84 | 70 | 80 | 43 |

## Blockers before Wave A

1. No entry is `approved`; all are `draft`. Approval is the maintainer's call.
2. `promote_approved.py` only prints a dry run. It has no write mode yet.
3. The live register is a flat word map. It cannot express context conditions, several senses, or the familiar word in brackets.
4. So the part of Wave A that fits the live register today is 463 entries (186 guide hits): one sense, no condition, no review flag, no government check.
5. Government-glossary items stay `pending_manual_rbi_tax_legal` until checked by hand.

Most-hit entries in wave B: बदल, फंड, बाज़ार, कंपनी, औसत, बैंक, वापसी, शेयर, बाद, बदलाव, ख़रीदना, तरह, इक्विटी, बनाम, बंद.

## Live-register loanword suggestions

The audit lists 18; 16 have a draft under the same source word. Without a draft: Fixed Deposit, Recurring Deposit. The rest is handled by the update and deletion lines below (including `कमीज़ → शर्ट`).

| live source | live suggestion | draft |
|---|---|---|
| Fixed Deposit | फिक्स्ड डिपॉजिट | no |
| Recurring Deposit | रेकरिंग डिपॉजिट | no |
| बिल्कुल | पूरी तरह | yes |
| चश्मा | ऐनक | yes |
| रोज़मर्रा | रोज़ की | yes |
| तब्दील | बदल | yes |
| अक़लमंदी | समझदारी | yes |
| कदर | इस हद तक | yes |
| कमीज़ | शर्ट | yes |
| कैद | बंद | yes |
| फुर्सत | खाली समय | yes |
| बदतर | और खराब | yes |
| ख़ामी | कमी | yes |
| बावजूद | के होते हुए भी / के बाद भी | yes |
| संज्ञानात्मक | मन की (उलझन / आदत) | yes |
| विवेकपूर्ण | समझदारी भरा | yes |
| प्रवृत्ति | आदत / झुकाव | yes |
| पूर्णतः | पूरी तरह | yes |

Live rules in the register: 535 in `urdu_to_hindi`.

## Guide dry run (160 files, counts only)

| measure | `8054493` | now |
|---|---:|---:|
| findings | 8,823 | 8,821 |
| per 100 lines | 60.1 | 60.1 |
| runtime | about 0.9s | 1.12s |
| agreement warnings | 510 | 503 |
| two-choice बदलना | 142 | 142 |
| doubled words | not measured | 0 |

## `promote_approved.py` dry run

```
- delete urdu_to_hindi कमीज़ -> शर्ट: a Persian word must not become a bare English one; the draft offers ऊपरी वस्त्र (Shirt)
~ update urdu_to_hindi Fixed Deposit: फिक्स्ड डिपॉजिट -> सावधि निक्षेप (Fixed Deposit)
~ update urdu_to_hindi Recurring Deposit: रेकरिंग डिपॉजिट -> आवर्ती निक्षेप (Recurring Deposit)
0 approved entrie(s), 0 conflict(s). Dry run: nothing was written.
```
