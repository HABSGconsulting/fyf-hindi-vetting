# Editorial policy (सरल, स्पष्ट एवं शुद्ध हिंदी)

This policy is settled. Audience: Hindi-medium readers and students in Uttar Pradesh, Bihar and Uttarakhand.

## Rules

1. **Strict pure Hindi.** Follow the Government of India pure-Hindi standard in all prose, including accounting,
   taxation and finance.
2. **Simple before stiff.** Where several pure-Hindi words exist, the simplest and clearest is `preferred`; heavier
   tatsam words are `alternatives`. Never replace one Urdu, Persian or Arabic loanword with another.
3. **No permanent Urdu, Persian or Arabic exemptions.** Everyday words (कम, आम, सामान, किराया, बाज़ार, नक़द, शहर,
   सरकार, आवाज़, नौकरी, दुकान, माल, रोज़, आदमी, तेज़ी, किताब, क़लम, कर्ज़, दराज, रुख़, फौरन, ख़राब, नाज़ुक, ग़लत, घटिया,
   बाज़ी, ज़िम्मेदारी, ख़रीदार) and गैर- compounds are all in scope for replacement.
4. **Pure Hindi with English in brackets** for technical, finance, accounting and taxation terms:
   प्रतिफल (Return), लाभांश (Dividend), लेखांकन (Accounting), कराधान (Taxation), शुद्ध परिसंपत्ति मूल्य (NAV),
   व्यय अनुपात (Expense Ratio), व्यवस्थित निवेश योजना (SIP), व्यवस्थित निकासी योजना (SWP).
   Bare English or transliterated English (रिटर्न, SIP) will be flagged once the bracket-aware matcher ships in v1.10.
5. **Indic words stay classified as Indic.** Do not put Sanskrit or tadbhav words in `urdu_to_hindi`. Flag them only
   under a readability check, if ever needed.
6. **Staged rollout.** `keep_as_is` stays intact during the v1.9.0 regression fix only. It is not a permanent
   exemption; the audit below is the migration list. Newly flagged words may ship as `warn` first.

## Familiar word in brackets (maintainer ruling, 2026-12-23)

Pure Hindi is still the goal, but some pure words are too hard or too old-fashioned for ordinary readers.
Such a word carries the everyday Persian or Arabic word used in India, in brackets, at its first mention on a
page: `आग्नेयास्त्र (बंदूक़)`, `वाग्धारा (मुहावरा)`. After that the pure word stands alone.

- Only the words listed in `staging/familiar_words.tsv` carry a gloss. Prefer a simpler pure word over adding one.
- The gloss is never part of `preferred` or `alternatives`, which stay free of loanwords.
- A suggestion that already shows an English term in brackets gets no second bracket.
- The checker does not flag a listed everyday word when it stands in brackets right after its pure word.
- The drafts apply this today. The live register cannot express it yet.

## Documented exceptions (maintainer ruling, 2026-12-22)

These override rule 3. They are not flagged and may appear in a suggestion. The list the tools read is
`scripts/lexicon/data/exceptions.txt`; removing a word there ends its exception.

| Word | Why it stays | Stricter option |
|---|---|---|
| जनवरी | Gregorian month name used by GoI and NCERT | none set |
| हज़ार | standard GoI and RBI number word | सहस्र (formal) |
| चाय, कॉफ़ी, सेब, प्याज़, अचार | everyday food words | none set |
| अलमारी, शर्ट, कमीज़ | everyday household and clothing words; अंगरखा is not a shirt | none set |
| रडार, माउस | technical names, written रडार (Radar), माउस (Mouse) where the English term is meant | none set |

कमीज़ is neither flagged nor replaced. The live register's कमीज़ → शर्ट rule is to be deleted on promotion.

## Open items for v1.10

- **गैर- compounds.** No preserve rule exists. Settled compounds have their own rules; गैर-बैंकिंग is a warning;
  any other compound still flags bare गैर with a suggestion (पराए) that does not work as a prefix. Align with official Government of India Hindi terminology, and treat an exact
  statutory Act or regulator title quoted verbatim separately from ordinary prose.
