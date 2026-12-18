"""Identify formatting, protect factual digits and surface review candidates."""

import re, collections

KINDS = {
    "bullets": r"(?m)^[ \t]*[-*•][ \t]+(?=\S)",
    "numbered": r"(?m)^[ \t]*\d+[.)][ \t]+(?=\S)",
    "letters": r"(?m)^[ \t]*[A-Za-z][.)][ \t]+(?=\S)",
    "parentheses": r"\([^()\n]+\)",
    "brackets": r"\[[^\]\n]+\]|\{[^{}\n]+\}|<[a-zA-Z][^<>\n]*>",
    "code": r"\x60[^\x60\n]+\x60",
    "paragraphs": r"\n\s*\n",
}


def styles(t):
    return [
        k
        for k, p in KINDS.items()
        if len(re.findall(p, t))
        >= (2 if k in ("bullets", "numbered", "letters") else 1)
    ]


def list_spacing(text):
    # Insert only whitespace, only before a list introduced by a colon.
    return re.sub(
        r"(?m):\n(?=(?:[-*•]|\d+[.)]|[a-zA-Z][.)]) [^\n]+\n(?:[-*•]|\d+[.)]|[a-zA-Z][.)]) )",
        ":\n\n",
        text,
    )


def layout_error(raw, clean):
    prose = re.sub(KINDS["code"], "CODE", clean)
    if chr(96) in prose:
        return "Empty or unfinished inline code"
    stack = []
    matching = {")": "(", "]": "[", "}": "{"}
    for char in prose:
        if char in "([{":
            stack.append(char)
        if char in matching and (not stack or stack.pop() != matching[char]):
            return "Mismatched brackets"
    if stack:
        return "Unclosed bracket"
    if re.search(r"\b[a-zA-Z]\w*_\w+\b", prose):
        return "Check unmarked identifier"
    letters = [v.strip()[:-1] for v in re.findall(KINDS["letters"], clean)]
    if len(letters) >= 2 and any(
        not re.search(r"\b" + v + r"\b", raw) for v in letters
    ):
        return "Letter label missing from speech"
    for block in clean.split("\n\n"):
        for kind in ("letters", "numbered"):
            labels = [v.strip()[:-1] for v in re.findall(KINDS[kind], block)]
            if len(labels) < 2:
                continue
            if kind == "numbered":
                if list(map(int, labels)) != list(range(1, len(labels) + 1)):
                    return "Check step order"
            else:
                if any(ord(b) != ord(a) + 1 for a, b in zip(labels, labels[1:])):
                    return "Check letter order"
    return ""


def remove_numbers(s):
    # Only the line labels of a complete consecutive list may be ignored.
    pat = r"(?m)^[ \t]*(\d{1,3})[.)][ \t]+(?=\S)"
    marks = [int(i) for i in re.findall(pat, s)]
    if len(marks) < 2 or marks != list(range(1, len(marks) + 1)):
        return s
    return re.sub(pat, "", s)


def collapse_for_checks(raw):
    # For comparisons only. The saved speech and the model inputs are untouched.
    raw = re.sub(r"(?i)\b([a-z]+n['’]t)(?:,? +(?:u[mh],? +)?|- +)\1\b", r"\1", raw)
    raw = re.sub(
        r"(?i)\b((?:i|we|they|he|she|you|it) (?:am|are|is|was|were|do|does|did|have|has|will|would|can|could) not)- +\1\b",
        r"\1",
        raw,
    )
    raw = re.sub(r"(?i)\b(\d+ to \d+), +\1\b", r"\1", raw)
    raw = re.sub(
        r"(?i)\b((?:at least|at most|exactly) \d+(?: [a-z]+){1,4})- ((?:where )?you need to have )\1\b",
        r"\2\1",
        raw,
    )
    raw = re.sub(
        r"(?i)\b(\d+(?:\.\d+)? (?:seconds?|minutes?|hours?|days?|weeks?|months?|years?)),\s+(?:in|for|at|after|within|every) \1\b",
        r"\1",
        raw,
    )
    return re.sub(
        r"(?i)\b((?:[\w'’]+ ){0,2}(?:not|never|without|cannot|[\w]+n['’]t)(?: [\w'’]+){1,3})[, ]+\1\b",
        r"\1",
        raw,
    )


