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
| batch_007 | 30 | pass |
| batch_english_02 | 28 | pass |
| batch_english_03 | 30 | pass |
| batch_008 | 35 | pass |
| batch_009 | 30 | pass |
| batch_010 | 30 | pass |
| batch_011 | 30 | pass |
| batch_compounds_and_legal_admin | 30 | pass |
| batch_english_domain_01 | 27 | pass |
| batch_english_ui_tech_01 | 30 | pass |
| batch_english_ui_tech_02 | 10 | pass |
| batch_english_general_01 | 30 | pass |
| batch_english_general_02 | 14 | pass |
| batch_012 | 30 | pass |
| batch_013 | 30 | pass |
| batch_014 | 30 | pass |
| batch_015 | 30 | pass |
| batch_016 | 30 | pass |
| batch_017 | 27 | pass |
| batch_wave2_001 | 30 | pass |
| batch_wave2_002 | 30 | pass |
| batch_001b_keep_as_is | 30 | pass |
| batch_001c_keep_as_is_and_mixed | 23 | pass |
| batch_002_ambiguous_and_prefixes | 35 | pass |
| batch_016 | 30 | pass |
| batch_017 | 27 | pass |
| batch_compounds_and_legal_admin | 30 | pass |
| batch_english_bracketed | 109 | pass |
| batch_english_general_02 | 14 | pass |
| batch_english_ui_tech_01 | 30 | pass |
| batch_english_ui_tech_02 | 10 | pass |
| batch_wave2_002 | 30 | pass |
| batch_001b_keep_as_is | 30 | pass |
| batch_001c_keep_as_is_and_mixed | 23 | pass |
| batch_002_ambiguous_and_prefixes | 35 | pass |
| batch_003 | 28 | pass |
| batch_004 | 30 | pass |
| batch_006 | 29 | pass |
| batch_007 | 30 | pass |
| batch_016 | 30 | pass |
| batch_017 | 27 | pass |
| batch_english_02 | 28 | pass |
| batch_english_bracketed | 109 | pass |
| batch_english_general_01 | 30 | pass |
| batch_english_general_02 | 14 | pass |
| batch_wave2_001 | 30 | pass |
| batch_012 | 30 | pass |
| batch_013 | 30 | pass |
| batch_014 | 30 | pass |
| batch_015 | 30 | pass |
| batch_016 | 30 | pass |
| batch_017 | 27 | pass |
| batch_wave2_001 | 30 | pass |
| batch_wave2_002 | 30 | pass |
| batch_001b_keep_as_is | 30 | pass |
| batch_002_ambiguous_and_prefixes | 35 | pass |
| batch_003 | 28 | pass |
| batch_004 | 30 | pass |
| batch_005 | 31 | pass |
| batch_006 | 29 | pass |
| batch_007 | 30 | pass |
| batch_008 | 35 | pass |
| batch_009 | 30 | pass |
| batch_010 | 30 | pass |
| batch_011 | 30 | pass |
| batch_013 | 30 | pass |
| batch_compounds_and_legal_admin | 30 | pass |
| batch_english_02 | 28 | pass |
| batch_english_bracketed | 109 | pass |
| batch_english_domain_01 | 27 | pass |
| batch_english_general_01 | 30 | pass |
| batch_english_ui_tech_02 | 10 | pass |
| batch_wave2_001 | 30 | pass |
| batch_wave2_003 | 29 | pass |
| batch_english_bracketed_02 | 8 | pass |
| batch_wave2_005 | 17 | pass |
| batch_wave2_006 | 29 | pass |
| batch_wave2_007 | 8 | pass |
| batch_wave2_008 | 30 | pass |
| batch_wave2_009 | 30 | pass |
| batch_wave2_010 | 4 | pass |
| batch_wave2_011 | 28 | pass |
| batch_wave2_012 | 29 | pass |
| batch_wave2_013 | 26 | pass |
| batch_wave2_014 | 26 | pass |
| batch_wave2_015 | 28 | pass |
| batch_wave2_016 | 27 | pass |
| batch_wave2_017 | 27 | pass |
| batch_wave2_018 | 27 | pass |
| batch_wave2_019 | 29 | pass |
| batch_wave2_020 | 30 | pass |
| batch_wave2_021 | 30 | pass |
| batch_wave2_022 | 30 | pass |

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

