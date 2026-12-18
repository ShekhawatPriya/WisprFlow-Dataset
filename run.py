"""Single coordinator. Each command is safe to restart between jobs."""

from acquire import seed, fetch, saved, discover
from voice_worker import *
from jobs import setup, submit, api, Pending, MODEL
from release import publish
import argparse, concurrent.futures


def advance(d, n):
    if hold():
        return []
    for state, act in [
        ("proof", lambda x: check([x])),
        ("edited", lambda x: review([x])),
        ("raw", edit),
    ]:
        for x in d.execute(
            "select * from pairs where state=? and flag=0 order by id limit ?",
            (state, n),
        ).fetchall():
            try:
                act(x)
            except Pending:
                pass
    if (
        d.execute(
            "select count(*) from pairs where state in ('raw','edited','proof')"
        ).fetchone()[0]
        < 3 * n
    ):
        for x in d.execute(
            "select yt from sources where state='asr' order by added,yt limit ?", (n,)
        ).fetchall():
            try:
                segment(x[0])
            except Pending:
                pass
    return d.execute(
        "select * from jobs where result is null order by case stage when 'proof' then 0 when 'review' then 1 when 'format' then 2 when 'gate' then 3 else 4 end, created limit ?",
        (n,),
    ).fetchall()


def status(d):
    for table in ("sources", "pairs"):
        print(
            table,
            dict(d.execute("select state,count(*) from " + table + " group by state")),
        )
    print(
        "pending",
        dict(
            d.execute(
                "select stage,count(*) from jobs where result is null group by stage"
            )
        ),
    )
    print("paused", hold(), "work", ROOT)
    if (ROOT / "exports/status.json").exists():
        print((ROOT / "exports/status.json").read_text())


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "action",
        choices=[
            "start",
            "next",
            "submit",
            "fetch",
            "import",
            "restore",
            "discover",
            "status",
            "pause",
            "resume",
            "export",
            "api",
        ],
    )
    p.add_argument("path", nargs="?")
    p.add_argument("-n", type=int, default=4)
    p.add_argument("--rounds", type=int, default=1)
    args = p.parse_args()
    cmd = args.action
    n = args.n
    if n < 1 or args.rounds < 1:
        p.error("positive limits required")
    if cmd == "pause":
        (ROOT / "paused").touch()
        return
    if cmd == "resume":
        (ROOT / "paused").unlink(missing_ok=True)
        return
    import filelock

    with filelock.FileLock(str(ROOT / "run.lock"), timeout=1):
        init()
        d = db()
        setup(d)
        init_proof(d)
        seed(d)
        if cmd == "status":
            status(d)
            return
        if hold() and cmd != "export":
            print("Paused")
            return
        if cmd == "restore":
            from saved_archive import restore, ARCHIVE

            restore(d, args.path or ROOT / ARCHIVE)
        if cmd == "import":
            saved(args.path)
        if cmd == "discover":
            discover()
        if cmd == "fetch":
            fetch(n)
        if cmd == "submit":
            for line in Path(args.path).read_text("utf8").splitlines():
                x = json.loads(line)
                submit(x["key"], x["model"], x["result"])
        if cmd in ("start", "next", "submit", "api"):
            for _ in range(args.rounds if cmd == "api" else 1):
                if hold():
                    break
                for step in range(6):
                    batch = advance(d, n)
                    if batch:
                        break
                    if (
                        not d.execute(
                            "select 1 from pairs where state in ('raw','edited','proof')"
                        ).fetchone()
                        and not d.execute(
                            "select 1 from sources where state='asr'"
                        ).fetchone()
                    ):
                        print(
                            "No queued speech. Restore the private archive before continuing."
                        )
                        break
                if cmd != "api":
                    atomic(
                        ROOT / "tasks.jsonl",
                        "".join(
                            dump(
                                dict(
                                    key=x["key"],
                                    model=MODEL,
                                    stage=x["stage"],
                                    system=x["prompt"],
                                    input=json.loads(x["body"]),
                                )
                            )
                            + "\n"
                            for x in batch
                        ),
                    )
                    print("tasks", len(batch))
                    break
                if not batch:
                    break
                with concurrent.futures.ThreadPoolExecutor(min(n, 12)) as pool:
                    list(pool.map(api, batch))
            if cmd == "api":
                advance(d, n)
        if cmd in ("start", "submit", "next", "export", "api"):
            publish(d)
        status(d)


if __name__ == "__main__":
    main()
