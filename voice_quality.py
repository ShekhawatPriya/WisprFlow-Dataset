"""Local checks for all releases. Blind to personal or training history."""

from voice_core import *
from voice_layout import *
from functools import lru_cache


@lru_cache(maxsize=8)
def original(yt):
    return read(yt)


@lru_cache(maxsize=70000)
def checked_span(yt, a, b, digest_raw):
    return sha(original(yt)[a:b]) == digest_raw


def failure(x):
    raw = x["raw"]
    clean = x["clean"]
    if not checked_span(x["yt"], x["a"], x["b"], sha(raw)):
        return "Source span mismatch"
    if (
        re.search(r"(?i)(?:useclient|use server|useserver)\x60? directive", clean)
        and "Next.js" in raw
    ):
        return "Check exact directive against recognition"
    if re.search(
        r"\b[A-Z]{2,}, (?:if you don.t already know|by the way), (?:the )?[A-Z][\w ]+ is ",
        clean,
    ):
        return "Ambiguous acronym expansion"
    if re.search(
        r"(?i)\b(?:the next part to it|what you see on the screen|this particular slide|as shown (?:here|above|below)|previous (?:episode|lesson|lecture|tutorial)|as I showed you|sponsor of this video|like and subscribe)\b",
        clean,
    ):
        return "Needs earlier context"
    if re.search(
        r"(?i)^of course (?:you|we) can do that, but|^but in the start you mentioned|^as I said earlier|^as mentioned earlier",
        clean,
    ):
        return "Reference to missing context"
    if re.search(
        r"(?i)^(?:and |so |now )?(?:the first way to do it|option [2-9] (?:would be|is)|next up would be|another pushback is|next,? we talk about|the (?:second|third) (?:reason|thing|way) (?:why|is))\b",
        raw,
    ):
        return "Dependent part of a longer explanation"
    if re.search(
        r"(?i)\b(?:then only I need to|whatever the small components are created|whatever the data that we are passing)\b",
        clean,
    ):
        return "Awkward clause remains"
    if re.search(r"(?i)\b(?:uh+|umm+|erm+)\b", clean):
        return "Residual hesitation"
    if re.search(
        r"(?i)\b(?:the the|to to|and and|we we|you you|is is|can can)\b", clean
    ):
        return "Check repeated words"
    if len(clean.split()) >= 240 and "\n" not in clean:
        return "Dense unbroken output"
    if (
        re.search(
            r"(?i)\b(?:bullet points|numbered list|in the following order)\b", raw
        )
        and re.search(r"(?i)\bfirst\b", raw)
        and re.search(r"(?i)\bsecond\b", raw)
        and not set(styles(clean)) & {"bullets", "numbered", "letters"}
    ):
        return "Explicit enumeration lost"
    if (
        re.sub(r"(?i),\s*(right|okay|ok)\?", "", raw).count("?") >= 2
        and "?" not in clean
    ):
        return "All questions disappeared"
    if clean.count(chr(96)) % 2 or any(
        clean.count(a) != clean.count(b)
        for a, b in [("(", ")"), ("[", "]"), ("{", "}")]
    ):
        return "Check paired punctuation"
    if re.search(
        r"(?i)\b(?:without|unless|at most|at least|only if)\b", raw
    ) and "condition" in signals(raw, clean):
        return "Check conditions"
    return ""


def batch_summary(rows):
    flags = collections.Counter()
    layout = collections.Counter()
    for r in rows:
        flags.update(signals(r["raw"], r["clean"]))
        layout.update(styles(r["clean"]))
    return dict(
        rows=len(rows),
        layout=dict(layout),
        inspect=dict(flags),
        unchanged=sum(r["raw"] == r["clean"] for r in rows),
    )


def report(d):
    rows = d.execute(
        "select id,raw,clean from pairs where state='ready' and flag=0 order by done desc limit 500"
    ).fetchall()
    drafts = d.execute(
        "select id,raw,clean from pairs where clean is not null order by at desc limit 500"
    ).fetchall()
    warnings = []
    for block in (rows[:100], rows):
        if len(block) not in (100, 500):
            continue
        summary = batch_summary(block)
        if summary["inspect"].get("list", 0) >= 8 and not any(
            summary["layout"].get(k) for k in ("bullets", "numbered", "letters")
        ):
            warnings.append("Several possible lists but none formatted")
        if summary["inspect"].get("aside", 0) >= 6 and not summary["layout"].get(
            "parentheses"
        ):
            warnings.append("Check missed asides")
        if summary["unchanged"] > 0.35 * len(block):
            warnings.append("Many unchanged examples")
        if summary["inspect"].get("dense", 0) > 0.1 * len(block):
            warnings.append("Check long paragraphs")
    misses = [
        (r["id"], signals(r["raw"], r["clean"]))
        for r in rows
        if signals(r["raw"], r["clean"])
    ]
    atomic(
        ROOT / "coverage.json",
        dump(
            dict(
                at=time.time(),
                latest100=batch_summary(rows[:100]),
                latest500=batch_summary(rows),
                drafts=batch_summary(drafts),
                candidates=misses,
                warnings=sorted(set(warnings)),
            )
        ),
    )