### batch_007: 30 entries, 31 senses, 0 need review
सादा, बुनियादी, हिस्सा, मशहूर, बेहद, चुनिंदा, याददाश्त, सख्त, गुमनाम, पुख्ता, महसूस, कारोबारी, बदौलत, मुगालता, दौर, शक्ल, ज़िक्र, अजीब, तहत, ज़रूर, नौसिखिया, असली, बाकी, गायब, तूफ़ान, मजबूत, मौजूदा, करीब, खारिज, खिलाफ

### batch_english_02: 28 entries, 28 senses, 2 need review
OTM, इंसेंटिव, इन्स्ट्रूमेंट, इम्प्लाइड, एलोकेशन, एस्टीमेट, ऑपरेटिंग, कम्पेरिजन, गेंस, गेन, गैप, टर्म, टैक्स-हार्वेस्टिंग, ट्रांसफर, डिस्पोज़िशन, डीकपलिंग, थीमैटिक, पी/ई रेश्यो, फिक्स्ड, फ्लो, बफ़र, बास्केट, बेस, बैरियर, बॉटलनेक, मर्चेंट, मैक्रो, रेश्यो

### batch_english_03: 30 entries, 30 senses, 2 need review
लार्ज, वैरिएंस, शॉर्टफॉल, साइज़िंग, सिस्टमैटिक, स्मॉल, स्ट्राइक, होल्डिंग, होल्ड, ट्रेडर्स, यूनिट्स, कमेटियाँ, चार्ट्स, अपडेट, आर्डर, एक्जीक्यूट, सबमिट, स्टेटस, इकोनॉमिक्स, ग्रेजुएशन, फीडबैक, लिस्ट, लॉक, मैनुअल, हेडलाइन, ट्रिगर, कैपिटुलेशन, रीटेस्ट, रैशनल, मायोपिक


## Context pass 1
45 senses added to high-value entries (light-verb phrases, postposition and idiom uses), each with a
different-sense counterexample. Base senses now skip those phrases. See `staging/context_depth.json` for the rest.

### batch_009: 30 entries, 31 senses, 0 need review
असमंजस, अख़बार, मकान, वाकई, हकीकत, खूबसूरत, ज़ोर, बर्बादी, रफ़्तार, सज़ा, सबक, पसंद, अंदरूनी, एहसास, किस्म, तयशुदा, परवाह, सुकून, अंदेशा, आज़ादी, इमारत, ज़हरीला, तस्वीर, मक़सद, सैलाब, अंदाज़ा, अफ़सोस, इस्तीफ़ा, खामोशी, गुंजाइश

### batch_010: 30 entries, 33 senses, 0 need review
गोदाम, चंद, जवाबदेह, जाहिर, ज़्यादातर, तसल्ली, दिलचस्प, नाराज़गी, पाबंदी, बयान, ब्योरा, मजबूरी, मुताबिक, मुफ़्त, सफ़र, अंबार, अक्ल, अमल, अमानत, आज़ाद, इंतज़ाम, इनाम, खलल, खौफनाक, जोश, तवज्जो, तोहफा, दस्तखत, दुरुस्त, नकल

### batch_011: 30 entries, 35 senses, 2 need review
नौबत, फ़र्ज़ी, फिजूल, बाकायदा, बुनियाद, बेअसर, बेइज़्ज़ती, बेकाबू, बेवजह, बेशकीमती, मंजिल, रवैया, रिवाज, लगाम, लत, लाचारी, हादसा, हामी, हिफ़ाज़त, हैरत, सही, ग़ुस्सा, शुक्रिया, माफ़ी, मुल्क, जगह, ख़ज़ाना, सूद, फ़ीस, क़ाबिल

### batch_compounds_and_legal_admin: 30 entries, 33 senses, 2 need review
अदालत, ज़मानत, जुर्माना, मुक़दमा, वकील, वारिस, क़ब्ज़ा, जायदाद, मिल्कियत, इल्ज़ाम, क़सूर, गुनाह, इंसाफ़, क़ायदा, इनकार, मंज़ूर, हुक्म, इक़रार, हलफ़नामा, कुर्की, बकाया, तसदीक़, मंज़ूरी, बरख़ास्त, नाबालिग, रेहन, बयाना, मुआवज़ा, हर्जाना, रियायत

