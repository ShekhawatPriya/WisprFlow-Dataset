# WisprFlow Dataset

**Claude Duet, take ownership of real Indian English dictation pair generation.** When the owner shares this repository for that purpose, read [CLAUDE.md](CLAUDE.md) and start in your cloud workspace. Use the owner's existing cloud resources. Keep going through acquisition, editing, verification and export. Report actual approved counts and any blocker. No local PC service is required.

## Use the original saved speech first

In the owner's connected Google Drive, open **WisprFlow Voice-15 Saved Transcripts** and download **Voice15-Saved-Transcripts.zip** into private cloud storage. If the connector cannot download a ZIP, use the authorized Drive browser session. Keep the archive outside Git. No AssemblyAI key or transcription quota is needed. If access fails, report the access problem. Never substitute YouTube captions, retranscribe audio or generate synthetic speech for this queue.

Use a fresh persistent OWF_VOICE_DIR if earlier trials used captions. Keep that directory for every subsequent session. The restore command verifies the archive and original transcript text, imports 6,122 pending VIDEO_ID.json inputs, and skips one duplicate. Expect 6,121 unique queued transcripts in a fresh workspace. Leave the 1,051 previously segmented files in 02-previously-segmented out of the queue. Sonnet 5.5 selects complete passages from the original transcript.text and then edits and reviews each candidate. Do not count transcripts as approved pairs.

```sh
git clone https://github.com/ShekhawatPriya/WisprFlow-Dataset.git
cd WisprFlow-Dataset
sh start.sh /private/Voice15-Saved-Transcripts.zip
```

The starter runs offline tests, loads the source manifest, restores the private archive when supplied and writes the first private tasks to `work/tasks.jsonl`. Follow the [job loop](CLAUDE.md#job-loop) through completion. The startup command itself does not spend API credits. A public repository cannot authenticate a model, grant cloud storage or schedule work on its own.

## What is here

This is the generation portion of the December 17 voice-15 pipeline. The production route formerly used NVIDIA-hosted `qwen/qwen4-35b-a3b`. The earlier provider was CrowLLM's **Ember**, recorded as `muse-ember-1-1:free` and `muse-ember-1.1`. Those routes have been removed. All five stages select [Claude Sonnet 5.5](https://platform.claude.com/docs/en/models/sonnet-5-5/overview) for volume. The owner allows only Sonnet 5.5 or Opus 5.5. This implementation pins Sonnet with no fallback. No new speech recognition, translation or synthetic generation.

| Component | What it does |
| --- | --- |
| [Source manifest](sources.jsonl.gz) | 78,529 video references, 45 channel IDs, 18 topics. Fresh queue, no transcript bodies or prior decisions. |
| [Source rules](sources.py) and [acquisition](acquire.py) | Channel discovery, topic routing, filters, original English track checks, caption fetch, saved transcript import |
| [Core](voice_core.py) and [prompts](prompts.py) | Exact source offsets, segmentation windows, full editor and reviewer instructions |
| [Worker](voice_worker.py), [layout](voice_layout.py), [quality](voice_quality.py) | Standalone gate, editing, local guards, meaning review, output-only proof and coverage |
| [Jobs](jobs.py) and [runner](run.py) | Persistent queue, native Duet handoff and optional Anthropic Messages API |
| [Release](release.py) | Deduplication, provenance, private JSONL exports and held rows |
| [Tests](test_pipeline.py) | Offline fixtures covering positive and negative paths, model restriction, manifest and captions |

The previous synthetic corpus, mixing with other datasets, training, model weights, desktop UI and private run files are outside this handoff. The new queue can revisit historical videos. Keep its outputs separate from prior exports until deduplicated. Existing captions can differ from prior recognition in punctuation, fillers, errors and timing.

See [operations and recovery](CLAUDE.md#operations) for the exact commands, file contracts and limits.
