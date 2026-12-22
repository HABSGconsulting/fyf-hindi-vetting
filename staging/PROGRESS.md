# v1.10 lexicon progress

All entries are drafts written by Claude under EDITORIAL_POLICY.md. **Not human-reviewed.** Kaikki etymology
data was added after batches 001-004 and the English batch were written; all were re-validated against it. It is
automatic and incomplete, not a human check. The validator checks structure, cycles, examples and known loanwords;
it cannot judge whether a suggestion reads well. Its loanword lists are partial and hand-made
(`scripts/lexicon/data/`), so a pass does not prove a suggestion is pure Hindi.

## Notes
- घटिया is treated as Indic (editorial judgement): no replacement rule.
- Unsure keep_as_is items: किराना, सहारा, साख are Indic in Kaikki; बहीखाता, बारात, रूपी are Indic by editorial
  judgement only; तिजोरी, दिवालिया, बही-खाता, मलबा are unresolved (तिजोरी and मलबा are drafted).
- Kaikki also marks बदल as borrowed, so the register suggestion for तब्दील needs a new word.
- cstt.education.gov.in and rajbhasha.gov.in are allowed by the network but failed certificate checks; no GoI
  page was read. गैर-बैंकिंग alignment is still open.
- `needs_review: true` marks coinages or weak equivalents to check first.

## Batches
| Batch | Entries | Validator |
|---|---:|---|
| batch_001a_existing_fixes_and_unsure | 21 | pass |
| batch_001b_keep_as_is | 30 | pass |
| batch_001c_keep_as_is_and_mixed | 23 | pass |
| batch_002_ambiguous_and_prefixes | 35 | pass |
| batch_003 | 28 | pass |
| batch_004 | 30 | pass |
| batch_english_bracketed | 110 | pass |
| batch_005 | 31 | pass |
| batch_006 | 29 | pass |

### batch_001 words
Fixed Deposit, Recurring Deposit, बिल्कुल, चश्मा, रोज़मर्रा, अक़लमंदी, कदर, कमीज़, कैद, फुर्सत, बदतर, ख़ामी, बावजूद, संज्ञानात्मक, विवेकपूर्ण, प्रवृत्ति, पूर्णतः, तिजोरी, मलबा, अफ़वाह, आदत, आराम, आवाज़, औसत, कानूनी, किराया, किश्त, किस्त, कुर्सी, ख़रीद, ख़रीदना, ख़ाली, गिरवी, जमा, ज़ब्त, दस्तावेज़, नक़द, नशा, नीयत, नौकरी, पेशेवर, बजाय, बनाम, बहाना, बाज़ार, बीमा, लिफाफा, शतरंज, शर्त, शहर, शामिल, शिकंजा, शिकार, शोर, संगमरमर, सफ़ाई, सरकार, सलाहकार, सौदा, सौदेबाज़ी, कारोबारी दिन, जबकि, नकदी-प्रवाह, बाजार व्यापकता, मुनाफ़ावसूली, लालफीताशाही, सट्टेबाज़, सट्टेबाज़ी, सरल चलता औसत, हिस्सेदार, हिस्सेदारी, शेयरधारक

### batch_002_ambiguous_and_prefixes: 35 entries, 55 senses, 5 need review
कम, आम, सामान, माल, दुकान, आदमी, रोज़, तेज़ी, ख़राब, नाज़ुक, ग़लत, बाज़ी, ज़िम्मेदारी, ख़रीदार, क़लम, रुख़, फौरन, दराज, गैर-सरकारी, गैर-कानूनी, गैर-निष्पादित, गैर-बैंकिंग, गैर-ज़रूरी, बेरोज़गार, बेकार, बेईमान, नासमझ, नाकाम, नाजायज़, कमज़ोर, कम-आय, बदनाम, बदहाल, लापरवाह, लाजवाब

### batch_003: 28 entries, 33 senses, 0 need review
साल, उम्मीद, नुकसान, फ़ायदा, ज़्यादा, ज़रूरी, वक़्त, कोशिश, असर, ख़तरा, अमीर, गरीब, इजाज़त, इंतज़ार, तजुर्बा, ज़मीन, जवाब, सवाल, फैसला, मुश्किल, इलाका, मुनाफ़ा, हिसाब, क़ीमत, रक़म, सलाह, ख़र्च, मदद

