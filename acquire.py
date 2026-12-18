"""Fetch existing timed text only. Never download audio or request recognition."""

from sources import *
from urllib.parse import urlparse, parse_qs


def seed(d):
    if d.execute("select 1 from sqlite_master where name='seeded'").fetchone():
        return
    d.execute("begin immediate")
    with gzip.open(BASE / "sources.jsonl.gz", "rt") as f:
        for line in f:
            yt, ch, t, secs, part, state = json.loads(line)
            if split(ch) != part:
                raise ValueError("Channel split mismatch")
            d.execute(
                """insert or ignore into sources(yt,channel,topic,secs,split,origin,state,added,note)
            values(?,?,?,?,?,'India new','candidate',?,?)""",
                (yt, ch, t, secs, part, time.time(), state),
            )
    d.execute("create table seeded(version integer)")
    d.commit()


def choose(z):
    for kind in ["automatic_captions", "subtitles"]:
        tracks = z.get(kind) or {}
        for lang in sorted(tracks, key=lambda k: k != "en-orig"):
            if not re.fullmatch("en(-orig|-[A-Z]{2})?", lang):
                continue
            for fmt in tracks[lang]:
                u = urlparse(fmt.get("url", ""))
                if (
                    fmt.get("ext") == "json3"
                    and u.scheme == "https"
                    and (u.hostname or "").endswith(".youtube.com")
                    and "tlang" not in parse_qs(u.query, keep_blank_values=True)
                ):
                    return kind, lang, u.geturl()


def extract(doc):
    lines = []
    for e in doc["events"]:
        line = "".join(s.get("utf8", "") for s in e.get("segs", [])).strip()
        if line:
            lines.append(line)
    return " ".join(lines)


def ingest(x, text, kind, **metadata):
    yt = x["yt"]
    if not re.fullmatch("[A-Za-z0-9_-]{11}", yt):
        raise ValueError("invalid id")
    if not text.strip() or len(text.split()) < x["secs"] * 0.55:
        raise ValueError("Sparse speech")
    d = db()
    if d.execute(
        "select 1 from sources where sha=? and yt!=?", (digest(text), yt)
    ).fetchone():
        raise ValueError("Duplicate transcript")
    atomic(
        ASR / (yt + ".json"),
        dump(
            dict(
                yt=yt,
                channel=x["channel"],
                transcript=dict(text=text),
                kind=kind,
                **metadata,
            )
        ),
    )
    d.execute(
        "update sources set state='asr',note=?,sha=?,words=?,at=0,tries=0 where yt=?",
        (kind, digest(text), len(text.split()), yt),
    )


def saved(folder):
    d = db()
    for f in Path(folder).glob("*.json"):
        x = d.execute(
            "select * from sources where yt=? and state in ('candidate','skip','inspect')",
            (f.stem,),
        ).fetchone()
        if not x:
            continue
        doc = json.loads(f.read_text("utf8"))
        src = doc.get("source", doc)
        if (
            src.get("channel", x["channel"]) != x["channel"]
            or src.get("yt", x["yt"]) != x["yt"]
        ):
            raise ValueError("Source mismatch")
        t = doc["transcript"]
        if (
            not (t.get("language_code") or "en").startswith("en")
            or (t.get("confidence", 1) or 0) < 0.78
        ):
            continue
        try:
            ingest(x, t["text"], "saved")
        except ValueError as e:
            event("import", str(e))


def fetch(n):
    d = db()
    count = 0
    for _ in range(4 * n):
        if hold() or count >= n:
            break
        x = d.execute(
            """with totals as (select topic,count(*) n from sources where state not in ('candidate','skip') group by topic),
        people as (select channel,count(*) n from sources where state!='candidate' group by channel)
        select s.* from sources s left join totals t using(topic) left join people p using(channel)
        where state='candidate' and at<=? order by coalesce(t.n,0)+coalesce(p.n,0)*0.6,note!='asr',random() limit 1""",
            (time.time(),),
        ).fetchone()
        if not x:
            break
        yt = x["yt"]
        try:
            with yt_dlp.YoutubeDL(params) as client:
                z = client.extract_info(
                    "https://www.youtube.com/watch?v=" + yt, download=False
                )
                if (
                    z["id"] != yt
                    or z["channel_id"] != x["channel"]
                    or not eligible(z["title"])
                    or not track(z)
                    or abs((z.get("duration") or 0) - x["secs"]) > 10
                ):
                    raise ValueError("metadata or audio")
                option = choose(z)
                if not option:
                    raise ValueError("no original English captions")
                kind, lang, url = option
                with client.urlopen(url) as response:
                    doc = json.loads(response.read(16000000))
                text = extract(doc)
                ingest(x, text, kind, lang=lang, events=doc["events"])
                d.execute(
                    "update sources set title=?,creator=? where yt=?",
                    (z["title"], z.get("channel"), yt),
                )
                count += 1
                print("saved", yt, kind, flush=True)
        except Exception as e:
            permanent = isinstance(e, ValueError) and not isinstance(
                e, json.JSONDecodeError
            )
            blocked = re.search("(?i)403|429|blocked|captcha|sign in|forbidden", str(e))
            why = (
                str(e)[:50]
                if permanent
                else "Access unavailable"
                if blocked
                else type(e).__name__
            )
            state = (
                "skip" if permanent else "inspect" if x["tries"] >= 3 else "candidate"
            )
            d.execute(
                "update sources set state=?,note=?,at=?,tries=tries+1 where yt=?",
                (state, why, time.time() + 600, yt),
            )
            print(yt, why, flush=True)
            if blocked:
                break
        time.sleep(1.4)
    return count
