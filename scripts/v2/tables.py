"""Hand judgements the converter needs where the legacy data says nothing. All of them are unreviewed."""

# Register words with no staged draft: word -> (part of speech, gender or None, origin)
REGISTER_ONLY = {
    "इश्क": ("noun", "m", "arabic"), "मुहब्बत": ("noun", "f", "arabic"), "बोरियत": ("noun", "f", "mixed"),
    "खुशबू": ("noun", "f", "persian"), "बदौलत": ("postposition", None, "persian"), "तहत": ("postposition", None, "arabic"),
    "खिलाफ": ("postposition", None, "arabic"), "तिलिस्म": ("noun", "m", "arabic"), "खोट": ("noun", "f", "indic"),
    "लायक": ("adjective", None, "arabic"), "हौले": ("adverb", None, "indic"), "बगल": ("noun", "f", "persian"),
    "घटिया": ("adjective", None, "indic"), "ज़रिए": ("postposition", None, "arabic"), "दफन": ("adjective", None, "arabic"),
    "दरकिनार": ("adjective", None, "persian"), "बमुश्किल": ("adverb", None, "persian"), "कत्लेआम": ("noun", "m", "arabic"),
    "कानून": ("noun", "m", "arabic"), "चौहद्दी": ("noun", "f", "mixed"), "जिल्द": ("noun", "f", "arabic"),
    "बाजीगरी": ("noun", "f", "persian"), "आमादा": ("adjective", None, "persian"), "कुर्बान": ("adjective", None, "arabic"),
    "नामी": ("adjective", None, "persian"), "फतह": ("noun", "f", "arabic"), "बेकरार": ("adjective", None, "persian"),
    "बेतहाशा": ("adverb", None, "persian"), "ब्यौरा": ("noun", "m", "persian"), "मेजबान": ("noun", "m", "persian"),
    "सुराख": ("noun", "m", "persian"), "होशोहवास": ("noun", "m", "persian"), "जज़्बा": ("noun", "m", "arabic"),
    "शुबहा": ("noun", "m", "arabic"), "मौसम": ("noun", "m", "arabic"), "मदरसा": ("noun", "m", "arabic"),
    "सवालात": ("noun", "m", "arabic"), "जवाबी": ("adjective", None, "arabic"), "नुक़्ता": ("noun", "m", "arabic"),
    "ख़ासतौर": ("adverb", None, "arabic"), "ज़ोरों": ("adverb", None, "persian"), "रंगीन": ("adjective", None, "persian"),
    "आमतौर": ("adverb", None, "arabic"), "मुक़ाबले": ("adverb", None, "arabic"), "पेश": ("adjective", None, "persian"),
    "किताबी": ("adjective", None, "arabic"), "मौसमी": ("adjective", None, "arabic"), "पेशे": ("noun", "m", "persian"),
}
# Forms of a word that is listed on its own, so they are folded into it.
FORM_OF = {"कानूनों": "कानून", "मौसमों": "मौसम", "पेशों": "पेशे"}

# Words that stay as they are because they are Indic: keep_as_is words with no draft. -> (pos, gender)
INDIC_KEEP = {
    "अंधाधुंध": ("adverb", None), "अवसर": ("noun", "m"), "अवसर लागत": ("noun", "f"), "दाम": ("noun", "m"),
    "सहारा": ("noun", "m"), "साख": ("noun", "f"), "सस्ता": ("adjective", None), "सुधार": ("noun", "m"),
    "पुराना": ("adjective", None), "जबकि": ("conjunction", None), "चक्रवृद्धि वार्षिक वृद्धि दर": ("noun", "f"),
    "जोखिम-प्रतिफल अनुपात": ("noun", "m"), "दिन के भीतर विस्तार": ("noun", "m"), "परिचालन लागत": ("noun", "f"),
    "वहन लागत": ("noun", "f"), "विश्राम खंड": ("noun", "m"), "विस्तारित आंतरिक प्रतिफल दर": ("noun", "f"),
    "मानक विचलन": ("noun", "m"), "गूंज कक्ष": ("noun", "m"), "नामांकन": ("noun", "m"), "सर्वकालिक उच्च": ("adjective", None),
}

# Spellings whose nukta separates them from a Hindi word.
STRICT_NUKTA = frozenset("ज़रा राज़ ज़ात ज़माना ख़ाना फ़न ग़ौर ज़ंग बाज़ी".split())

# Senses the maintainer's decisions say to remove: (source phrase, why)
REMOVED = {"आम का पेड़": "replaces the Indic fruit word", "मद में चूर": "this मद is Sanskrit pride, not the Arabic word",
           "गैर": "ruled: never a standalone गैर → पराए; compounds are drafted whole"}
AWAITING_VERBS = frozenset(("बदल",))  # "बदल देना" and the like wait with बदलना
AWAITING = frozenset("बदलना बदल चाय टी कॉफ़ी सेब अचार गिलास प्याज़ जनवरी शर्ट अलमारी कैंची कैंडल तौलिया बाल्टी लिफ़्ट स्टेशन रडार माउस हज़ार दिवालिया".split())
# Documented exceptions: kept off by a profile override when a draft exists, protected as written otherwise.
EXCEPTIONS = "जनवरी हज़ार हज़ारों चाय कॉफ़ी सेब प्याज़ अचार अलमारी शर्ट रडार माउस".split()

# Transliterated English nouns of finance that writers put in the English plural.
ENGLISH_PLURALS = frozenset("""स्टॉक लोन रिटर्न डिबेंचर बॉन्ड शेयर फंड ब्रोकर ट्रेडर प्रमोटर सेक्टर इंडेक्स चार्ट
ऑप्शन इश्यू पोर्टफोलियो मार्जिन कमीशन रिकॉर्ड अकाउंट चार्ज बैंक""".split())

# Drafted, but listed as Indic in scripts/lexicon/data/indic_words.txt: kept with their suggestion, off.
INDIC_DRAFTS = frozenset("बही-खाता".split())
# The frozen golden set expects the noun entry on these, not the drafted verb phrase.
LEFT_TO_SEEDS = frozenset(["इंतज़ार करें"])
# 1.x calls these stiff; the maintainer ruled them pure Hindi (2026-12-25), so they are never flagged.
GOLDEN_CLEAN = frozenset("परंतु अपितु संज्ञानात्मक विवेकपूर्ण".split())

# Draft sentences reworded because a private repository happens to use the same words.
REWORDED = {"सही क़दम क्या है?": "अगला उचित क़दम कौन-सा रहेगा?"}