### batch_english_domain_01: 27 entries, 27 senses, 5 need review
एंसिलरी, ऑपरेटर, काउंटर, केस, केस स्टडी, कॉलम, गुड्स, चेकलिस्ट, टाइमिंग, टिकर, डिलीवरी, पोजीशन, फेडरल, फ़्रीक्वेंसी, फॉर्मूला, बाउंड्री, ब्रेक, मर्चेंडाइज, रिजल्टिंग, रियल, रैंडम, शेड्यूल, स्केल, स्प्रेडशीट, सील, सेंटर, ड्राफ्ट

### batch_english_ui_tech_01: 30 entries, 30 senses, 16 need review
अनइंस्टॉल, अनसब्सक्राइब, अल्गोरिदम, ऐल्गोरिदम, आर्काइव, इंटरनेट, इंटरफ़ेस, इनपुट, इन्स्टॉल, ईमेल, ऑफ़लाइन, कीबोर्ड, कॉन्टैक्ट, क्लिक, टाइमर, टेक्स्ट, टेम्प्लेट, नोटिफिकेशन, प्लेटफॉर्म, फ़िल्टर, फ़ोन, बटन, बायोमेट्रिक, मैसेज, रीसेट, लैपटॉप, वाई-फाई, विंडो, वीडियो, वेबसाइट

### batch_english_ui_tech_02: 10 entries, 10 senses, 4 need review
सर्वर, सेटअप, स्क्रीन, स्क्रॉल, स्मार्टफोन, स्वाइप, हाइड, सोशल मीडिया, व्हाइटबोर्ड, सिस्टम

### batch_english_general_01: 30 entries, 30 senses, 6 need review
इंजीनियर, इंटरव्यू, इल्यूजन, इवेंट, कसीनो, कॉकपिट, कॉल, गार्डन, गेम, ग्रुप, ज़ोन, टिप, टेस्ट, ट्रिप, ट्रैफिक, डायनामिक, डायरी, डेली, डेस्क, नोटबुक, परफेक्ट, पार्टी, पावर, पेपर, प्रेजेंटेशन, फीलिंग, फ्री, बुक, मशीन, मास्क

### batch_english_general_02: 14 entries, 14 senses, 3 need review
मैकेनिक, मैप, मैरिज, मॉडल्स, रूम, रेसिपी, लग्ज़री, लाइन, लाइव, लिवर, स्कूल, शोरूम, हॉल, हैंडल

### batch_012: 30 entries, 31 senses, 0 need review
ख़र्चा, ज़रिया, परेशान, परेशानी, ख़ुश, दहशत, ख़ौफ़, क़िस्सा, फ़रेब, बेवक़ूफ़, नादान, ताक़त, मज़बूती, हिम्मत, हौसला, ख़्वाहिश, जज़्बात, यक़ीन, शक, तरतीब, बेतरतीब, उसूल, सब्र, बेसब्र, लम्हा, सदी, सालाना, आख़िरी, काफ़ी, आसमान

### batch_013: 30 entries, 33 senses, 3 need review
मुलाज़िम, मालिक, नौकर, मज़दूर, पेशा, मुनीम, तिजारत, सौदागर, क़यास, हवस, अफ़रा-तफ़री, ग़म, मुसीबत, आसानी, हमदर्दी, दोस्ती, दुश्मन, मौत, बीमारी, ख़ुराक, तंदुरुस्त, सेहत, तालीम, अंजाम, वजूद, हाज़िर, ज़िम्मा, ताल्लुक़, रिश्ता, रिश्तेदार

### batch_014: 30 entries, 32 senses, 1 need review
दावत, तहज़ीब, मज़ाक, मज़ेदार, मशग़ूल, मोहलत, मुद्दत, हिसाब-किताब, क़ीमती, ख़ुलासा, पोशीदा, मुमकिन, नामुमकिन, ज़रूरतमंद, दरअसल, बहरहाल, ख़ासकर, अलबत्ता, हालाँकि, चूँकि, फ़ायदेमंद, माहौल, तलाश, हालात, मुक़ाबले, हद, जल्द, बारीकी, ताकि, शुरुआती

