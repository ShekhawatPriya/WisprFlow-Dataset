from voice_worker import *
import voice_quality, collections


def row(r, c):
    return dict(raw_transcript=r, cleaned_output=c)


def publish(d):
    OUT = ROOT / "exports"
    OUT.mkdir(exist_ok=True)
    real = []
    test = []
    index = []
    seen = set()
    near = collections.defaultdict(list)
    rejects = []
    for x in d.execute("""select p.*,s.creator,s.channel,s.origin,s.split,s.topic,s.note from pairs p join sources s using(yt)
        where p.state='ready' and p.flag=0 order by p.id"""):
        i = x["id"]
        r = x["raw"]
        c = x["clean"]
        sig = digest(c)
        why = local(r, c) or voice_quality.failure(x)
        if x["digest"] in seen or sig in seen:
            why = "Duplicate text"
        if not x["editor"] or not x["reviewer"] or x["editor"] == x["reviewer"]:
            why = "Review evidence missing"
        from jobs import MODEL

        evidence = d.execute(
            "select j.stage from jobs j where j.model=? and j.result is not null and j.key in (?,?,(select request from proof where id=? and reason='ok'))",
            (MODEL, x["editor"], x["reviewer"], i),
        )
        if {r[0] for r in evidence} != {"format", "review", "proof"}:
            why = "Missing proof"
        if re.search(
            r"(?i)<\||<think>|https?://|\S+@\S+\.|[0-9]{9,}|[0-9a-f]{32}", r + " " + c
        ):
            why = "Check private or reserved text"
        words = re.findall(r"\w+", c.casefold())
        grams = set(zip(words, words[1:], words[2:], words[3:], words[4:]))
        if len(grams) >= 8:
            # Sample rare anchors, then compare full five-word sets.
            anchors = sorted(grams, key=lambda a: sha(" ".join(a)))[:6]
            if any(
                len(grams & prev) > 0.78 * len(grams | prev)
                for a in anchors
                for prev in near[a]
            ):
                why = "Similar passage"
            if not why:
                for a in anchors:
                    near[a].append(grams)
        if why:
            rejects.append((why, i))
            continue
        seen.update([x["digest"], sig])
        item = row(r, c)
        if x["split"] == "train":
            real.append((i, item))
        else:
            test.append((i, item))
        index.append(
            dict(
                id=i,
                yt=x["yt"],
                start=x["a"],
                end=x["b"],
                source=x["note"],
                channel=x["channel"],
                split=x["split"],
                topic=x["topic"],
                hash=x["digest"],
            )
        )
    d.executemany(
        "update pairs set state='held',reason=? where id=? and state='ready'", rejects
    )
    random.Random(152).shuffle(real)

    def save(name, seq):
        atomic(OUT / name, "".join(dump(x) + "\n" for x in seq))

    save("real.jsonl", (x for i, x in real))
    save("evaluation.jsonl", (x for i, x in test))

    save("source-index.jsonl", index)
    atomic(
        OUT / "status.json",
        dump(dict(at=time.time(), real=len(real), evaluation=len(test))),
    )
    voice_quality.report(d)
