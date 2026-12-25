"""The part of JSON Schema that schema/*.json uses. An unknown keyword is an error, so none is silently ignored."""
import re

TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}
IGNORED = {"$schema", "$defs", "title", "description"}


def _same(a, b):
    return type(a) is type(b) and a == b


def check(value, schema, root=None, path=""):
    """[problem, ...], each starting with the path of the value."""
    root = root or schema
    if "$ref" in schema:
        name = schema["$ref"].rsplit("/", 1)[1]
        return check(value, root["$defs"][name], root, path)
    out, at = [], path or "top level"
    for keyword, wanted in schema.items():
        if keyword in IGNORED:
            continue
        if keyword == "type":
            names = [wanted] if isinstance(wanted, str) else wanted
            if not isinstance(value, tuple(TYPES[name] for name in names)):
                return [f"{at}: expected {' or '.join(names)}"]
            if value is None:
                return []
        elif keyword == "enum":
            if not any(_same(value, w) for w in wanted):
                out.append(f"{at}: {value!r} is not one of {', '.join(map(str, wanted))}")
        elif keyword == "const":
            if not _same(value, wanted):
                out.append(f"{at}: may only be {wanted!r}")
        elif keyword == "pattern":
            if not re.search(wanted, value):
                out.append(f"{at}: {value!r} does not match {wanted}")
        elif keyword in ("minLength", "minItems", "minProperties"):
            if len(value) < wanted:
                out.append(f"{at}: too short")
        elif keyword == "maxLength":
            if len(value) > wanted:
                out.append(f"{at}: longer than {wanted} characters")
        elif keyword == "uniqueItems":
            if any(_same(a, b) for i, a in enumerate(value) for b in value[:i]):
                out.append(f"{at}: repeated item")
        elif keyword == "items":
            for index, item in enumerate(value):
                out += check(item, wanted, root, f"{path}[{index}]")
        elif keyword == "required":
            out += [f"{at}: missing key {key!r}" for key in wanted if key not in value]
        elif keyword == "properties":
            for key, sub in wanted.items():
                if key in value:
                    out += check(value[key], sub, root, f"{path}.{key}".lstrip("."))
        elif keyword == "propertyNames":
            for key in value:
                out += check(key, wanted, root, f"key {key!r} in {at}")
        elif keyword == "additionalProperties":
            for key in value:
                if key in schema.get("properties", {}):
                    continue
                if wanted is False:
                    out.append(f"{at}: unexpected key {key!r}")
                elif wanted is not True:
                    out += check(value[key], wanted, root, f"{path}.{key}".lstrip("."))
        else:
            raise ValueError(f"schema keyword {keyword!r} is not supported")
    return out