### batch_015: 30 entries, 34 senses, 0 need review
पैदा, चीज़, तरफ़, साफ़, ज़बरदस्त, ज़बरदस्ती, ज़मीनी, ज़ोरदार, तल्खी, बदकिस्मती, बेतुका, सफ़ाया, सुथरा, ख़ामोश, ख़ूबी, चश्मदीद, ज़हमत, दरकार, तमगा, कोहराम, इर्द-गिर्द, नाज़, फ़ौज, बदबू, बदहज़मी, रईस, मुसाफ़िर, लिबास, हरगिज़, हर्ज

### batch_016: 30 entries, 30 senses, 2 need review
दावा, हक, अर्जी, विरासत, दलाल, मसौदा, मसला, तहसील, जिला, खत, रसीद, कागज, गवाही, कार्रवाई, कारखाना, कमी, अलावा, बिना, दवा, हकीम, मरीज, बुखार, दर्द, खून, दिमाग, चेहरा, हवा, सुबह, शाम, गर्मी

### batch_017: 27 entries, 27 senses, 0 need review
सर्दी, सब्जी, नाश्ता, दरवाजा, दीवार, मजदूरी, कारीगर, जानवर, जान, तेज, हराम, रद्द, खात्मा, बेहिसाब, फिराक, सरोकार, आलीशान, जोशीला, दिलासा, बेपरवाह, रवाना, नाख़ुश, क़सूरवार, ख़ुदग़र्ज़, मसरूफ़, अलामत, ज़हन

### batch_wave2_001: 30 entries, 36 senses, 3 need review
नक़दी, ज़मींदार, वकालत, वसूली, हवाला, वकालतनामा, किफ़ायत, किफ़ायती, पेशगी, बेदख़ली, मुद्दई, बर्ख़ास्त, तरक़्क़ी, नफ़रत, गुज़ारिश, अर्ज़, क़बूल, ताल्लुक़ा, रक़बा, शुमार, इज़हार, ग़ैरक़ानूनी, ख़ासियत, निशानदार, तबादला, बकायेदार, गुमराह, इश्तहार, जारी, मज़मून

### batch_wave2_002: 30 entries, 32 senses, 3 need review
बेईमानी, तंगी, गंदगी, नापसंद, बेकारी, बेक़सूर, सादगी, हमदर्द, हमसफ़र, तरफ़दार, दग़ाबाज़, ख़बरदार, शख़्सियत, किरदार, गिरफ़्तार, ज़िद, तैयार, बरबाद, बराबर, ज़ात, साया, निशान, सिलसिला, क़ायम, क़ातिल, क़दम, गुमान, ख़ता, दस्तक, जादू

## Where to resume
- Done: cross-entry overlap gate; opt-in engine (`hindi-vet --staging-rules staging/batches`); first corpus dry run (details only in `.cache/v110_dryrun.json`).
- Done: maintainer wording rulings, the 20 parked words, official-name protection, first-mention English terms.
- Autonomous run after `de73858`: see `AUTONOMOUS_STATE.md` for the state and resume line.
- Done: `पर वापसी` headings, all uses of `वापस`, `बदलाव`, clause cues for `बदलना`, agreement based on preceding modifiers and following verbs.
- Open: some `बदलना` and `वापसी` lines still offer two or more choices; `पर वापसी की` mid-sentence reads wrongly; `कमीज़` awaits a ruling.
- Open: `समवाय`, `पारस्परिक निधि`, `स्थानक`, `राजकोष विपत्र`, `आदेश बही` await a manual government glossary check.
- Run `bash scripts/lexicon/run_checks.sh` unpiped before every commit.

## Engine and schema fixes needed before promotion
- Agreement: now gated on a nearby agreeing word and shown once per word per file. Storing gender and number per target would still be better.
- Proper names (official registry or index names) need a preserve list in staged mode.
- Fallback "choose by meaning" findings are frequent; limit them to entries whose senses have been reviewed.
- The approved register cannot express `not_within` or the fallback, so promotion needs an engine change in `core.py`, not only a data copy.
- `replace` pairs list each inflected form by hand; missing forms stay silent or get the bare word's suggestion.