- **दराज.** The old suggestions were removed (घर्रा was wrong, दराज़ changed nothing). It is not allowed; it needs a
  pure-Hindi equivalent.
- **ख़राब:** बुरा now; add दोषपूर्ण for defective items or data.
- **नाज़ुक:** संवेदनशील now; add कोमल for delicate objects.
- **English terms:** SIP and SWP were no-op entries and were removed. Handle them, and all English finance terms,
  in the bracket-aware rule.
- **Suggestions that still contain loanwords** (inherited from v1.8.0): और खराब, कमी, खाली समय, रोज़ की, बंद, ऐनक,
  आदत / झुकाव, मन की (उलझन / आदत), पूरी तरह, इस हद तक, समझदारी, शर्ट, फिक्स्ड डिपॉजिट, रेकरिंग डिपॉजिट.
- **Indic words to move out of `urdu_to_hindi` (verify first):** चाँद, हौले, घटिया, खोट, गोदाम. घटिया is also listed
  under rule 3, so it needs a decision.
- **Known gaps:** feminine -ी plurals (गलतियों) are not matched; माحول is mistyped with an Arabic letter.

## v1.10 direction (plan only, not built)

- Multi-sense rules with inflection paradigms (कम, आम, सामान, किराया, तेज़ी, ख़राब and others), including a one-token
  gap (कम नहीं हुआ, कम ही करते).
- Bracket-aware English rule: allow हिन्दी शब्द (English); flag bare or transliterated English with no Hindi term.
- Move `context_choice_rules` out of the matcher.
- GitHub Actions pipeline with a separate data repository.
- Terminology sources, Government of India first: CSTT (वैज्ञानिक तथा तकनीकी शब्दावली आयोग), Department of Official
  Language (राजभाषा विभाग) finance, accounting and taxation glossaries, and Central Hindi Directorate
  (केंद्रीय हिंदी निदेशालय). Wiktionary/Kaikki etymology is for detecting loanwords and confirming Indic origin.
- Before ingesting anything, verify format, availability and licence. Keep restricted datasets out of the
  MIT-licensed register and private consumer-repository prose out of public data repositories. Hindi WordNet stays
  parked until IIT Bombay licensing is verified.
- Check live API documentation and pricing before choosing any model for drafting.

## Audit of `keep_as_is` (v1.10 migration queue)

430 entries. The grouping is an editorial first pass, not checked against an etymological dictionary.

| Group | Entries |
|---|---|
| Urdu / Persian / Arabic / Turkic | 41 |
| Mixed (Indic word joined to a loanword) | 12 |
| English (Latin or Devanagari) | 342 |
| Origin unsure: check a dictionary first | 10 |
| Proper names | 5 |
| Pure Hindi / Indic | 20 |

### Urdu / Persian / Arabic / Turkic

| # | Entry | Pure-Hindi replacement (v1.10) |
|---|---|---|
| 1 | अफ़वाह |  |
| 2 | आदत |  |
| 3 | आराम |  |
| 4 | आवाज़ |  |
| 5 | औसत |  |
| 6 | कानूनी |  |
| 7 | किराया |  |
| 8 | किश्त |  |
| 9 | किस्त |  |
| 10 | कुर्सी |  |
| 11 | ख़रीद |  |
| 12 | ख़रीदना |  |
| 13 | ख़ाली |  |
| 14 | गिरवी |  |
| 15 | जमा |  |
| 16 | ज़ब्त |  |
| 17 | दस्तावेज़ |  |
| 18 | नक़द |  |
| 19 | नशा |  |
| 20 | नीयत |  |
| 21 | नौकरी |  |
| 22 | पेशेवर |  |
| 23 | बजाय |  |
| 24 | बनाम |  |
| 25 | बहाना |  |
| 26 | बाज़ार |  |
| 27 | बीमा |  |
| 28 | लिफाफा |  |
| 29 | शतरंज |  |
| 30 | शर्त |  |
| 31 | शहर |  |
| 32 | शामिल |  |
| 33 | शिकंजा |  |
| 34 | शिकार |  |
| 35 | शोर |  |
| 36 | संगमरमर |  |
| 37 | सफ़ाई |  |
| 38 | सरकार |  |
| 39 | सलाहकार |  |
| 40 | सौदा |  |
| 41 | सौदेबाज़ी |  |

