"""Import the private Voice-15 transfer without extracting arbitrary ZIP paths."""

from pathlib import Path
from zipfile import ZipFile
from collections import Counter
import json, re, hashlib
from voice_core import ASR, digest, atomic, dump, sha

ARCHIVE = "Voice15-Saved-Transcripts.zip"
CHECKSUM = "aedeaedd0e5bb08df895a7aa6cb593fecc6d908868970602911c49d3a0c73516"


def restore(d, path):
    path = Path(path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != CHECKSUM:
        raise ValueError("Wrong or incomplete Voice-15 archive")
    if d.execute(
        "select 1 from sources where state in ('asr','split') and note!='saved'"
    ).fetchone():
        raise ValueError(
            "Keep the caption run separate. Use a fresh OWF_VOICE_DIR for saved speech."
        )
    counts = Counter()
    with ZipFile(path) as z:
        index = dict(
            line.split("\t") for line in z.read("text-sha256.tsv").decode().splitlines()
        )
        d.execute("create index if not exists source_hash on sources(sha)")
        d.execute("begin immediate")
        try:
            for name, expected in index.items():
                if not name.startswith("01-pending/"):
                    continue
                yt = Path(name).stem
                if not re.fullmatch("[A-Za-z0-9_-]{11}", yt):
                    raise ValueError("bad ID")
                x = d.execute("select * from sources where yt=?", (yt,)).fetchone()
                doc = json.loads(z.read(name))
                text = doc["transcript"]["text"]
                if (
                    not x
                    or doc["source"] != {"yt": yt, "channel": x["channel"]}
                    or sha(text) != expected
                ):
                    raise ValueError("source mismatch " + yt)
                target = ASR / (yt + ".json")
                if x["state"] in ("split", "asr"):
                    if (
                        sha(json.loads(target.read_text("utf8"))["transcript"]["text"])
                        != expected
                    ):
                        raise ValueError("existing transcript mismatch " + yt)
                    counts["already loaded"] += 1
                    continue
                sig = digest(text)
                if d.execute("select 1 from sources where sha=?", (sig,)).fetchone():
                    counts["duplicate"] += 1
                    continue
                atomic(target, dump(doc))
                d.execute(
                    "update sources set state='asr',note='saved',sha=?,words=?,at=0,tries=0 where yt=?",
                    (sig, len(text.split()), yt),
                )
                counts["loaded"] += 1
            d.commit()
        except Exception:
            d.rollback()
            raise
    print("Pending transcript import", dict(counts))
