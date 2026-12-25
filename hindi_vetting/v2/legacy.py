"""Generate a 1.x register from the v2 data, so that tools which read hindi_register.json keep working.

What 1.x can and cannot say decides the shape:
- `error` entries go into `urdu_to_hindi`, every form spelled out and listed in `exact_only`, so 1.x guesses nothing.
- `warning` and `info` entries become structured tier 3 rules, which 1.x never treats as errors. An entry nobody has
  approved becomes a `draft` rule: 1.x shows it only with --include-drafts.
- Names and the Indic phrases of homographs go into `keep_as_is`.
- Entries that need context or a strict nukta cannot be expressed; `skipped` names them with the reason.
"""
from .data import canonical, level_of, source_forms, target_form
from .normalize import words
from ..schema import folded


def _suggestion(entry, sense, cell, targets):
    form, _ = target_form(sense["to"][0], targets, [cell])
    gloss = sense.get("english_gloss") or entry.get("english_gloss")
    return f"{form} ({gloss['text']})" if gloss else form


def _why_not(entry):
    if entry.get("strict_nukta"):
        return "1.x ignores the nukta and would flag another word"
    if all(sense.get("before") or sense.get("after") for sense in entry["senses"]):
        return "it is flagged only in context"
    if any(sense.get(k) for sense in entry["senses"] for k in ("not_before", "not_after", "not_within")):
        return "it has exceptions by context"
    return None


def _protected(entry):
    """The phrases that show the Indic word: साल का पेड़. 1.x keeps them always, even in सौ साल का पेड़."""
    for sense in entry.get("protected_senses", ()):
        phrases = [(b, a) for b in sense.get("before", [""]) for a in sense.get("after", [""])]
        for before, after in phrases:
            if before or after:
                yield " ".join(part for part in (before, entry["lemma"], after) if part)


def compile_register(data, profile):
    """(register, {entry id: why it is missing}). The same data always gives the same bytes."""
    flat, exact, rules, keep, skipped = {}, [], [], [name["name"] for name in data.names], {}
    for entry in sorted(data.entries.values(), key=lambda e: e["id"]):
        level = level_of(entry, profile).level
        if level == "off":
            continue
        why = _why_not(entry)
        if why:
            skipped[entry["id"]] = why
            continue
        keep += _protected(entry)
        # The sense without a condition comes first in 1.x, which cannot choose.
        senses = sorted(entry["senses"], key=lambda s: bool(s.get("before") or s.get("after")))
        forms, seen = {}, set()
        for form, cell in source_forms(entry):
            if folded(form) not in seen:
                seen.add(folded(form))
                forms[form] = _suggestion(entry, senses[0], cell, data.targets)
        if level == "error":
            flat.update(forms)
            exact += forms
            continue
        review, first = entry["review"], senses[0]
        approved = review["status"] == "approved"
        rules.append({
            "id": f"v2-{entry['id']}", "tier": 3, "action": "replace",
            "match_type": "word" if entry["kind"] == "word" else "phrase",
            "source": entry["lemma"], "forms": forms, "status": "approved" if approved else "draft",
            "severity": "warn" if level == "warning" else "info",
            "examples": [e["text"] for e in entry["examples"]
                         if e["sense"] == first["id"] and not any(phrase in e["text"] for phrase in _protected(entry))],
            "counterexamples": [c for c in entry["counterexamples"] if not _needs_v2(c, entry)],
            "provenance": {
                "source": "generated from data/entries", "license": "MIT; internally written text",
                "reviewed_by": review.get("by", "not reviewed"), "reviewed_at": review.get("on", "not reviewed"),
                "rationale": first["meaning"],
            },
            "pos": first["pos"], "sense": first["meaning"], "preferred": forms[entry["lemma"]],
            "alternatives": list(dict.fromkeys(lemma for s in senses for lemma in s["to"]
                                               if lemma != senses[0]["to"][0])),
        })
    register = {
        "version": "generated", "description": f"Generated from data/entries with profile {profile['id']}. Do not edit.",
        "schema_version": 1, "urdu_to_hindi": flat, "stiff_academic": {}, "exact_only": exact,
        "keep_as_is": list(dict.fromkeys(keep)), "finance_terms_hi": {}, "context_choice_rules": {}, "rules": rules,
    }
    return register, skipped


def _needs_v2(text, entry):
    """1.x tests a preserved phrase apart from the rule, so such a counterexample proves nothing there."""
    present = set(words(text))
    return any(set(words(form)) <= present for form, _ in source_forms(entry))


def render(data, profile):
    return canonical(compile_register(data, profile)[0])
