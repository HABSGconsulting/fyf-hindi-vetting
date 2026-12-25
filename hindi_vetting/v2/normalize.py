"""Spelling folds for matching. The text itself is never changed; only keys are compared.

`loose(word)` ignores the nukta of क़ ख़ ग़ ज़ फ़. `strict(word)` keeps it, for entries where it separates two
words (ज़रा and जरा). ड़ and ढ़ are always letters of their own.
"""
import re
import unicodedata
from functools import lru_cache

INVISIBLE = "\u200c\u200d\u00ad\ufeff"  # ZWNJ, ZWJ, soft hyphen, byte-order mark
NUKTA = "\u093c"
_INVISIBLE = re.compile(f"[{INVISIBLE}]")
_LOAN_NUKTA = re.compile(f"(?<=[कखगजफ]){NUKTA}")
# A half nasal before a consonant of its own group is another spelling of the anusvara: अन्त = अंत.
_HALF_NASAL = re.compile("ङ्(?=[कखगघ])|ञ्(?=[चछजझ])|ण्(?=[टठडढ])|न्(?=[तथदध])|म्(?=[पफबभ])")

# Pairs of different words that only the chandrabindu separates. Words that begin with one of these keep it.
# The validator refuses entries that would match either side of a pair.
DISTINCT_CHANDRABINDU = ("हँस",)

# One word. The hyphen is not a letter: each part of a compound is a token of its own.
WORD = f"[\u0900-\u0963\u0966-\u097f{INVISIBLE}]*[\u0900-\u0963\u0966-\u097f][\u0900-\u0963\u0966-\u097f{INVISIBLE}]*"
TOKEN = re.compile(f"{WORD}|[A-Za-z]+(?:[&'’][A-Za-z]+)*|[0-9]+")


@lru_cache(maxsize=1 << 17)
def strict(word):
    word = unicodedata.normalize("NFD", _INVISIBLE.sub("", word))
    word = _HALF_NASAL.sub("ं", word)
    if not word.startswith(DISTINCT_CHANDRABINDU):
        word = word.replace("ँ", "ं")
    return unicodedata.normalize("NFC", word)


@lru_cache(maxsize=1 << 17)
def loose(word):
    return unicodedata.normalize("NFC", _LOAN_NUKTA.sub("", unicodedata.normalize("NFD", strict(word))))


def words(text, key=loose):
    """The keys of every token in `text`."""
    return tuple(key(token) for token in TOKEN.findall(text))
