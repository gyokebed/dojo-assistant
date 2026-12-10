"""Transcribe every video in data/videos/ with faster-whisper, keeping timestamps.

    python transcribe.py                     # default model: small (fast, CPU)
    python transcribe.py --model medium      # better Spanish accuracy, ~3x slower
    python transcribe.py --force             # redo existing transcripts

Output per video: data/videos/<name>.transcript.json (segments with start/end/text)
plus a readable .txt. Idempotent: skips videos that already have a transcript.
Optional data/videos/links.json maps video name -> URL so hits can deep-link:
    {"monday-adults": "https://youtu.be/AbCdEf"}
"""

import argparse
import glob
import json
import os

from faster_whisper import WhisperModel

# PyAV 19 dropped the `metadata_errors` kwarg that faster-whisper 1.2.1 still passes
# to av.open(); strip it so decode works across both. (av 14.x has no cp312 wheel
# here, so pinning down was worse than shimming.)
import av as _av
_orig_av_open = _av.open


def _av_open_shim(*args, **kwargs):
    kwargs.pop("metadata_errors", None)
    return _orig_av_open(*args, **kwargs)


setattr(_av, "open", _av_open_shim)  # runtime shim; ty can't track dynamic patching

HERE = os.path.dirname(os.path.abspath(__file__))
VIDEOS = os.path.join(HERE, "data", "videos")
VIDEO_EXTS = (".mp4", ".mov", ".mkv", ".webm", ".m4a", ".mp3", ".wav")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="small", help="faster-whisper model size (small/medium/large-v3)")
    parser.add_argument("--language", default=None, help="force language code, e.g. 'es' (default: auto)")
    parser.add_argument("--force", action="store_true", help="re-transcribe even if a transcript exists")
    args = parser.parse_args()

    files = [f for f in sorted(glob.glob(os.path.join(VIDEOS, "*")))
             if f.lower().endswith(VIDEO_EXTS) and not f.startswith(".")]
    if not files:
        raise SystemExit(f"No video files in {VIDEOS}. Drop your recordings there first.")

    links = {}
    links_path = os.path.join(VIDEOS, "links.json")
    if os.path.exists(links_path):
        links = json.load(open(links_path, encoding="utf-8"))

    model = WhisperModel(args.model, device="cpu", compute_type="int8")
    for path in files:
        stem = os.path.splitext(os.path.basename(path))[0]
        out_json = os.path.join(VIDEOS, f"{stem}.transcript.json")
        out_txt = os.path.join(VIDEOS, f"{stem}.transcript.txt")
        if os.path.exists(out_json) and not args.force:
            print(f"{stem}: transcript exists, skipping (--force to redo)")
            continue
        print(f"{stem}: transcribing with model '{args.model}' ...")
        segments, info = model.transcribe(path, language=args.language, vad_filter=True)
        segs = [{"start": round(s.start, 1), "end": round(s.end, 1), "text": s.text.strip()}
                for s in segments if s.text.strip()]
        data = {"video": stem, "file": os.path.relpath(path, HERE), "url": links.get(stem),
                "language": info.language, "segments": segs}
        json.dump(data, open(out_json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        with open(out_txt, "w", encoding="utf-8") as f:
            for s in segs:
                mm, ss = int(s["start"]) // 60, int(s["start"]) % 60
                f.write(f"[{mm:02d}:{ss:02d}] {s['text']}\n")
        duration = segs[-1]["end"] if segs else 0
        print(f"  {len(segs)} segments, {int(duration)}s, language={info.language}")


if __name__ == "__main__":
    main()
