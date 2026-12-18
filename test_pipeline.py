"""Offline fixtures only. Run in a fresh interpreter with python -m unittest."""

import os, tempfile, unittest

tmp = tempfile.TemporaryDirectory()
os.environ["OWF_VOICE_DIR"] = tmp.name
from run import *
from acquire import ingest, choose, split, extract
from jobs import validate
from unittest.mock import patch, Mock


class Pipeline(unittest.TestCase):
    def setUp(self):
        init()
        self.d = d = db()
        setup(d)
        init_proof(d)
        for table in ("jobs", "pairs", "proof", "sources", "calls"):
            d.execute("delete from " + table)
        self.raw = "Please send the revised report to the whole team before Friday."
        d.execute(
            "insert into sources(yt,channel,split,state,secs,origin) values('AAAAAAAAAAA','example','train','candidate',5,'India new')"
        )
        ingest(d.execute("select * from sources").fetchone(), self.raw, "saved")

    def step(self, stage, obj):
        task = advance(self.d, 1)[0]
        self.assertEqual(stage, task["stage"])
        self.assertEqual(task["key"], advance(db(), 1)[0]["key"])
        submit(task["key"], MODEL, obj)

    def prepare(self):
        self.step("segment", {"spans": [[0, 0]]})
        advance(self.d, 1)
        self.step("gate", {"standalone": True, "reason": "complete"})
        self.step("format", {"cleaned_output": self.raw})
        advance(self.d, 1)
        self.step("review", {"reviews": [[1, "pass", "faithful"]]})
        advance(self.d, 1)
        publish(self.d)
        self.assertEqual("", (ROOT / "exports/real.jsonl").read_text())

    def test_release(self):
        self.prepare()
        self.step("proof", {"checks": [[1, "ok"]]})
        advance(self.d, 1)
        publish(self.d)
        self.assertEqual(
            json.loads((ROOT / "exports/real.jsonl").read_text())["raw_transcript"],
            self.raw,
        )
        self.d.execute("update pairs set flag=1")
        publish(self.d)
        self.assertEqual("", (ROOT / "exports/real.jsonl").read_text())

    def test_reject(self):
        self.prepare()
        self.step("proof", {"checks": [[1, "fragment"]]})
        advance(self.d, 1)
        self.assertEqual(
            "held", self.d.execute("select state from pairs").fetchone()[0]
        )

    def test_api(self):
        job = advance(self.d, 1)[0]
        response = Mock(status_code=200)
        response.json.return_value = dict(model="other", stop_reason="end_turn")
        with (
            patch.dict(os.environ, ANTHROPIC_API_KEY="fixture"),
            patch("requests.post", return_value=response) as post,
        ):
            with self.assertRaises(RuntimeError):
                api(job)
            self.assertEqual(
                post.call_args.kwargs["json"]["model"], "claude-sonnet-5-5"
            )
        with self.assertRaises(ValueError):
            submit(job["key"], "other", {"spans": []})
        with self.assertRaises(ValueError):
            submit(job["key"], MODEL, {"spans": [[0, 2]]})
        with self.assertRaises(ValueError):
            validate("review", [[1]], {"reviews": [[2, "pass", "ok"]]})

    def test_caption(self):
        fmt = {"ext": "json3", "url": "https://www.youtube.com/api/timedtext?tlang=en"}
        z = {"automatic_captions": {"en": [fmt]}}
        self.assertIsNone(choose(z))
        fmt["url"] = "https://www.youtube.com/api/timedtext?lang=en"
        self.assertEqual(choose(z)[1], "en")
        self.assertEqual(
            extract(
                {"events": [{"segs": [{"utf8": "Hi"}]}, {"segs": [{"utf8": "there"}]}]}
            ),
            "Hi there",
        )
        self.assertTrue(local("Please bring 17 copies.", "Please bring 15 copies."))

    def test_manifest(self):
        self.d.execute("drop table if exists seeded")
        self.d.execute("delete from sources")
        seed(self.d)
        seed(self.d)
        self.assertEqual(
            self.d.execute("select count(*) from sources").fetchone()[0], 78529
        )
        self.assertFalse(
            self.d.execute(
                "select channel from sources group by channel having count(distinct split)>1"
            ).fetchone()
        )

    def tearDown(self):
        import gc

        self.d.close()
        gc.collect()
