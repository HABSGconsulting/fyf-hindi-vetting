# Promotion preview (nothing promoted)

## Plan

| wave | what | entries | guide hits |
|---|---|---:|---:|
| A | Safe pure-Hindi rules, with the live-register loanword fixes | 814 | 1168 |
| B | Warning first: gender or form changes, or 100+ guide hits | 407 | 7636 |
| C | Bracketed-English finance and technical terms | 233 | 857 |

Most-hit entries in wave B: बदल, फंड, बाज़ार, कंपनी, औसत, बैंक, वापसी, शेयर, बाद, बदलाव, ख़रीदना, तरह, इक्विटी, बनाम, बंद.

## Live-register loanword suggestions

The audit lists 18; 15 have a draft under the same source word. Without a draft: Fixed Deposit, Recurring Deposit, कमीज़. These need a ruling or a hand edit; `कमीज़ → शर्ट` must not survive.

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
| कमीज़ | शर्ट | no |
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

| measure | `de73858` | now |
|---|---:|---:|
| findings | 8,696 | 8,823 |
| per 100 lines | 59.3 | 60.1 |
| runtime | about 0.9s | 0.83s |
| agreement warnings | 525 | 510 |
| two-choice बदलना | 170 | 142 |

## `promote_approved.py` dry run

```
! live register कमीज़ -> शर्ट: replaces a Persian loanword with bare English; remove or replace before promoting
0 approved entrie(s), 0 conflict(s). Dry run: nothing was written.
```