### batch_wave2_008: 30 entries, 32 senses, 1 need review
हमला, बग़ावत, तलाक़, दंगा, हलफ़, तैनात, गिरफ़्तारी, क़त्ल, रिहाई, जासूस, सरहद, पैदावार, पैदाइश, अग़वा, फ़रार, बालिग़, मुलाक़ात, मुक़ाबला, मुहिम, मिसाल, जायज़ा, ज़ख़ीरा, दाख़िला, शिनाख़्त, शिकस्त, औज़ार, इंतक़ाल, रियासत, मुद्दा, दिक्कत

### batch_wave2_009: 30 entries, 31 senses, 1 need review
आफ़त, आइंदा, इत्मीनान, इसरार, एहसान, ऐब, कसरत, ख़्वाब, गंदा, ग़लतफ़हमी, ग़ुरूर, तकरार, तबीयत, तमीज़, तरकीब, तसव्वुर, बुज़ुर्ग, बुलंद, मददगार, मासूम, मज़हबी, मनहूस, महफ़िल, मज़ा, रंजिश, लाश, शख़्स, सतह, सलूक, परवरिश

### batch_wave2_010: 4 entries, 4 senses, 0 need review
फ़ासला, दख़ल, ग़ुरबत, इमदाद

### batch_wave2_011: 28 entries, 29 senses, 5 need review
नज़दीक, निगाह, परदा, चालाक, रोशनी, नस्ल, नक्शा, जश्न, वरना, हरकत, क़बीला, शरारत, शराफ़त, शरीफ़, जुदाई, बुज़दिल, सर्द, बादशाह, सिपाही, अफ़साना, ज़ालिम, सितम, चुस्ती, वाक़िफ़, महज़, यकायक, यक़ीनन, मुख़्तसर

### batch_wave2_012: 29 entries, 30 senses, 8 need review
अवाम, अलविदा, अलहदा, आगाह, आज़माइश, इंसानी, इब्तिदाई, इंतहा, औक़ात, कश्ती, कसर, ख़ाका, ख़ानदानी, ख़स्ता, ख़ुदकुशी, जलसा, ज़्यादती, ज़िल्लत, दुश्मनी, देहात, नुमाइश, तवक़्क़ो, तनहा, पाबंद, बरामद, मंसूब, मक़बूल, मुहैया, मुनासिब

### batch_wave2_013: 26 entries, 27 senses, 8 need review
फ़ितरत, गफलत, गवारा, गुस्ताख़, जमाल, दहलीज़, निहायत, पहरा, मुबारक, मीज़ान, मुंशी, यादगार, रंज, रुख़सत, लुत्फ़, वहम, शामत, हलाकत, आतिशबाजी, आरामगाह, आसमानी, ख़ैमा, ग़र्क़, तनाज़ा, जलावतन, ग़ाफ़िल

### batch_wave2_014: 26 entries, 36 senses, 21 need review
कूच, गर्दिश, दस्ता, दीवान, शहादत, तौबा, ज़लील, परवानगी, बेचारा, ताज़गी, संगीन, शेर, इक़बाल, मौज, वाक़िया, हिकमत, कमान, दस्त, दुआ, बंदिश, क़रार, तक़ाज़ा, क़द्र, क़ौम, मलाल, आसार

### batch_wave2_015: 28 entries, 30 senses, 14 need review
जंग, वास्ता, साज़, शह, हदफ़, हाजत, रवानी, वीरान, संजीदा, मोहताज, मयस्सर, नज़ारा, साबिक़, दरमियान, गोया, आहिस्ता, अजनबी, आवारा, इबारत, यार, दरवान, मुख़ालिफ़, सरग़ना, बरकत, माज़ी, रोज़नामचा, क़ुव्वत, कलाम

