"""Advice only: will replacing a noun by one of the other gender break the words around it?

These word lists are heuristics of the engine, not facts of an entry, so they are not in the data.
"""
import re

from .normalize import loose


def _words(text):
    return frozenset(loose(word) for word in text.split())


GENITIVE = _words("का की के")
MODIFIERS = _words("""मेरा मेरी मेरे तेरा तेरी तेरे हमारा हमारी हमारे तुम्हारा तुम्हारी तुम्हारे आपका आपकी आपके
उसका उसकी उसके इसका इसकी इसके उनका उनकी उनके इनका इनकी इनके जिसका जिसकी जिसके किसका किसकी किसके अपना अपनी अपने
अच्छा अच्छी अच्छे बड़ा बड़ी बड़े छोटा छोटी छोटे लंबा लंबी लंबे ऊँचा ऊँची ऊँचे नया नयी नई नये नए पुराना पुरानी पुराने
पूरा पूरी पूरे सारा सारी सारे गहरा गहरी गहरे खुला खुली खुले कैसा कैसी कैसे ऐसा ऐसी ऐसे वैसा वैसी वैसे जैसा जैसी जैसे
कितना कितनी कितने इतना इतनी इतने थोड़ा थोड़ी थोड़े पहला पहली पहले दूसरा दूसरी दूसरे
गिरता गिरती गिरते चढ़ता चढ़ती चढ़ते बढ़ता बढ़ती बढ़ते घटता घटती घटते उभरता उभरती उभरते""")
PREDICATES = MODIFIERS | _words("""हुआ हुई हुए होता होती होते रहता रहती रहते रहा रही रहे गया गई गए था थी थे सकता सकती सकते
किया किए गिरा गिरी गिरे चढ़ा चढ़ी चढ़े टूटा टूटी टूटे बढ़ा बढ़ी बढ़े घटा घटी घटे वाला वाली वाले करता करती करते पड़ता
पड़ती पड़ते मिला मिली मिले आया आई आए करना करनी लगा लगी लगे""")
POSTPOSITIONS = _words("का की के को से में पर तक ने")
# "X के बाद विपणि": this के belongs to बाद, not to the noun that follows.
COMPOUND_TAILS = _words("बाद लिए साथ अनुसार पहले दौरान बीच पास ऊपर नीचे कारण बिना अलावा समय बावजूद अतिरिक्त")
# "बाज़ार मूल्य": the noun only qualifies the next one, which the other words agree with.
COMPOUND_HEADS = _words("""मूल्य मूल्यों दर दरें दरों भाव पूंजीकरण पूँजीकरण प्रबंधक खाता खाते खातों अधिनियम प्रतिफल आँकड़े आँकड़ों
विनिमय चक्र प्रवाह संतुलन जोखिम उतार विश्लेषण अनुसंधान सूचकांक पूँजी व्यवस्था प्रणाली समिति विभाग निरीक्षक""")
HABITUAL = re.compile(r"(ता|ती|ते)$")
COPULA = _words("है हैं था थी थे")


def at_risk(words, start, end):
    """`words` are the loose keys of one unbroken run; the replaced ones are start..end inclusive."""
    if end + 1 < len(words) and words[end + 1] in COMPOUND_HEADS:
        return False
    before = words[max(0, start - 3):start]
    for i, word in enumerate(before):
        if (word in MODIFIERS or word in GENITIVE) and not (i + 1 < len(before) and before[i + 1] in COMPOUND_TAILS):
            return True
    after = words[end + 1:end + 4]
    if not after or after[0] in POSTPOSITIONS:
        return False
    return any(w in PREDICATES or (HABITUAL.search(w) and i + 1 < len(after) and after[i + 1] in COPULA)
               for i, w in enumerate(after))