### batch_004: 30 entries, 32 senses, 0 need review
सबूत, फ़िक्र, मजबूर, लेकिन, अगर, हमेशा, जल्दी, वादा, इरादा, इज़्ज़त, क़र्ज़, शादी, मेहनत, तनख़्वाह, आमदनी, दफ़्तर, सिर्फ़, शुरू, ख़त्म, कामयाब, हासिल, वजह, क़िस्मत, ख़बर, किताब, इंसान, काबू, तय, फर्क, नतीजा

### batch_english_bracketed: 110 entries, 110 senses, 20 need review
बैंक, लोन, रिटर्न, इंटरेस्ट, इक्विटी, शेयर, फंड, म्यूचुअल फंड, म्यूच्यूअल, म्यूचुअल, एसआईपी, ईएमआई, एनएवी, आईपीओ, ज़ीएमपी, इश्यू, लिस्टिंग, प्रीमियम, टर्म इंश्योरेंस, पॉलिसी, पोर्टफोलियो, बॉन्ड, डेरिवेटिव, ऑप्शन, कॉल ऑप्शन, पुट ऑप्शन, फ्यूचर्स, हेज, हेजिंग, आर्बिट्रेज, लीवरेज, मार्जिन, मार्जिन कॉल, स्टॉप-लॉस, स्टॉपलॉस, स्ट्राइक प्राइस, एक्सपायरी, ओपन इंटरेस्ट, इंट्राडे, ट्रेडर, ब्रोकर, ब्रोकिंग, डीमैट, इंडेक्स, इंडिकेटर, कैंडलस्टिक, चार्ट, सपोर्ट, रेजिस्टेंस, ब्रेकआउट, करेक्शन, क्रैश, रैली, रिकवरी, वॉल्यूम, स्मॉलकैप, लार्जकैप, ब्लू-चिप, पेनी स्टॉक, मल्टीबैगर्स, प्रमोटर, शेयरहोल्डिंग, सेक्टर, ग्रोथ, बोनस, कमीशन, चार्ज, कस्टम, ड्यूटी, बजट, ऑडिट, अकाउंटेंट, जर्नल, लेजर, एंट्री, बैलेंस शीट, इलिक्विडिटी, क्रेडिट स्कोर, अनसिक्योर्ड, अनक्लेम्ड, लॉक-इन, गारंटी, गारंटीड, लाइसेंस, रेगुलेशन, सर्कुलर, फाइलिंग, सर्किट ब्रेकर, शॉर्ट सेलिंग, स्लिपेज, अंडरलाइंग, एक्सचेंज, कंपनी, मैनेजर, मैनेजमेंट, मार्केटिंग, मैन्युफैक्चरिंग, टेक्सटाइल, फार्मा, गोल्ड, डेटा, रिकॉर्ड, अलर्ट, पासवर्ड, पासबुक, ऑनलाइन, डिजिटल, ऐप, स्क्रीनशॉट, लिंक