def numbers_ok(raw, clean):
    def num(t):
        return collections.Counter(
            re.findall(r"\d+(?:\.\d+)?", re.sub(r"(?<=\d),(?=\d{3}\b)", "", t))
        )

    if num(raw) == num(clean) or num(collapse_for_checks(raw)) == num(
        remove_numbers(clean)
    ):
        return True
    # Only a digit rendered in words before the same ordinary count noun.
    words = (
        "zero one two three four five six seven eight nine ten eleven twelve".split()
    )
    noun = r"(?:years?|months?|weeks?|days?|hours?|minutes?|seconds?|things?|steps?|parts?|people|items?)"

    def counts(t):
        return re.sub(
            r"(?i)\b(" + "|".join(words) + r") (?=" + noun + r"\b)",
            lambda m: str(words.index(m[1].lower())) + " ",
            t,
        )

    if (
        num(counts(raw)) == num(counts(remove_numbers(clean)))
        and counts(clean) != clean
    ):
        # Check the sequence and associated noun too, including existing spelled counts.
        def anchored(t):
            return re.findall(r"\b\d+ " + noun + r"\b", counts(t).lower())

        if anchored(raw) == anchored(clean) and re.findall(
            r"\d+(?:\.\d+)?", counts(raw)
        ) == re.findall(r"\d+(?:\.\d+)?", counts(remove_numbers(clean))):
            return True
    source = re.sub(
        r"(?i)\b(?:point|step|option|number|item)\s+#?(\d{1,3})\b(?=\s*[:,.)])",
        r"\1",
        raw,
    )
    return num(remove_numbers(source)) == num(remove_numbers(clean))


def signals(raw, clean):
    r = raw.lower()
    c = clean.lower()
    flags = []
    # A cut-off discourse marker with no object, immediately abandoned before
    # a fresh sentence. Do not ignore an exception with an actual condition.
    r = re.sub(
        r"(?<=\. )(?:so )?except[-—] (?:i mean|sorry), (?=of course |actually )", "", r
    )
    layout = styles(clean)
    if not set(layout).intersection(("bullets", "numbered", "letters")):
        if (
            re.search(
                r"\b(?:first(?:ly)?|one is)\b.{1,1200}\b(?:second(?:ly)?|two is|finally)\b|\b(?:two|three|four|five|several|multiple|[2-9]) (?:questions|steps|options|points|changes|reasons|things|ways|parts|types|phases|kinds|stages)\b",
                r,
                re.S,
            )
            or raw.count("?") >= 3
        ):
            flags.append("list")
    if "parentheses" not in layout and re.search(
        r"\b(?:also (?:called|known)|in other words|which stands for|abbreviated|that is to say|also referred|short for|aka)\b",
        r,
    ):
        flags.append("aside")
    if "code" not in layout and re.search(
        r"\b(?:[a-z]+[A-Z]\w+|\w+_\w+|\w+\.(?:py|ts|js|jsx|tsx|json|toml|cpp|html))\b",
        raw,
    ):
        flags.append("literal")
    if len(clean.split()) > 155 and "\n" not in clean:
        flags.append("dense")
    if re.search(r"(?i)\b(?:uhm*|umm+|uh|erm)\b|(?i:\b(\w+)\s+\1\b)", clean):
        flags.append("repeat")
    if re.search(
        r"^(?:like i (?:said|told)|as (?:i|we) (?:said|discussed|mentioned)|the (?:first|second|next|last) (?:one|part|thing) (?:is|to)|coming back to|in the (?:last|previous) video)",
        c,
    ):
        flags.append("prior context")
    if re.search(
        r"(?i)\b(?:subscribe|sponsor|link (?:in (?:the |my )?(?:description|comments?|bio|show notes)|below)|description below|on (?:my|your|the) screen|as you can see here|in this video|thanks for watching)\b",
        raw,
    ):
        flags.append("video")
    if re.search(
        r"\b(?:unless|until|except|only if|as long as|provided that|instead of|at least|at most|without)\b",
        r,
    ):
        for term in (
            "unless",
            "until",
            "except",
            "only if",
            "as long as",
            "provided that",
            "instead of",
            "at least",
            "at most",
            "without",
        ):
            if re.search(r"\b" + term + r"\b", r) and not re.search(
                r"\b" + term + r"\b", c
            ):
                flags.append("condition")
                break
    if (
        raw.rstrip().endswith("?")
        and not clean.rstrip('"” \n').endswith("?")
        and not re.search(r"(?i),\s*(?:right|okay|ok)\?\s*$", raw)
    ):
        flags.append("question")
    if (
        re.search(r"\b(?:um|uh|sorry|i mean|actually no|scratch that)\b", r)
        and raw == clean
    ):
        flags.append("missed edit")
    return flags
