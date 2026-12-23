import functools
import re
import unicodedata


PROVENANCE_FIELDS = ("source", "license", "reviewed_by", "reviewed_at", "rationale")
RULE_FIELDS = (
    "id",
    "tier",
    "action",
    "match_type",
    "source",
    "forms",
    "status",
    "severity",
    "examples",
    "counterexamples",
    "provenance",
)
NUKTA_FOLD = (
    ("क\u093c", "क"),
    ("ख\u093c", "ख"),
    ("ग\u093c", "ग"),
    ("ज\u093c", "ज"),
    ("फ\u093c", "फ"),
)


@functools.lru_cache(maxsize=1 << 17)
def folded(value):
    decomposed = unicodedata.normalize("NFD", value)
    for source, target in NUKTA_FOLD:
        decomposed = decomposed.replace(source, target)
    return unicodedata.normalize("NFC", decomposed)


def rule_forms(rule):
    forms = rule.get("forms", [])
    source = str(rule.get("source", ""))
    preferred = str(rule.get("preferred", ""))
    explicit_prefix_forms = rule.get("match_type") == "prefix" and bool(forms)
    if isinstance(forms, dict):
        result = {str(form): str(target) for form, target in forms.items()}
        if source and not explicit_prefix_forms:
            result.setdefault(source, preferred)
        return result
    if isinstance(forms, list):
        result = {source: preferred} if source and not explicit_prefix_forms else {}
        result.update({str(form): preferred for form in forms})
        return result
    return {}


def _domains(rule):
    domains = rule.get("domains", [])
    if not domains:
        return ("*",)
    if isinstance(domains, list) and all(isinstance(domain, str) for domain in domains):
        return tuple(sorted(domains))
    return ("<invalid-domain-scope>",)


def _source_keys(rule):
    forms = rule_forms(rule)
    return forms or {str(rule.get("source", "")): str(rule.get("preferred", ""))}


def _cycle_nodes(edges):
    graph = {}
    for source, target in edges:
        graph.setdefault(source, set()).add(target)
    visiting = set()
    visited = set()
    cycle = set()

    def visit(node, path):
        if node in visiting:
            cycle.update(path[path.index(node):])
            return
        if node in visited:
            return
        visiting.add(node)
        path.append(node)
        for target in graph.get(node, ()):
            visit(target, path)
        path.pop()
        visiting.remove(node)
        visited.add(node)

    for node in graph:
        visit(node, [])
    return cycle


