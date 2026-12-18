from voice_core import *
import difflib
from voice_layout import (
    numbers_ok,
    signals,
    collapse_for_checks,
    layout_error,
    list_spacing,
)


def local(raw, clean):
    if re.search(
        r"(?i)^next[, :]+(?:question|what|how|explain)|\binterviewers? expect|\bin interviews,|\bas (?:you|we) can see (?:here|on)|\bprevious video\b",
        raw,
    ):
        return "Serial lesson or screen reference"
    if len(re.findall(r"(?i)\bright\?|\bokay,|\byou know,", clean)) >= 3 or re.search(
        r"(?i)problems which are facing|called as microservices", clean
    ):
        return "Unresolved speech repair"
    if (
        not clean
        or clean != clean.strip()
        or re.search(
            r"(?i)^(here is (the|your) (clean|format)|cleaned[_ ]output:)|\x00|\x60{3}|[;—]|\*\*",
            clean,
        )
    ):
        return "Unexpected output format"
    if not 0.46 <= len(clean) / len(raw) <= 1.35:
        return "Large change in length"
    if not numbers_ok(raw, clean):
        return "Check numbers"
    issue = layout_error(raw, clean)
    if issue:
        return issue
    critical = set(signals(raw, clean)) & {
        "condition",
        "question",
        "video",
        "prior context",
        "missed edit",
    }
    if critical:
        return "Check " + ", ".join(sorted(critical))

    def neg(t):
        return len(
            re.findall(
                r"(?i)\b(?:not|never|no|without|unless|except|cannot)\b|n['’]t\b", t
            )
        )

    if neg(raw) != neg(clean) and neg(collapse_for_checks(raw)) != neg(clean):
        return "Check negatives"

    def terms(t):
        return set(
            re.findall(
                r"\b(?:[a-z]+[A-Z]\w+|\w+_\w+|\w+\.(?:py|js|ts|json|html|txt|csv))\b", t
            )
        )

    if terms(raw) != terms(clean):
        return "Check identifiers"
    tokens = lambda x: re.findall(r"\w+", x.casefold())
    a, b = tokens(raw), tokens(clean)
    if raw.endswith("?") and clean.endswith("?"):
        core = re.sub(r"(?i)^(?:okay,? |so |let's start with, |you know, )+", "", raw)
        core = tokens(re.sub(r"(?i)\b(?:uh|um)\b", "", core))
        if core == b:
            a = core
    if not b or difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() < 0.67:
        return "Extensive rewrite"
    if len(set(b) - set(a)) > max(3, 0.13 * len(b)):
        return "New wording"
    return ""


def edit(row):
    g, grid = ask("gate", row["raw"], row["id"])
    if g["standalone"] is not True:
        db().execute(
            "update pairs set clean=null,reason=?,state='held',tries=0,at=? where id=?",
            (
                "Standalone gate · " + str(g.get("reason", ""))[:300],
                time.time(),
                row["id"],
            ),
        )
        return
    out, rid = ask("format", row["raw"], row["id"])
    if out == {"reject": True}:
        clean = None
        why = "Editor declined"
    else:
        if set(out) != {"cleaned_output"} or not isinstance(out["cleaned_output"], str):
            raise Retry("shape")
        clean = list_spacing(out["cleaned_output"])
        why = local(row["raw"], clean)
    db().execute(
        "update pairs set clean=?,editor=?,reason=?,state=?,tries=0,at=? where id=?",
        (clean, rid, why, "held" if why else "edited", time.time(), row["id"]),
    )


def review(rows):
    data = [[x["id"], x["raw"], x["clean"]] for x in rows]
    res, rid = ask("review", data, ",".join(str(x["id"]) for x in rows))
    vs = res["reviews"]
    if [v[0] for v in vs] != [x[0] for x in data] or any(
        len(v) != 3
        or v[1] not in ("pass", "reject")
        or not isinstance(v[2], str)
        or not v[2].strip()
        for v in vs
    ):
        raise Retry("review shape")
    d = db()
    d.execute("begin immediate")
    for i, v, r in vs:
        d.execute(
            "update pairs set state=?,reason=?,reviewer=?,done=? where id=?",
            ("ready" if v == "pass" else "held", r[:400], rid, time.time(), i),
        )
    d.commit()


def init_proof(d):
    d.executescript("""
    create table if not exists proof(id integer primary key,request,reason,tries integer default 0,after real default 0);
    create trigger if not exists await_proof after update of state on pairs
    when new.state='ready' and not exists(select 1 from proof where id=new.id and request is not null and reason='ok')
    begin update pairs set state='proof' where id=new.id; end;
    update pairs set state='proof' where state='ready' and not exists(select 1 from proof where proof.id=pairs.id and request is not null and reason='ok');
    update pairs set state='proof' where state='proofreading';
    """)


def check(rows):
    d = db()
    ids = [x["id"] for x in rows]
    if rows:
        o, rid = ask(
            "proof", [[x["id"], x["clean"]] for x in rows], ",".join(map(str, ids))
        )
        vs = o["checks"]
        if [v[0] for v in vs] != ids or any(
            len(v) != 2 or not isinstance(v[1], str) or not v[1].strip() for v in vs
        ):
            raise Retry("proof shape")
        d.execute("begin immediate")
        for i, verdict in vs:
            reason = verdict.strip()[:250]
            if reason.lower() == "ok":
                reason = "ok"
            d.execute(
                "insert or replace into proof(id,request,reason) values(?,?,?)",
                (i, rid, reason),
            )
            if reason == "ok":
                d.execute(
                    "update pairs set state='ready',done=? where id=?", (time.time(), i)
                )
            else:
                d.execute(
                    "update pairs set state='held',reason=? where id=?",
                    ("Writing check · " + reason, i),
                )
        d.commit()
