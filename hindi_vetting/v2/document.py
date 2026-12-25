"""What in a file is Hindi prose, and where it stands in the source.

A `Buffer` is text in which every character remembers the source range it came from. Each step below replaces
pieces of it: a decoded escape keeps the range of the escape, and whatever is not prose becomes a space (words on
both sides may still belong together) or BREAK (they may not).
"""
import html
import re
from bisect import bisect_right
from collections import namedtuple

from .normalize import TOKEN, loose

BREAK = "\x00"
FORMATS = {".md": "markdown", ".markdown": "markdown", ".html": "html", ".htm": "html", ".json": "json",
           ".yaml": "yaml", ".yml": "yaml"}

COMMENT = re.compile(r"<!--.*?-->", re.S)
WAIVER = re.compile(r"<!--\s*hindi-ok:(.*?)-->", re.S)
NEWLINE = re.compile(r"\r\n|\r|\n")
Token = namedtuple("Token", "text start end line joined bracketed")
Document = namedtuple("Document", "tokens waivers text line_starts body")  # body: where front matter ends


class Buffer:
    def __init__(self, text, starts=None, ends=None):
        self.text = text
        self.starts = list(range(len(text))) if starts is None else starts
        self.ends = list(range(1, len(text) + 1)) if ends is None else ends

    def slice(self, a, b):
        return Buffer(self.text[a:b], self.starts[a:b], self.ends[a:b])

    def edit(self, edits):
        """Replace [(start, end, new text)], in order and not overlapping. New characters take the whole range."""
        text, starts, ends, at = [], [], [], 0
        for a, b, new in edits:
            text += (self.text[at:a], new)
            starts += self.starts[at:a]
            ends += self.ends[at:a]
            if new:
                starts += [self.starts[a]] * len(new)
                ends += [self.ends[b - 1]] * len(new)
            at = b
        text.append(self.text[at:])
        return Buffer("".join(text), starts + self.starts[at:], ends + self.ends[at:])

    def sub(self, pattern, new):
        """`new` is a string or a function of the match; None leaves the match as it is."""
        edits = []
        for match in pattern.finditer(self.text):
            value = new(match) if callable(new) else new
            if value is not None and match.end() > match.start():
                edits.append((match.start(), match.end(), value))
        return self.edit(edits) if edits else self


def _blank(match):
    """A break that keeps the line ends, so that code still separates paragraphs."""
    return BREAK + "\n" * match.group(0).count("\n") + BREAK


# ---------------------------------------------------------------- front matter and code

FRONT = {
    "---": re.compile(r"\A\ufeff?---[ \t]*(?:\r\n|\r|\n)(.*?)(?:(?<=\n)|(?<=\r))(?:---|\.\.\.)[ \t]*(?=\r|\n|\Z)", re.S),
    "+++": re.compile(r"\A\ufeff?\+\+\+[ \t]*(?:\r\n|\r|\n)(.*?)(?:(?<=\n)|(?<=\r))\+\+\+[ \t]*(?=\r|\n|\Z)", re.S),
}
FRONT_KEY = {
    "---": re.compile(r"\A(?:[ \t]*(?:#[^\r\n]*)?[\r\n]+)*(?:[^\s:#][^:\r\n]*:(?=\s|\Z)|\Z)"),
    "+++": re.compile(r"\A(?:[ \t]*(?:#[^\r\n]*)?[\r\n]+)*(?:[^\s=#][^=\r\n]*=|\[|\Z)"),
}


# The fields a reader sees, at any depth. Every other key (slug, url, tags, ...) is not prose. Compared in lower case.
FRONT_FIELDS = frozenset(("title", "description", "subtitle", "summary", "linktitle"))


def _front_matter(buffer, fields=FRONT_FIELDS):
    """(raw block or None, its readable values, the rest, where the rest starts in the source).

    Only a closed block that looks like metadata counts.
    """
    for fence, pattern in FRONT.items():
        match = pattern.match(buffer.text)
        if match and FRONT_KEY[fence].match(match.group(1)):
            block = buffer.slice(*match.span(1))
            values = (_yaml if fence == "---" else _toml)(block, fields)
            return block, values, buffer.slice(match.end(), len(buffer.text)), match.end()
    return None, [], buffer, 0