### Mixed (Indic word joined to a loanword)

| # | Entry | Pure-Hindi replacement (v1.10) |
|---|---|---|
| 42 | कारोबारी दिन |  |
| 43 | जबकि |  |
| 44 | नकदी-प्रवाह |  |
| 45 | बाजार व्यापकता |  |
| 46 | मुनाफ़ावसूली |  |
| 47 | लालफीताशाही |  |
| 48 | सट्टेबाज़ |  |
| 49 | सट्टेबाज़ी |  |
| 50 | सरल चलता औसत |  |
| 51 | हिस्सेदार |  |
| 52 | हिस्सेदारी |  |
| 53 | शेयरधारक |  |

### English (Latin or Devanagari)

| # | Entry | Pure-Hindi replacement (v1.10) |
|---|---|---|
| 54 | OTM |  |
| 55 | अंडरलाइंग |  |
| 56 | अकाउंटेंट |  |
| 57 | अनइंस्टॉल |  |
| 58 | अनक्लेम्ड |  |
| 59 | अनफ़िल्टर्ड |  |
| 60 | अनबॉक्सिंग |  |
| 61 | अनसब्सक्राइब |  |
| 62 | अनसिक्योर्ड |  |
| 63 | अपडेट |  |
| 64 | अलर्ट |  |
| 65 | अल्गोरिदम |  |
| 66 | आईपीओ |  |
| 67 | आर्काइव |  |
| 68 | आर्किटेक्चर |  |
| 69 | आर्डर |  |
| 70 | आर्बिट्रेज |  |
| 71 | इंजीनियर |  |
| 72 | इंटरनेट |  |
| 73 | इंटरफ़ेस |  |
| 74 | इंटरव्यू |  |
| 75 | इंटरेस्ट |  |
| 76 | इंट्राडे |  |
| 77 | इंडिकेटर |  |
| 78 | इंडेक्स |  |
| 79 | इंसुला |  |
| 80 | इंसेंटिव |  |
| 81 | इकोनॉमिक्स |  |
| 82 | इक्विटी |  |
| 83 | इनपुट |  |
| 84 | इन्स्टॉल |  |
| 85 | इन्स्ट्रूमेंट |  |
| 86 | इमोजी |  |
| 87 | इम्प्लाइड |  |
| 88 | इलिक्विडिटी |  |
| 89 | इल्यूजन |  |
| 90 | इवेंट |  |
| 91 | इश्यू |  |
| 92 | ईएमआई |  |
| 93 | ईमेल |  |
| 94 | एंट्री |  |
| 95 | एंसिलरी |  |
| 96 | एक्जीक्यूट |  |
| 97 | एक्सचेंज |  |
| 98 | एक्सपायरी |  |
| 99 | एनएवी |  |
| 100 | एलोकेशन |  |
| 101 | एसआईपी |  |
| 102 | एस्टीमेट |  |
| 103 | ऐप |  |
| 104 | ऐल्गोरिदम |  |
| 105 | ऑक्सीजन |  |
| 106 | ऑटो |  |
| 107 | ऑटो-पायलट |  |
| 108 | ऑडिट |  |
| 109 | ऑनलाइन |  |
| 110 | ऑपरेटर |  |
| 111 | ऑपरेटिंग |  |
| 112 | ऑप्शन |  |
| 113 | ऑफ़लाइन |  |
| 114 | ओपन इंटरेस्ट |  |
| 115 | कंपनी |  |
| 116 | कमीशन |  |
| 117 | कमेटियाँ |  |
| 118 | कम्पेरिजन |  |
| 119 | करेक्शन |  |
| 120 | कसीनो |  |
| 121 | कस्टम |  |
| 122 | कस्टमाइज़ेशन |  |
| 123 | कस्टमाइज़्ड |  |
| 124 | काउंटर |  |
| 125 | कीबोर्ड |  |
| 126 | केस |  |
| 127 | केस स्टडी |  |
| 128 | कैंडल |  |
| 129 | कैंडलस्टिक |  |
| 130 | कैपिटुलेशन |  |
| 131 | कैफ़े |  |
| 132 | कॉकपिट |  |
| 133 | कॉन्टैक्ट |  |
| 134 | कॉफ़ी |  |
| 135 | कॉर्टिसोल |  |
| 136 | कॉल |  |
| 137 | कॉल ऑप्शन |  |
| 138 | कॉलम |  |
| 139 | क्रेडिट स्कोर |  |
| 140 | क्रैश |  |
| 141 | क्लिक |  |
| 142 | गारंटी |  |
| 143 | गारंटीड |  |
| 144 | गार्डन |  |
| 145 | गियर |  |
| 146 | गुड्स |  |
| 147 | गेंस |  |
| 148 | गेट्स |  |
| 149 | गेन |  |
| 150 | गेम |  |
| 151 | गैप |  |
| 152 | गोल्ड |  |
| 153 | ग्राफ़िक्स |  |
| 154 | ग्रुप |  |
| 155 | ग्रेजुएशन |  |
| 156 | ग्रेवी |  |
| 157 | ग्रोथ |  |
| 158 | ग्लिच |  |
| 159 | चार्ज |  |
| 160 | चार्ट |  |
| 161 | चार्ट्स |  |
| 162 | चेकलिस्ट |  |
| 163 | जर्नल |  |
| 164 | ज़ीएमपी |  |
| 165 | ज़ोन |  |
| 166 | टर्म |  |
| 167 | टर्म इंश्योरेंस |  |
| 168 | टाइमर |  |
| 169 | टाइमिंग |  |
| 170 | टिकर |  |
| 171 | टिप |  |
| 172 | टी |  |
| 173 | टेक्सटाइल |  |
| 174 | टेक्स्ट |  |
| 175 | टेम्प्लेट |  |
| 176 | टेलीविज़न |  |
| 177 | टेस्ट |  |
| 178 | टैक्स-हार्वेस्टिंग |  |
| 179 | टैब |  |
| 180 | ट्रांसफर |  |
| 181 | ट्रिगर |  |
| 182 | ट्रिप |  |
| 183 | ट्रेडर |  |
| 184 | ट्रेडर्स |  |
| 185 | ट्रैफिक |  |
| 186 | डंप |  |
| 187 | डाइनिंग |  |
| 188 | डायनामिक |  |
| 189 | डायरी |  |
| 190 | डिजिटल |  |
| 191 | डिटॉक्स |  |
| 192 | डिलीवरी |  |
| 193 | डिस्पोज़िशन |  |
| 194 | डीकपलिंग |  |
| 195 | डीमैट |  |
| 196 | डेटा |  |
| 197 | डेरिवेटिव |  |
| 198 | डेली |  |
| 199 | डेस्क |  |
| 200 | ड्यूटी |  |
| 201 | ड्राफ्ट |  |
| 202 | थीमैटिक |  |
| 203 | थ्रेड्स |  |
| 204 | नोटबुक |  |
| 205 | नोटिफिकेशन |  |
| 206 | परफेक्ट |  |
| 207 | पवेलियन |  |
| 208 | पाइपलाइन |  |
| 209 | पार्टी |  |
| 210 | पावर |  |
| 211 | पासबुक |  |
| 212 | पासवर्ड |  |
| 213 | पी/ई रेश्यो |  |
| 214 | पुट ऑप्शन |  |
| 215 | पेनी स्टॉक |  |
| 216 | पेपर |  |
| 217 | पॉकेट |  |
| 218 | पॉज़ |  |
| 219 | पॉलिसी |  |
| 220 | पोजीशन |  |
| 221 | पोर्टफोलियो |  |
| 222 | पोस्टपार्टम |  |
| 223 | प्रमोटर |  |
| 224 | प्री |  |
| 225 | प्रीमियम |  |
| 226 | प्रेजेंटेशन |  |
| 227 | प्लेटफॉर्म |  |
| 228 | फंड |  |
| 229 | फ़िल्टर |  |
| 230 | फ़ोन |  |
| 231 | फ़्रीक्वेंसी |  |
| 232 | फाइलिंग |  |
| 233 | फार्मा |  |
| 234 | फिक्स्ड |  |
| 235 | फिक्स्ड डिपॉजिट |  |
| 236 | फीडबैक |  |
| 237 | फीलिंग |  |
| 238 | फेडरल |  |
| 239 | फॉर्मूला |  |
| 240 | फ्यूचर्स |  |
| 241 | फ्री |  |
| 242 | फ्लैश |  |
| 243 | फ्लो |  |
| 244 | बजट |  |
| 245 | बटन |  |
| 246 | बफ़र |  |
| 247 | बफ़े |  |
| 248 | बल्कहेड्स |  |
| 249 | बाइनरी |  |
| 250 | बाउंड्री |  |
| 251 | बायोमेट्रिक |  |
| 252 | बास्केट |  |
| 253 | बुक |  |
| 254 | बेस |  |
| 255 | बैंक |  |
| 256 | बैरियर |  |
| 257 | बैलेंस शीट |  |
| 258 | बॉटलनेक |  |
| 259 | बॉन्ड |  |
| 260 | बोनस |  |
| 261 | ब्रेक |  |
| 262 | ब्रेकआउट |  |
| 263 | ब्रोकर |  |
| 264 | ब्रोकिंग |  |
| 265 | ब्लू-चिप |  |
| 266 | ब्लैंक-स्लेट |  |
| 267 | मर्चेंट |  |
| 268 | मर्चेंडाइज |  |
| 269 | मल्टीबैगर्स |  |
| 270 | मशीन |  |
| 271 | माउस |  |
| 272 | मायोपिक |  |
| 273 | मार्केटिंग |  |
| 274 | मार्जिन |  |
| 275 | मार्जिन कॉल |  |
| 276 | मास्क |  |
| 277 | मास्टर्स |  |
| 278 | मैकेनिक |  |
| 279 | मैक्रो |  |
| 280 | मैनुअल |  |
| 281 | मैनेजमेंट |  |
| 282 | मैनेजर |  |
| 283 | मैन्युफैक्चरिंग |  |
| 284 | मैप |  |
| 285 | मैरिज |  |
| 286 | मैसेज |  |
| 287 | मॉडल्स |  |
| 288 | मॉर्टम |  |
| 289 | म्यूचुअल |  |
| 290 | म्यूचुअल फंड |  |
| 291 | म्यूच्यूअल |  |
| 292 | यूनिट्स |  |
| 293 | रडार |  |
| 294 | रिकवरी |  |
| 295 | रिकॉर्ड |  |
| 296 | रिजल्टिंग |  |
| 297 | रिटर्न |  |
| 298 | रियल |  |
| 299 | रीटेस्ट |  |
| 300 | रीडिंग |  |
| 301 | रीसेट |  |
| 302 | रूम |  |
| 303 | रूले |  |
| 304 | रेगुलेशन |  |
| 305 | रेजिस्टेंस |  |
| 306 | रेश्यो |  |
| 307 | रेसिपी |  |
| 308 | रैंडम |  |
| 309 | रैली |  |
| 310 | रैशनल |  |
| 311 | लग्ज़री |  |
| 312 | लाइन |  |
| 313 | लाइव |  |
| 314 | लाइसेंस |  |
| 315 | लार्ज |  |
| 316 | लार्जकैप |  |
| 317 | लिंक |  |
| 318 | लिफ्ट |  |
| 319 | लिवर |  |
| 320 | लिविंग |  |
| 321 | लिस्ट |  |
| 322 | लिस्टिंग |  |
| 323 | लीग |  |
| 324 | लीवरेज |  |
| 325 | लेजर |  |
| 326 | लैपटॉप |  |
| 327 | लॉक |  |
| 328 | लॉक-इन |  |
| 329 | लॉकआउट |  |
| 330 | लोन |  |
| 331 | वाई-फाई |  |
| 332 | विंडो |  |
| 333 | वीडियो |  |
| 334 | वेबसाइट |  |
| 335 | वैरिएंस |  |
| 336 | वॉटरटाइट |  |
| 337 | वॉल्यूम |  |
| 338 | व्यू |  |
| 339 | व्हाइटबोर्ड |  |
| 340 | शटडाउन |  |
| 341 | शर्ट |  |
| 342 | शेड्यूल |  |
| 343 | शेप |  |
| 344 | शेयर |  |
| 345 | शेयरहोल्डिंग |  |
| 346 | शेल्फ |  |
| 347 | शॉट |  |
| 348 | शॉर्ट सेलिंग |  |
| 349 | शॉर्टकट |  |
| 350 | शॉर्टफॉल |  |
| 351 | शोरूम |  |
| 352 | सपोर्ट |  |
| 353 | सबमिट |  |
| 354 | सर्किट |  |
| 355 | सर्किट ब्रेकर |  |
| 356 | सर्कुलर |  |
| 357 | सर्जरी |  |
| 358 | सर्वर |  |
| 359 | साइज़िंग |  |
| 360 | सिस्टम |  |
| 361 | सिस्टमैटिक |  |
| 362 | सील |  |
| 363 | सेंटर |  |
| 364 | सेक्टर |  |
| 365 | सेटअप |  |
| 366 | सोशल मीडिया |  |
| 367 | स्कूल |  |
| 368 | स्केल |  |
| 369 | स्क्रीन |  |
| 370 | स्क्रीनशॉट |  |
| 371 | स्क्रॉल |  |
| 372 | स्टीयरिंग |  |
| 373 | स्टेटस |  |
| 374 | स्टेशन |  |
| 375 | स्टॉप-लॉस |  |
| 376 | स्टॉपलॉस |  |
| 377 | स्ट्राइक |  |
| 378 | स्ट्राइक प्राइस |  |
| 379 | स्प्रेडशीट |  |
| 380 | स्मार्टफोन |  |
| 381 | स्मॉल |  |
| 382 | स्मॉलकैप |  |
| 383 | स्लिपेज |  |
| 384 | स्लेट |  |
| 385 | स्वाइप |  |
| 386 | हाइड |  |
| 387 | हेज |  |
| 388 | हेजिंग |  |
| 389 | हेडलाइन |  |
| 390 | हेरिंग |  |
| 391 | हैंडल |  |
| 392 | हॉट |  |
| 393 | हॉल |  |
| 394 | होल्ड |  |
| 395 | होल्डिंग |  |