### batch_wave2_016: 27 entries, 27 senses, 16 need review
अख़लाक़, अलम, क़फ़स, क़रीना, क़हर, कारवाँ, ख़िज़ाँ, ख़ूँख़ार, गंद, चीख़, जलाल, ज़मीनदोज़, तक़दीर, तस्लीम, नज़्म, पाकीज़ा, पुरज़ा, फरिश्ता, बला, बियाबान, मग़रिब, रिआया, लुग़त, वहशी, हुज़ूर, हौल, दोग़ला

### batch_wave2_017: 27 entries, 30 senses, 13 need review
अदा, उम्र, एवज़, शराकत, वसीक़ा, इजमाली, मैयार, मरज़ी, मजहब, मद्देनज़र, क़ाबिलीयत, रोज़ी, हज़्म, तपेदिक़, ज़ुकाम, नब्ज़, बलग़म, क़ब्ज़, क़िला, क़ब्र, जन्नत, जनाज़ा, ज़र्रा, जिगर, तपिश, तैश, तहलका

### batch_wave2_018: 27 entries, 27 senses, 15 need review
अजब, आगाही, आतिश, आलम, इख़लास, उर्फ़, ख़राश, ख़ुराफ़ात, गर्द, गिरफ़्त, गिरह, गिला, दामन, नक़ाब, नख़रा, निसार, प्यादा, फ़क़त, फ़ख़्र, फ़लाना, बख़ील, मशरिक़, मसख़रा, मसलहत, मुक़ामी, मुतर्जिम, लब

### batch_wave2_019: 29 entries, 31 senses, 10 need review
हिरासत, हवालात, मुलज़िम, जुर्म, राज़ीनामा, मुआहिदा, मुलतवी, मुक़र्रर, मुआयना, बंदोबस्त, काश्तकार, महकमा, दरख़ास्त, दायर, सुबूत, तामील, सिफ़ारिश, बरक़रार, इरादतन, वारदात, फ़ीसद, बतौर, लिहाज़ा, मसलन, उमूमन, तक़रीबन, कमोबेश, ख़ालिस, मुकम्मल

### batch_wave2_020: 30 entries, 30 senses, 4 need review
महफ़ूज़, इंक़लाब, इंतक़ाम, इत्तिफ़ाक़, इलज़ाम, ईजाद, एलान, औलाद, क़ुदरत, कामयाबी, क़िल्लत, ख़िदमत, ख़ुफ़िया, ख़ैरात, गिरोह, गुफ़्तगू, गुमशुदा, तबाही, तादाद, ताज्जुब, तौहीन, दास्तान, दुश्वार, नसीहत, पनाह, पेचीदा, पैग़ाम, फ़ेहरिस्त, बाशिंदा, मंज़र

### batch_wave2_021: 30 entries, 30 senses, 5 need review
वग़ैरह, शिद्दत, सख़्ती, सरपरस्ती, कारगर, ग़ौरतलब, कशमकश, तदबीर, तकल्लुफ़, तंज़, तक़रीर, तरफ़दारी, तनहाई, ज़ख़्म, ज़ख़्मी, ज़बानी, ज़मीर, ज़वाल, ज़ेहन, ज़ेवर, जुर्रत, गुनहगार, मायूसी, मातम, मुबारकबाद, मशक़्क़त, मुख़ालिफ़त, मुदाख़लत, रूबरू, लमहा

### batch_wave2_022: 30 entries, 30 senses, 5 need review
आरज़ू, आलिम, इबादत, इब्तिदा, इस्तक़बाल, उम्दा, उरूज, कायनात, कारिंदा, क़दीम, जदीद, जुस्तजू, ताउम्र, तासीर, तालिब, परचम, परिंदा, पैरोकार, पैदाइशी, फ़ज़ूल, फ़रमाइश, फ़लसफ़ा, बख़ूबी, बुग़्ज़, मज़लूम, मरकज़, मल्लाह, यलग़ार, रुसवा, वाज़ेह

## Hardening pass (2026-12-23)
- Rulings recorded (FD/RD, कमीज़, मुहावरा, बंदूक़) and a familiar-word-in-brackets rule added.
- Validation now fails on doubled words; hidden postposition phrases covered; ranks 51-100 audited.
- Batches 008-022: second senses and counterexamples added; rare words tagged `promotion_wave: "deferred"`.
- 1,456 entries. No new queue words drafted.