FENCE = re.compile(r"^ {0,3}(?:>[ \t]?|[-*+][ \t]+|[0-9]+[.)][ \t]+)*[ \t]*(`{3,}|~{3,})([^\r\n]*)", re.M)
CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`)((?:(?!\n[ \t]*\n).)*?[^`])\1(?!`)", re.S)


def _code(buffer):
    """Fenced blocks and code spans. A fence that is never closed hides nothing but its own line."""
    text, edits, at = buffer.text, [], 0
    while True:
        opening = FENCE.search(text, at)
        if not opening:
            break
        mark, info = opening.groups()
        at = opening.end()
        if mark[0] == "`" and "`" in info:
            continue
        closing = re.compile(rf"^[ \t>]*{re.escape(mark[0])}{{{len(mark)},}}[ \t]*$", re.M).search(text.replace("\r", "\n"), at)
        end = closing.end() if closing else at
        edits.append((opening.start(), end, BREAK))
        at = max(end, at)
    return buffer.edit(edits).sub(CODE_SPAN, BREAK)


# ---------------------------------------------------------------- comments, tags, entities

ATTRIBUTES = r"""(?:"[^"]*"|'[^']*'|[^<>"'])*"""
RAW_ELEMENT = re.compile(rf"<(script|style|code|pre|kbd|samp|template)\b{ATTRIBUTES}>.*?</\1\s*>", re.S | re.I)
TAG = re.compile(rf"</?([A-Za-z][A-Za-z0-9-]*)(?=[\s/>]){ATTRIBUTES}>|<![A-Za-z]{ATTRIBUTES}>|<\?.*?\?>", re.S)
INLINE_TAGS = frozenset("a abbr b bdi bdo cite del dfn em font i ins mark q s small span strong sub sup u wbr".split())
ENTITY = re.compile(r"&(?:#[0-9]{1,7}|#[xX][0-9A-Fa-f]{1,6}|[A-Za-z][A-Za-z0-9]{1,31});")


# Attributes whose value a reader sees or hears. `data-hi` holds the Hindi text of a page with a language switch.
READABLE = frozenset(("alt", "aria-label", "placeholder", "data-hi"))  # not title: the golden set leaves it
ATTRIBUTE = re.compile(r"""([^\s"'<>/=]+)\s*=\s*(?:"([^"]*)"|'([^']*)')""")


def _attributes(buffer):
    """The reader-visible attribute values of the tags in `buffer`, each on its own."""
    values = []
    for tag in TAG.finditer(buffer.text):
        for match in ATTRIBUTE.finditer(buffer.text, *tag.span()):
            if match.group(1).lower() in READABLE:
                value = buffer.slice(*match.span(2 if match.group(2) is not None else 3))
                values.append(value.sub(URL, " ").sub(ENTITY, _entity))
    return values


def _tag(match):
    # The browser shows बा<b>ज़ार</b> as one word, so an inline tag leaves nothing behind.
    return "" if match.group(1) and match.group(1).lower() in INLINE_TAGS else BREAK


def _entity(match):
    decoded = html.unescape(match.group(0))
    return None if decoded == match.group(0) else decoded


# ---------------------------------------------------------------- Markdown

LINK_TARGET = re.compile(r"""(?<=\])\((?:[^()\r\n"']|\([^()\r\n]*\)|"[^"]*"|'[^']*')*\)""")
LINK_REFERENCE = re.compile(r"(?<=\])\[[^\]\r\n]*\]")
LINK_DEFINITION = re.compile(r"^ {0,3}\[[^\]\r\n]+\]:[^\r\n]*", re.M)
URL = re.compile(r"""<?(?:[a-z][a-z0-9+.-]*://|www\.|mailto:)[^\s<>"'“”‘’।]+>?""", re.I)
SHORTCODE = re.compile(r"\{\{.*?\}\}", re.S)
HEADING_ID = re.compile(r"\{[#.:][^}\r\n]*\}")
HEADING_END = re.compile(r"(?:(?<=\n)|(?<=\r)|\A) {0,3}#{1,6}[ \t][^\r\n]*(\r\n|\r|\n)")


def _markdown(buffer):
    buffer = buffer.sub(LINK_TARGET, " ").sub(LINK_REFERENCE, " ").sub(LINK_DEFINITION, BREAK).sub(HEADING_ID, " ")
    ends = [(m.start(1), m.end(1), BREAK + "\n") for m in HEADING_END.finditer(buffer.text)]
    return buffer.edit(ends)


# ---------------------------------------------------------------- JSON and YAML

JSON_STRING = re.compile(r'"((?:[^"\\]|\\.)*)"([ \t\r\n]*:)?', re.S)
ESCAPE = re.compile(r"\\(?:u[dD][89abAB][0-9A-Fa-f]{2}\\u[dD][c-fC-F][0-9A-Fa-f]{2}|u[0-9A-Fa-f]{4}|U[0-9A-Fa-f]{8}|"
                    r"x[0-9A-Fa-f]{2}|\r?\n[ \t]*|.)", re.S)
SIMPLE_ESCAPES = {"n": "\n", "r": "\n", "t": "\t", "b": BREAK, "f": BREAK, "0": BREAK, "a": BREAK, "v": BREAK,
                  "e": BREAK, "_": "\u00a0", "N": "\n", "L": "\n", "P": "\n"}


def _escape(match):
    body = match.group(0)[1:]
    if body[0] in "\r\n":
        return ""
    if len(body) == 1:
        return SIMPLE_ESCAPES.get(body, body)
    if body.count("u") == 2:
        high, low = int(body[1:5], 16), int(body[7:11], 16)
        return chr(0x10000 + ((high - 0xD800) << 10) + (low - 0xDC00))
    code = int(body[1:], 16)
    return chr(code) if code < 0x110000 and not 0xD800 <= code < 0xE000 else BREAK


def _join(buffers):
    out = Buffer("", [], [])
    for buffer in buffers:
        if not buffer.text:
            continue
        out.text += buffer.text + BREAK
        out.starts += buffer.starts + buffer.starts[-1:]
        out.ends += buffer.ends + buffer.ends[-1:]
    return out


def _json(buffer):
    """Every string value on its own. Keys are not prose."""
    return [buffer.slice(*m.span(1)).sub(ESCAPE, _escape) for m in JSON_STRING.finditer(buffer.text) if not m.group(2)]


YAML_KEY = re.compile(r"""(?:"(?:[^"\\]|\\.)*"|'(?:[^']|'')*'|[^\s"'#\[\]{},|>][^\r\n#\[\]{},]*?)[ \t]*:(?=[ \t\r\n]|\Z)""")
YAML_BLOCK = re.compile(r"[|>][-+0-9]*[ \t]*(?:#[^\r\n]*)?(?=\r|\n|\Z)")
YAML_DOUBLE = re.compile(r'"((?:[^"\\]|\\.)*)"', re.S)
YAML_SINGLE = re.compile(r"'((?:[^']|'')*)'")
YAML_PLAIN = re.compile(r"[^\r\n#]+(?:(?<=\S)#[^\r\n#]*)*")
YAML_FLOW_PLAIN = re.compile(r"[^\r\n,\[\]{}#]+")
YAML_TAG = re.compile(r"[&!*][^\s,\[\]{}]*")
QUOTES = re.compile("''")


def _yaml(buffer, fields=None):
    """A small scanner for the YAML that sites use: maps, lists, quoted, plain, block and flow scalars.

    With `fields`, only the values of those keys.
    """
    text, values, at, depth = buffer.text, [], 0, 0
    keys = []  # (column, name) of the keys around this place, outermost first

    def add(value):
        if fields is None or (keys and keys[-1][1] in fields):
            values.append(value)

    indent, line_start, begin = 0, True, 0  # indent: column of the last key or dash on this line
    while at < len(text):
        char = text[at]
        if char in "\r\n":
            at, line_start = at + 1, True
            continue
        if line_start:
            indent, line_start, begin = 0, False, at
        if char in " \t\ufeff":
            at += 1
            continue
        if char == "#":
            at = _line_end(text, at)
            continue
        if char in "-?" and text[at + 1:at + 2] in ("", " ", "\t", "\r", "\n"):
            at, indent = at + 1, at - begin
            while keys and not depth and keys[-1][0] > indent:
                keys.pop()
            continue
        if text.startswith(("---", "..."), at) and text[at + 3:at + 4] in ("", " ", "\r", "\n") and at == begin:
            at += 3
            continue
        if char in "[{":
            at, depth = at + 1, depth + 1
            continue
        if depth and char in "]},:":
            at, depth = at + 1, depth - (char in "]}")
            continue
        key = YAML_KEY.match(text, at)
        if key:
            at, indent = key.end(), at - begin
            while keys and keys[-1][0] >= indent:
                keys.pop()
            keys.append((indent, _key_name(key.group(0)[:-1])))
            continue
        if char in "&!*":
            at = YAML_TAG.match(text, at).end()
            continue
        block = YAML_BLOCK.match(text, at) if not depth else None
        if block:
            end = _block_end(text, block.end(), indent)
            add(buffer.slice(block.end(), end))
            at = end
            continue
        quoted = YAML_DOUBLE.match(text, at) or YAML_SINGLE.match(text, at)
        if quoted:
            value = buffer.slice(*quoted.span(1))
            add(value.sub(ESCAPE, _escape) if char == '"' else value.sub(QUOTES, "'"))
            at = quoted.end()
            continue
        plain = (YAML_FLOW_PLAIN if depth else YAML_PLAIN).match(text, at)
        end = plain.end() if plain else at + 1
        comment = re.search(r"[ \t]#", text[at:end])
        end = at + comment.start() if comment else end
        add(buffer.slice(at, end))
        at = max(end, at + 1)
    return values


def _key_name(key):
    return key.strip().strip("\"'").lower()


TOML_KEY = re.compile(r"""(?:[\w-]+|"[^"\r\n]*"|'[^'\r\n]*')(?:[ \t]*\.[ \t]*(?:[\w-]+|"[^"\r\n]*"|'[^'\r\n]*'))*[ \t]*=""")
TOML_STRING = re.compile("|".join((
    r'"""(?P<long>(?:[^\\]|\\.)*?)"""',
    r"'''(?P<long_raw>.*?)'''",
    r'"(?P<short>(?:[^"\\\r\n]|\\.)*)"',
    r"'(?P<short_raw>[^'\r\n]*)'",
)), re.S)


def _toml(buffer, fields):
    """The strings under `fields` in a TOML block."""
    text, values, at, name = buffer.text, [], 0, ""
    while at < len(text):
        if text[at] == "#":
            at = _line_end(text, at)
            continue
        key = TOML_KEY.match(text, at)
        if key:
            at, name = key.end(), _key_name(re.split(r"\.", key.group(0)[:-1])[-1])
            continue
        string = TOML_STRING.match(text, at)
        if string:
            kind = string.lastgroup
            if name in fields:
                value = buffer.slice(*string.span(kind))
                values.append(value if kind.endswith("raw") else value.sub(ESCAPE, _escape))
            at = string.end()
            continue
        at += 1
    return values


def _line_end(text, at):
    match = NEWLINE.search(text, at)
    return match.start() if match else len(text)


def _block_end(text, at, indent):
    """End of a block scalar: the first later line that is not blank and not indented more than its key."""
    while at < len(text):
        newline = NEWLINE.match(text, at)
        start = newline.end() if newline else at
        end = _line_end(text, start)
        line = text[start:end]
        if line.strip() and len(line) - len(line.lstrip(" ")) <= indent:
            return at
        if start >= len(text):
            return len(text)
        at = end
    return at


# ---------------------------------------------------------------- reading

# Words of one phrase may be separated by spaces, one hyphen, emphasis marks or one soft line end.
JOIN = re.compile(r"[ \t\u00a0*_~]*(?:-|(?:\r\n|\r|\n)[ \t\u00a0]*)?[*_~]*")
STANDALONE_REST = re.compile(r"[\s#/*]*\Z")


def _waivers(source, code_free, line_starts):
    """{line: {word key tuples}}. A comment alone on its line covers the next line that has text."""
    result = {}
    for match in WAIVER.finditer(code_free.text):
        listed = {tuple(loose(t) for t in TOKEN.findall(w)) for w in match.group(1).split(",")} - {()}
        first, last = (_line(line_starts, code_free.starts[i]) for i in (match.start(), match.end() - 1))
        begin = line_starts[first - 1]
        until = line_starts[last] if last < len(line_starts) else len(source)
        lines = set(range(first, last + 1))
        if STANDALONE_REST.match(COMMENT.sub("", source[begin:until])):
            while last < len(line_starts):
                last += 1
                until = line_starts[last] if last < len(line_starts) else len(source)
                if not STANDALONE_REST.match(COMMENT.sub("", source[line_starts[last - 1]:until])):
                    lines.add(last)
                    break
        for line in lines:
            result.setdefault(line, set()).update(listed)
    return result


def _line(line_starts, offset):
    return bisect_right(line_starts, offset)


def read(source, format="markdown", extra_fields=()):
    """Tokens of the prose in `source`, with their source offsets, and the waivers by line.

    `extra_fields` are front-matter keys that are read besides FRONT_FIELDS.
    """
    if format not in FORMATS.values():
        raise ValueError(f"unknown format {format!r}")
    line_starts = [0] + [m.end() for m in NEWLINE.finditer(source)]
    whole, front, values, body = Buffer(source), None, [], 0
    if format == "markdown":
        fields = FRONT_FIELDS.union(name.strip().lower() for name in extra_fields)
        front, values, whole, body = _front_matter(whole, fields)
        whole = _code(whole)
    waivers = _waivers(source, _join([front, whole]) if front else whole, line_starts)
    if format in ("json", "yaml"):
        parts = _json(whole) if format == "json" else _yaml(whole)
        # A value may itself hold inline Markdown or HTML.
        whole = _code(_join(parts))
    buffer, attributes = _prose(whole, format)
    if values:
        buffer = _join([_prose(_code(value), format)[0] for value in values] + [buffer])
    if attributes:  # after the body, so that alt text never takes a first mention's gloss from it
        buffer = _join([buffer] + attributes)
    return Document(_tokens(buffer, line_starts), waivers, source, line_starts, body)


def _prose(buffer, format):
    buffer = buffer.sub(COMMENT, " ").sub(RAW_ELEMENT, _blank).sub(SHORTCODE, " ")
    if format != "html":
        buffer = _markdown(buffer)
    return buffer.sub(TAG, _tag).sub(URL, " ").sub(ENTITY, _entity), _attributes(buffer)


BRACKETS = re.compile(r"[()]|\n[ \t]*\n|" + BREAK)


def _tokens(buffer, line_starts):
    text, tokens, end = buffer.text, [], None
    spans, opened = [], None
    for match in BRACKETS.finditer(text):
        if match.group(0) == "(":
            opened = match.start() if opened is None else opened
        elif match.group(0) == ")" and opened is not None:
            spans.append((opened, match.end()))
            opened = None
        elif match.group(0) != ")":
            opened = None
    inside = 0
    for match in TOKEN.finditer(text):
        a, b = match.span()
        while inside < len(spans) and spans[inside][1] <= a:
            inside += 1
        start = buffer.starts[a]
        tokens.append(Token(
            text=match.group(0), start=start, end=buffer.ends[b - 1], line=_line(line_starts, start),
            joined=end is not None and bool(JOIN.fullmatch(text, end, a)),
            bracketed=inside < len(spans) and spans[inside][0] < a,
        ))
        end = b
    return tokens


def position(document, offset):
    """(line, column), both from 1. A byte-order mark is not counted as a column."""
    line = _line(document.line_starts, offset)
    column = offset - document.line_starts[line - 1] + 1
    return line, column - (line == 1 and document.text.startswith("\ufeff"))
