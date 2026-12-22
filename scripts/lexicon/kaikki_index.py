"""One cached pass over the Kaikki Hindi dump. Gloss text is only searched for topic words, never stored."""
import json
import re

from common import CACHE, folded

TOPICS = re.compile(r"\b(financ\w*|econom\w*|law|legal|court|administ\w*|commerc\w*|account\w*|tax\w*|money|bank\w*|"
                    r"debt|loan|trade|market|price|payment|interest|property|govern\w*|office|mathemat\w*|statistic\w*)\b", re.I)
DEAD = {"archaic", "obsolete", "poetic", "literary", "dated", "rare", "historical", "slang", "vulgar", "dialectal", "regional"}
LOAN_TEMPLATES = ("inh", "inh+", "bor", "bor+", "lbor", "der", "der+", "slb")


def build():
    cache = CACHE / "kaikki-index.json"
    if cache.is_file():
        return json.loads(cache.read_text(encoding="utf-8"))
    words = {}
    with open(CACHE / "kaikki-hi.jsonl", encoding="utf-8") as handle:
        for line in handle:
            entry = json.loads(line)
            key = folded(entry.get("word", ""))
            info = words.setdefault(key, {"word": entry.get("word", ""), "pos": [], "senses": 0, "live": 0,
                                          "topic": 0, "forms": [], "origin": None, "genders": []})
            pos = entry.get("pos", "")
            if pos not in info["pos"]:
                info["pos"].append(pos)
            for sense in entry.get("senses", []):
                tags = set(sense.get("tags", []))
                if "form-of" in tags or "alt-of" in tags:
                    continue
                info["senses"] += 1
                if not tags & DEAD:
                    info["live"] += 1
                    text = " ".join(sense.get("glosses", [])) + " " + " ".join(sense.get("topics", []))
                    info["topic"] += bool(TOPICS.search(text))
                for tag, gender in (("masculine", "m"), ("feminine", "f")):
                    if pos == "noun" and tag in tags and gender not in info["genders"]:
                        info["genders"].append(gender)
            for form in entry.get("forms", []):
                text = folded(form.get("form", ""))
                tags = set(form.get("tags", []))
                if re.match(r"[\u0900-\u097f]", text) and not tags & {"table-tags", "inflection-template", "class"} \
                        and text not in info["forms"]:
                    info["forms"].append(text)
            for template in entry.get("etymology_templates", []):
                if template.get("name") in LOAN_TEMPLATES:
                    code = str(template.get("args", {}).get("2", ""))
                    if code.split("-")[0] in ("fa", "ar", "ur", "tr", "trk", "ota", "chg"):
                        info["origin"] = info["origin"] or code
                    elif code.startswith(("sa", "pra", "inc", "pi")):
                        info["indic"] = True
    cache.write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
    return words
