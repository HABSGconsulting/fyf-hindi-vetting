#!/usr/bin/env python3
"""Audit every register replacement for loanwords and build the authoring queue."""
from common import STAGING, folded, loan_hit, origin_indexes, policy_groups, read_json, tokens, write_json, word_list, ROOT

FLAGGED = "खराब कमी खाली रोज़ बंद ऐनक आदत तरह हद शर्ट".split()
ALSO_CHECK = "घटिया कारोबारियाँ मौसमियों".split()
UNSURE = "Origin unsure: check a dictionary first"
# One lemma per word, with its other spellings listed.
VARIANTS = {"बहीखाता": "बही-खाता"}
UNCONFIRMED = "घटिया तिजोरी दिवालिया मलबा बही-खाता बहीखाता बारात रूपी".split()
AMBIGUOUS = "कम आम सामान तेज़ी दराज ख़राब नाज़ुक ग़लत घटिया बाज़ी ज़िम्मेदारी ख़रीदार क़लम रुख़ फौरन माल दुकान रोज़ आदमी".split()
PREFIXES = ["गैर-", "बे-", "ना-", "कम-", "बद-", "ला-"]


def replacements(register):
    for section in ("urdu_to_hindi", "stiff_academic"):
        for source, target in register.get(section, {}).items():
            yield section, source, target
    for rule in register.get("rules", []):
        if rule.get("action") == "replace":
            for target in [rule.get("preferred", ""), *rule.get("alternatives", [])]:
                if target:
                    yield "rules", rule.get("source") or rule.get("id"), target


def describe(word, loan, indic):
    key = folded(word)
    if key in indic:
        return {"word": word, "verdict": "indic", "origin": indic[key][0], "evidence": indic[key][1]}
    hit = loan_hit(key, loan, indic)
    if hit:
        return {"word": word, "verdict": "loan", "origin": loan[hit][0], "evidence": loan[hit][1]}
    return {"word": word, "verdict": "unknown"}


def main():
    loan, indic = origin_indexes()
    register = read_json(ROOT / "hindi_vetting/hindi_register.json")
    loanword_suggestions = []
    for section, source, target in replacements(register):
        hits = sorted({hit for token in tokens(target) if (hit := loan_hit(token, loan, indic))})
        if hits:
            loanword_suggestions.append({"section": section, "source": source, "replacement": target,
                                         "loanwords": hits,
                                         "evidence": sorted({loan[h][1] for h in hits})})
    groups = policy_groups()
    checked = [describe(word, loan, indic) for word in [*FLAGGED, *ALSO_CHECK, *groups.get(UNSURE, [])]]
    assert groups.get(UNSURE), "unsure group heading changed"
    for item in checked:
        confirmed = item.get("evidence") == "kaikki"
        item["etymology_verified"] = confirmed
        if not confirmed and item["word"] in UNCONFIRMED:
            item["needs_review"] = True
    write_json(STAGING / "existing_register_audit.json", {
        "note": "Without Kaikki data, verdicts rest on etymology_cache.json and unverified editorial word lists.",
        "kaikki_used": any(e == "kaikki" for _, e in [*loan.values(), *indic.values()]),
        "checked_words": checked,
        "loanword_suggestions": loanword_suggestions,
    })

    rejected = {folded(x) for x in read_json(STAGING / "rejected.json", [])}
    queue, seen = [], set()

    def add(priority, word, reason):
        word = VARIANTS.get(word, word)
        key = folded(word)
        if key not in seen and key not in rejected:
            seen.add(key)
            queue.append({"priority": priority, "word": word, "reason": reason, "status": "draft"})
            spellings = [other for other, main in VARIANTS.items() if main == word]
            if spellings:
                queue[-1]["variants"] = spellings

    for item in loanword_suggestions:
        add("a", item["source"], "register suggestion contains " + ", ".join(item["loanwords"]))
    for group in ("Urdu / Persian / Arabic / Turkic", "Mixed (Indic word joined to a loanword)", UNSURE,
                  "English (Latin or Devanagari)"):
        for word in groups.get(group, []):
            add("b", word, "keep_as_is: " + group)
    for word in AMBIGUOUS + PREFIXES:
        add("c", word, "ambiguous word or bound prefix")
    # No corpus is mounted: rank by the register's own source words, then the curated list.
    for key in register["urdu_to_hindi"]:
        add("d", key.strip("* "), "flagged source word")
    for word, origin in word_list("loan_words.txt").items():
        if origin != "en":
            add("d", word, "curated loanword: " + origin)
    with open(STAGING / "queue.jsonl", "w", encoding="utf-8") as handle:
        import json
        for rank, item in enumerate(queue, 1):
            handle.write(json.dumps({"rank": rank, **item}, ensure_ascii=False) + "\n")
    print("queue", len(queue), {p: sum(q["priority"] == p for q in queue) for p in "abcd"})
    print("loanword suggestions", len(loanword_suggestions), "loan index", len(loan), "indic", len(indic))
    for item in checked:
        print(item["word"], item["verdict"], item.get("origin", ""))


if __name__ == "__main__":
    main()
