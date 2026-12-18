"""Durable, content-addressed model jobs. No implicit model or provider fallback."""

from voice_core import *
from prompts import PROMPTS

MODEL = "claude-sonnet-5-5"


class Pending(Exception):
    pass


def setup(d):
    d.execute(
        """create table if not exists jobs(key primary key,stage,ref,prompt,body,result,model,mode,created,attempts default 0)"""
    )


def request(stage, data, ref):
    prompt = PROMPTS[stage]
    key = sha(dump([MODEL, stage, ref, prompt, data]))
    d = db()
    d.execute(
        "insert or ignore into jobs(key,stage,ref,prompt,body,created) values(?,?,?,?,?,?)",
        (key, stage, ref, prompt, dump(data), time.time()),
    )
    row = d.execute("select * from jobs where key=?", (key,)).fetchone()
    if row["result"] is None:
        raise Pending
    if row["model"] != MODEL:
        raise ValueError("Model mismatch")
    return json.loads(row["result"]), key


def validate(stage, data, obj):
    if type(obj) != dict:
        raise ValueError("expected object")
    if stage == "segment":
        if set(obj) != {"spans"} or type(obj["spans"]) != list:
            raise ValueError("spans")
        last = data[0][0] - 1
        for a, b in obj["spans"]:
            if type(a) != int or type(b) != int or not last < a <= b <= data[-1][0]:
                raise ValueError("bounds")
            last = b
    elif stage == "gate":
        if (
            type(obj.get("standalone")) != bool
            or not isinstance(obj.get("reason"), str)
            or not obj["reason"].strip()
        ):
            raise ValueError("gate")
    elif stage == "format":
        if set(obj) == {"reject"} and obj["reject"] is True:
            return
        if set(obj) != {"cleaned_output"} or type(obj["cleaned_output"]) != str:
            raise ValueError("edit")
    else:
        field = "reviews" if stage == "review" else "checks"
        rows = obj.get(field)
        if type(rows) != list or len(rows) != 1 or type(rows[0]) != list:
            raise ValueError(field)
        r = rows[0]
        if (
            len(r) != (3 if field == "reviews" else 2)
            or type(r[0]) != int
            or r[0] != data[0][0]
            or type(r[-1]) != str
            or not r[-1].strip()
        ):
            raise ValueError("decision")
        if field == "reviews" and r[1] not in ("pass", "reject"):
            raise ValueError("vote")


def submit(key, model, result, mode="duet", tokens=0):
    if model != MODEL:
        raise ValueError("Only " + MODEL)
    d = db()
    x = d.execute(
        "select * from jobs where key=? and result is null", (key,)
    ).fetchone()
    if not x:
        raise ValueError("Unknown or completed job")
    validate(x["stage"], json.loads(x["body"]), result)
    d.execute("begin immediate")
    if not d.execute(
        "update jobs set result=?,model=?,mode=? where key=? and result is null",
        (dump(result), model, mode, key),
    ).rowcount:
        raise ValueError("already done")
    d.execute(
        "insert into calls(t,stage,ref,model,tokens,outcome,request,version) values(?,?,?,?,?,?,?,?)",
        (time.time(), x["stage"], x["ref"], model, tokens, mode, key, sha(x["prompt"])),
    )
    d.commit()


def api(x):
    token = os.environ["ANTHROPIC_API_KEY"]
    for attempt in range(4):
        if hold():
            return
        r = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": token, "anthropic-version": "2023-06-01"},
            json=dict(
                model=MODEL,
                system=x["prompt"],
                messages=[dict(role="user", content=x["body"])],
                max_tokens=16000,
            ),
            timeout=(15, 300),
            allow_redirects=False,
        )
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(max(2 ** (attempt + 2), int(r.headers.get("retry-after") or 0)))
            continue
        r.raise_for_status()
        obj = r.json()
        if obj["model"] != MODEL:
            raise RuntimeError("Unexpected model, stopping")
        if obj["stop_reason"] != "end_turn":
            raise RuntimeError("Incomplete model response")
        text = "".join(b["text"] for b in obj["content"] if b["type"] == "text")
        try:
            submit(
                x["key"],
                obj["model"],
                json.loads(text),
                "api",
                obj["usage"]["output_tokens"],
            )
            return
        except (ValueError, TypeError):
            event("Invalid response", x["key"])
    raise RuntimeError("Retry limit, job retained")