## Where to resume
- English batch: 110 of 342 entries drafted. 232 remain, next is `OTM`. Append them to
  `staging/authoring/batch_english_bracketed.txt`. Remaining: OTM, अनइंस्टॉल, अनफ़िल्टर्ड, अनबॉक्सिंग, अनसब्सक्राइब, अपडेट, अल्गोरिदम, आर्काइव, आर्किटेक्चर, आर्डर, इंजीनियर, इंटरनेट, इंटरफ़ेस, इंटरव्यू, इंसुला, इंसेंटिव, इकोनॉमिक्स, इनपुट, इन्स्टॉल, इन्स्ट्रूमेंट, इमोजी, इम्प्लाइड, इल्यूजन, इवेंट, ईमेल, एंसिलरी, एक्जीक्यूट, एलोकेशन, एस्टीमेट, ऐल्गोरिदम, ऑक्सीजन, ऑटो, ऑटो-पायलट, ऑपरेटर, ऑपरेटिंग, ऑफ़लाइन, कमेटियाँ, कम्पेरिजन, कसीनो, कस्टमाइज़ेशन, कस्टमाइज़्ड, काउंटर, कीबोर्ड, केस, केस स्टडी, कैंडल, कैपिटुलेशन, कैफ़े, कॉकपिट, कॉन्टैक्ट, कॉफ़ी, कॉर्टिसोल, कॉल, कॉलम, क्लिक, गार्डन, गियर, गुड्स, गेंस, गेट्स, गेन, गेम, गैप, ग्राफ़िक्स, ग्रुप, ग्रेजुएशन, ग्रेवी, ग्लिच, चार्ट्स, चेकलिस्ट, ज़ोन, टर्म, टाइमर, टाइमिंग, टिकर, टिप, टी, टेक्स्ट, टेम्प्लेट, टेलीविज़न, टेस्ट, टैक्स-हार्वेस्टिंग, टैब, ट्रांसफर, ट्रिगर, ट्रिप, ट्रेडर्स, ट्रैफिक, डंप, डाइनिंग, डायनामिक, डायरी, डिटॉक्स, डिलीवरी, डिस्पोज़िशन, डीकपलिंग, डेली, डेस्क, ड्राफ्ट, थीमैटिक, थ्रेड्स, नोटबुक, नोटिफिकेशन, परफेक्ट, पवेलियन, पाइपलाइन, पार्टी, पावर, पी/ई रेश्यो, पेपर, पॉकेट, पॉज़, पोजीशन, पोस्टपार्टम, प्री, प्रेजेंटेशन, प्लेटफॉर्म, फ़िल्टर, फ़ोन, फ़्रीक्वेंसी, फिक्स्ड, फिक्स्ड डिपॉजिट, फीडबैक, फीलिंग, फेडरल, फॉर्मूला, फ्री, फ्लैश, फ्लो, बटन, बफ़र, बफ़े, बल्कहेड्स, बाइनरी, बाउंड्री, बायोमेट्रिक, बास्केट, बुक, बेस, बैरियर, बॉटलनेक, ब्रेक, ब्लैंक-स्लेट, मर्चेंट, मर्चेंडाइज, मशीन, माउस, मायोपिक, मास्क, मास्टर्स, मैकेनिक, मैक्रो, मैनुअल, मैप, मैरिज, मैसेज, मॉडल्स, मॉर्टम, यूनिट्स, रडार, रिजल्टिंग, रियल, रीटेस्ट, रीडिंग, रीसेट, रूम, रूले, रेश्यो, रेसिपी, रैंडम, रैशनल, लग्ज़री, लाइन, लाइव, लार्ज, लिफ्ट, लिवर, लिविंग, लिस्ट, लीग, लैपटॉप, लॉक, लॉकआउट, वाई-फाई, विंडो, वीडियो, वेबसाइट, वैरिएंस, वॉटरटाइट, व्यू, व्हाइटबोर्ड, शटडाउन, शर्ट, शेड्यूल, शेप, शेल्फ, शॉट, शॉर्टकट, शॉर्टफॉल, शोरूम, सबमिट, सर्किट, सर्जरी, सर्वर, साइज़िंग, सिस्टम, सिस्टमैटिक, सील, सेंटर, सेटअप, सोशल मीडिया, स्कूल, स्केल, स्क्रीन, स्क्रॉल, स्टीयरिंग, स्टेटस, स्टेशन, स्ट्राइक, स्प्रेडशीट, स्मार्टफोन, स्मॉल, स्लेट, स्वाइप, हाइड, हेडलाइन, हेरिंग, हैंडल, हॉट, हॉल, होल्ड, होल्डिंग
- batch_005: start at the first `d` word in `staging/queue.jsonl` not yet in any batch (after batch_004 words).
- CSTT cross-check (`staging/cstt_crosscheck.json`) is a lead only: OCR source, subject not compared.

## Stricter bar (second pass)
- The validator rejects counterexamples that repeat the example with the replacement applied. Where no other
  sense is known, `counterexamples` is empty and `counterexample_needed` is true.
- Noun, adjective and regular verb inflections are generated; noun gender comes from Kaikki, else
  `scripts/lexicon/data/gender.txt` (editorial). Generated forms are not individually proofread.
- CSTT lookup (110 drafted English terms): term found 72 exact or normalized (was 67 exact), 9 more by
  substring only; a drafted word matches 23 (was 19). OCR source: check spelling and subject.

### batch_005: 31 entries, 36 senses, 0 need review
इम्तिहान, ईमानदार, ईमानदारी, ऐतबार, कमज़ोरी, ख्याल, ख़याल, ताकतवर, तारीफ, दायरा, मर्ज़, बीमार, वफ़ादारी, शातिर, शौक, बेहतरीन, हाल, खुशी, दोस्त, शायद, ज़िंदगी, आसान, ख़ास, इस्तेमाल, मौक़ा, तरीक़ा, हालत, ख़ुद, आख़िर, आख़िरकार, तकलीफ़

### batch_006: 29 entries, 30 senses, 0 need review
मगर, बल्कि, अक्सर, दुनिया, मतलब, यानी, ज़रा, ज़माना, मालूम, सहूलियत, हावी, असल, असलियत, बर्दाश्त, जबरन, बेहतर, हफ़्ता, रुझान, नज़र, बेचैन, इशारा, राय, माहिर, मौजूद, दौलत, दलील, साबित, ताज़ा, अव्वल
