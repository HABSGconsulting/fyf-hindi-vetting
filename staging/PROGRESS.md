# v1.10 lexicon progress

All entries are drafts written by Claude under EDITORIAL_POLICY.md. **Not human-reviewed.** Etymology is not
dictionary-verified (Kaikki was blocked). The validator checks structure, cycles, examples and known loanwords;
it cannot judge whether a suggestion reads well. Its loanword lists are partial and hand-made
(`scripts/lexicon/data/`), so a pass does not prove a suggestion is pure Hindi.

## Notes
- घटिया is treated as Indic (editorial judgement): no replacement rule.
- Unsure keep_as_is items treated as Indic (unverified): किराना, दिवालिया, बही-खाता, बहीखाता, बारात, रूपी, सहारा, साख.
- तिजोरी and मलबा are drafted but their origin is unresolved.
- `needs_review: true` marks coinages or weak equivalents to check first.

## Batches
| Batch | Entries | Validator |
|---|---:|---|
| batch_001_existing_fixes_and_keep_as_is | 72 | pass |
| batch_002_ambiguous_and_prefixes | 35 | pass |
| batch_003 | 28 | pass |
| batch_004 | 30 | pass |

### batch_001 words
Fixed Deposit, Recurring Deposit, बिल्कुल, चश्मा, रोज़मर्रा, अक़लमंदी, कदर, कमीज़, कैद, फुर्सत, बदतर, ख़ामी, बावजूद, संज्ञानात्मक, विवेकपूर्ण, प्रवृत्ति, पूर्णतः, तिजोरी, मलबा, अफ़वाह, आदत, आराम, आवाज़, औसत, कानूनी, किराया, किश्त, किस्त, कुर्सी, ख़रीद, ख़रीदना, ख़ाली, गिरवी, जमा, ज़ब्त, दस्तावेज़, नक़द, नशा, नीयत, नौकरी, पेशेवर, बजाय, बनाम, बहाना, बाज़ार, बीमा, लिफाफा, शतरंज, शर्त, शहर, शामिल, शिकंजा, शिकार, शोर, संगमरमर, सफ़ाई, सरकार, सलाहकार, सौदा, सौदेबाज़ी, कारोबारी दिन, जबकि, नकदी-प्रवाह, बाजार व्यापकता, मुनाफ़ावसूली, लालफीताशाही, सट्टेबाज़, सट्टेबाज़ी, सरल चलता औसत, हिस्सेदार, हिस्सेदारी, शेयरधारक

### batch_002_ambiguous_and_prefixes: 35 entries, 55 senses, 5 need review
कम, आम, सामान, माल, दुकान, आदमी, रोज़, तेज़ी, ख़राब, नाज़ुक, ग़लत, बाज़ी, ज़िम्मेदारी, ख़रीदार, क़लम, रुख़, फौरन, दराज, गैर-सरकारी, गैर-कानूनी, गैर-निष्पादित, गैर-बैंकिंग, गैर-ज़रूरी, बेरोज़गार, बेकार, बेईमान, नासमझ, नाकाम, नाजायज़, कमज़ोर, कम-आय, बदनाम, बदहाल, लापरवाह, लाजवाब

### batch_003: 28 entries, 33 senses, 0 need review
साल, उम्मीद, नुकसान, फ़ायदा, ज़्यादा, ज़रूरी, वक़्त, कोशिश, असर, ख़तरा, अमीर, गरीब, इजाज़त, इंतज़ार, तजुर्बा, ज़मीन, जवाब, सवाल, फैसला, मुश्किल, इलाका, मुनाफ़ा, हिसाब, क़ीमत, रक़म, सलाह, ख़र्च, मदद

### batch_004: 30 entries, 32 senses, 0 need review
सबूत, फ़िक्र, मजबूर, लेकिन, अगर, हमेशा, जल्दी, वादा, इरादा, इज़्ज़त, क़र्ज़, शादी, मेहनत, तनख़्वाह, आमदनी, दफ़्तर, सिर्फ़, शुरू, ख़त्म, कामयाब, हासिल, वजह, क़िस्मत, ख़बर, किताब, इंसान, काबू, तय, फर्क, नतीजा