def validate_register(register):
    """Return (errors, warnings) for legacy and structured rules."""
    errors = []
    warnings = []
    structured = register.get("rules", [])
    if not isinstance(structured, list):
        return ["rules must be a list"], warnings
    if structured and register.get("schema_version", 1) != 1:
        errors.append("schema_version must be 1")

    legacy_edges = []
    legacy_keys = {}
    for section in ("urdu_to_hindi", "stiff_academic"):
        mapping = register.get(section, {})
        if not isinstance(mapping, dict):
            errors.append(f"{section} must be an object")
            continue
        for source, preferred in mapping.items():
            clean_source = str(source).strip("* ").strip()
            preferred = str(preferred).strip()
            if folded(clean_source) == folded(preferred):
                errors.append(f"legacy no-op replacement in {section}: {source!r}")
            key = folded(clean_source)
            if key in legacy_keys:
                errors.append(
                    f"legacy duplicate match key {source!r} also defined as {legacy_keys[key]!r}"
                )
            else:
                legacy_keys[key] = source
            legacy_edges.append((key, folded(preferred)))

    legacy_cycles = _cycle_nodes(legacy_edges)
    if legacy_cycles:
        errors.append("legacy replacement cycle: " + ", ".join(sorted(legacy_cycles)))

    seen = {}
    seen_ids = set()
    edges = []
    active_rules = []
    for index, rule in enumerate(structured):
        label = rule.get("id", f"rules[{index}]") if isinstance(rule, dict) else f"rules[{index}]"
        if not isinstance(rule, dict):
            errors.append(f"{label}: rule must be an object")
            continue
        missing = [field for field in RULE_FIELDS if field not in rule]
        if missing:
            errors.append(f"{label}: missing required fields: {', '.join(missing)}")
            continue
        if not isinstance(rule.get("id"), str) or not rule["id"].strip():
            errors.append(f"{label}: id must be a non-empty string")
        elif rule["id"] in seen_ids:
            errors.append(f"{label}: duplicate rule id")
        else:
            seen_ids.add(rule["id"])
        if not isinstance(rule.get("source"), str) or not rule["source"].strip():
            errors.append(f"{label}: source must be a non-empty string")
        if not isinstance(rule.get("domains", []), list) or not all(
            isinstance(domain, str) and domain.strip() for domain in rule.get("domains", [])
        ):
            errors.append(f"{label}: domains must be a list")
        if rule.get("action") == "replace":
            for field in ("pos", "sense", "preferred", "alternatives"):
                if field not in rule:
                    errors.append(f"{label}: replace rules require {field}")
            for field in ("pos", "sense", "preferred"):
                if field in rule and not isinstance(rule[field], str):
                    errors.append(f"{label}: {field} must be a non-empty string")
                elif field in rule and not rule[field].strip() and not (
                    field == "preferred" and rule.get("tier") == 3 and rule.get("guidance")
                ):
                    errors.append(f"{label}: {field} must be a non-empty string")
            if "alternatives" in rule and not isinstance(rule["alternatives"], list):
                errors.append(f"{label}: alternatives must be a list")
        if not isinstance(rule["tier"], int) or rule["tier"] not in (0, 1, 2, 3):
            errors.append(f"{label}: tier must be 0, 1, 2, or 3")
        if rule["action"] not in ("replace", "preserve"):
            errors.append(f"{label}: action must be replace or preserve")
        if rule["match_type"] not in ("word", "phrase", "prefix"):
            errors.append(f"{label}: invalid match_type")
        if rule.get("match_type") == "prefix":
            prefix = folded(str(rule.get("source", ""))) + "-"
            forms = rule_forms(rule)
            if not forms or not all(folded(form).startswith(prefix) for form in forms):
                errors.append(f"{label}: prefix rules require explicit full compound forms")
        if rule["status"] not in ("draft", "approved"):
            errors.append(f"{label}: status must be draft or approved")
        if rule["severity"] not in ("none", "info", "warn", "error"):
            errors.append(f"{label}: invalid severity")
        if not isinstance(rule["examples"], list) or not isinstance(rule["counterexamples"], list):
            errors.append(f"{label}: examples and counterexamples must be lists")
        elif not all(isinstance(item, str) and item.strip() for item in rule["examples"] + rule["counterexamples"]):
            errors.append(f"{label}: examples and counterexamples must contain non-empty strings")
        if not isinstance(rule["forms"], (list, dict)):
            errors.append(f"{label}: forms must be a list or object")
        elif isinstance(rule["forms"], list) and not all(isinstance(form, str) and form.strip() for form in rule["forms"]):
            errors.append(f"{label}: forms must contain non-empty strings")
        elif isinstance(rule["forms"], dict) and not all(
            isinstance(form, str) and form.strip() and isinstance(target, str) and target.strip()
            for form, target in rule["forms"].items()
        ):
            errors.append(f"{label}: form mappings require non-empty string keys and values")
        provenance = rule["provenance"]
        if not isinstance(provenance, dict):
            errors.append(f"{label}: provenance must be an object")
        else:
            for field in PROVENANCE_FIELDS:
                if not isinstance(provenance.get(field), str) or not provenance[field].strip():
                    errors.append(f"{label}: provenance.{field} is required")
        if rule["action"] == "preserve":
            if rule["tier"] != 0 or rule["severity"] != "none":
                errors.append(f"{label}: preserve rules must use tier 0 and severity none")
        else:
            if rule["tier"] == 0:
                errors.append(f"{label}: replace rules must use tier 1, 2, or 3")
            if not isinstance(rule.get("preferred"), str) or (
                not rule["preferred"].strip()
                and not (rule["tier"] == 3 and rule.get("guidance"))
            ):
                errors.append(f"{label}: replace rules require preferred")
            if not isinstance(rule.get("alternatives"), list):
                errors.append(f"{label}: replace rules require alternatives list")
            if rule["tier"] == 3 and rule["severity"] == "error":
                errors.append(f"{label}: tier 3 rules cannot be errors")
            if rule["tier"] == 3 and rule["status"] == "approved" and rule["severity"] not in ("warn", "info"):
                errors.append(f"{label}: approved tier 3 rules must use warn or info severity")
            if rule["tier"] in (1, 2) and rule["status"] == "approved" and rule["severity"] != "error":
                errors.append(f"{label}: approved tier 1/2 rules must use error severity")
            if rule["status"] == "approved" and not rule["examples"]:
                errors.append(f"{label}: approved replacement rules require at least one example")
            if rule.get("preferred_pos") and rule.get("pos") and rule["preferred_pos"] != rule["pos"]:
                warnings.append(f"{label}: source/replacement POS differs; review phrase grammar")

        if rule["status"] == "approved":
            active_rules.append(rule)
        forms = _source_keys(rule)
        for source_form, target in forms.items():
            source_key = folded(source_form)
            scope = (rule["tier"], _domains(rule), source_key)
            previous = seen.get(scope)
            if previous:
                errors.append(f"{label}: duplicate match key also used by {previous}")
            else:
                seen[scope] = label
            if rule["action"] == "replace":
                preferred = folded(str(target or rule.get("preferred", "")))
                if source_key == preferred:
                    errors.append(f"{label}: source and preferred are identical after normalization")
                alternatives = rule.get("alternatives", [])
                if isinstance(alternatives, list):
                    for alternative in alternatives:
                        if source_key == folded(str(alternative)):
                            errors.append(f"{label}: alternative equals source after normalization")
                if rule.get("status") == "approved":
                    edges.append((source_key, preferred))

    cycles = _cycle_nodes(edges)
    if cycles:
        errors.append("structured replacement cycle: " + ", ".join(sorted(cycles)))

    tier1_error_sources = set()
    tier3_warn_sources = set()
    for rule in active_rules:
        if rule.get("action") == "replace" and rule.get("tier") == 1 and rule.get("severity") == "error":
            tier1_error_sources.update(folded(form) for form in _source_keys(rule))
        if rule.get("action") == "replace" and rule.get("tier") == 3 and rule.get("severity") in ("warn", "info"):
            tier3_warn_sources.update(folded(form) for form in _source_keys(rule))
    for rule in active_rules:
        if rule.get("action") != "replace" or rule.get("severity") != "error":
            continue
        targets = [rule.get("preferred", "")]
        if isinstance(rule.get("alternatives"), list):
            targets.extend(rule["alternatives"])
        for target in targets:
            target_folded = folded(str(target))
            for source in tier1_error_sources:
                pattern = r"(?<![\u0900-\u0963\u0966-\u097f\u200c\u200d])" + re.escape(source) + r"(?![\u0900-\u0963\u0966-\u097f\u200c\u200d])"
                if re.search(pattern, target_folded):
                    errors.append(f"{rule['id']}: replacement emits active tier 1 error source {source!r}")
            for source in tier3_warn_sources:
                pattern = r"(?<![\u0900-\u0963\u0966-\u097f\u200c\u200d])" + re.escape(source) + r"(?![\u0900-\u0963\u0966-\u097f\u200c\u200d])"
                if re.search(pattern, target_folded):
                    warnings.append(f"{rule['id']}: replacement contains tier 3 review word {source!r}")

    for source, target in legacy_edges:
        if target in {s for s, _ in legacy_edges} and source != target:
            if target not in source:
                warnings.append(f"legacy replacement cascade: {source!r} -> {target!r}")
    return errors, warnings