### Origin unsure: check a dictionary first

| # | Entry | Pure-Hindi replacement (v1.10) |
|---|---|---|
| 396 | किराना |  |
| 397 | तिजोरी |  |
| 398 | दिवालिया |  |
| 399 | बही-खाता |  |
| 400 | बहीखाता |  |
| 401 | बारात |  |
| 402 | मलबा |  |
| 403 | रूपी |  |
| 404 | सहारा |  |
| 405 | साख |  |

### Proper names

| # | Entry | Pure-Hindi replacement (v1.10) |
|---|---|---|
| 406 | टेलीग्राम | - |
| 407 | नोबेल | - |
| 408 | पायथन | - |
| 409 | यूट्यूब | - |
| 410 | वॉट्सऐप | - |

### Pure Hindi / Indic

| # | Entry | Pure-Hindi replacement (v1.10) |
|---|---|---|
| 411 | अंधाधुंध | - |
| 412 | अवसर | - |
| 413 | अवसर लागत | - |
| 414 | गूंज कक्ष | - |
| 415 | चक्रवृद्धि वार्षिक वृद्धि दर | - |
| 416 | जोखिम-प्रतिफल अनुपात | - |
| 417 | दाम | - |
| 418 | दिन के भीतर विस्तार | - |
| 419 | नामांकन | - |
| 420 | परिचालन लागत | - |
| 421 | पुराना | - |
| 422 | बंद-से-बंद | - |
| 423 | मानक विचलन | - |
| 424 | लगाएं | - |
| 425 | वहन लागत | - |
| 426 | विश्राम खंड | - |
| 427 | विस्तारित आंतरिक प्रतिफल दर | - |
| 428 | सर्वकालिक उच्च | - |
| 429 | सस्ता | - |
| 430 | सुधार | - |
