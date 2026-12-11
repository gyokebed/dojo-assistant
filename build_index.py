"""Build the search indexes for search_docs and search_videos.

    python build_index.py            index data/docs/ + data/videos/ into data/chroma/
    python build_index.py --dry-run  chunk and print stats, no embeddings, no keys needed

Design (be ready to explain this in the Part A video):
- Documents: chunk by markdown heading first (structure-aware: a belt-requirements
  row stays with its belt), then split any section over MAX_CHARS on sentence
  boundaries with OVERLAP so a fact split across a boundary is still retrievable.
- Videos: transcripts are already timestamped segments; consecutive segments are
  merged into ~WINDOW_SEC windows so a hit returns a watchable moment, not a
  2-second fragment. The window's start time is the timestamp the answer links to.
- Embeddings: OpenAI text-embedding-3-small via litellm (same key as the agent).
- Store: two Chroma collections (docs, videos) persisted in data/chroma/.
"""

import argparse
import glob
import json
import os
import re

import requests
from dotenv import load_dotenv

load_dotenv()

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HERE, "data", "docs")
VIDEOS = os.path.join(HERE, "data", "videos")
CHROMA = os.path.join(HERE, "data", "chroma")
EMBED_MODEL = "openai/text-embedding-3-small"

MAX_CHARS = 1200     # document chunk ceiling
OVERLAP = 200        # sentence-split overlap
WINDOW_SEC = 15      # video transcript window (short announcements → fine-grained moments)
BATCH = 64           # embedding batch size


# ------------------------------------------------------------------ documents

def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p for p in parts if p]


def chunk_section(section: str) -> list[str]:
    """A section under MAX_CHARS is one chunk; longer ones split on sentences with overlap."""
    if len(section) <= MAX_CHARS:
        return [section]
    chunks, current = [], ""
    for sentence in split_sentences(section):
        if current and len(current) + len(sentence) + 1 > MAX_CHARS:
            chunks.append(current)
            current = current[-OVERLAP:] + " " + sentence  # keep tail context
        else:
            current = f"{current} {sentence}".strip()
    if current:
        chunks.append(current)
    return chunks


def load_doc_chunks() -> list[dict]:
    chunks = []
    for path in sorted(glob.glob(os.path.join(DOCS, "*.md"))):
        name = os.path.basename(path)
        title, section, buf = "", "(top)", []
        sections = {section: []}
        for line in open(path, encoding="utf-8").read().splitlines() + ["## "]:
            if line.startswith("# "):
                title = line[2:].strip()
            elif line.startswith("## "):
                sections[section] = buf
                section, buf = line[3:].strip(), []
                sections[section] = []
            else:
                buf.append(line)
        for heading, lines in sections.items():
            body = "\n".join(lines).strip()
            if not body:
                continue
            for text in chunk_section(body):
                # The doc title and section heading travel INSIDE the chunk text:
                # a chunk that never says "Orange belt" cannot be retrieved by an
                # orange-belt question, no matter what its metadata says.
                chunks.append({"file": name, "section": heading,
                               "text": f"{title} — {heading}\n{text}"})
    return chunks


# ------------------------------------------------------------------ videos

def load_video_chunks() -> list[dict]:
    """Each *.transcript.json becomes ~30s windows; metadata carries the link + start time."""
    chunks = []
    links = {}
    links_path = os.path.join(VIDEOS, "links.json")
    if os.path.exists(links_path):
        links = json.load(open(links_path, encoding="utf-8"))
    for path in sorted(glob.glob(os.path.join(VIDEOS, "*.transcript.json"))):
        data = json.load(open(path, encoding="utf-8"))
        video, url = data["video"], data.get("url") or links.get(data["video"])
        segs = [s for s in data["segments"] if s.get("text")]
        window = []
        for seg in segs:
            if window and seg["start"] - window[0]["start"] > WINDOW_SEC:
                chunks.append(window_chunk(video, url, window))
                window = []
            window.append(seg)
        if window:
            chunks.append(window_chunk(video, url, window))
    return chunks


def window_chunk(video: str, url, window: list[dict]) -> dict:
    start = round(window[0]["start"])
    text = " ".join(s["text"].strip() for s in window)
    mmss = f"{start // 60:02d}:{start % 60:02d}"
    link = f"{url}&t={start}s" if url and "?" in url else (f"{url}?t={start}s" if url else f"{video} @ {mmss}")
    return {"video": video, "url": url, "start": start, "mmss": mmss, "link": link, "text": text}


# ------------------------------------------------------------------ embed + store

EMBEDDING_URL = "https://api.openai.com/v1/embeddings"
EMBEDDING_MODEL = "text-embedding-3-small"


def embed(texts: list[str]) -> list[list[float]]:
    """OpenAI text-embedding-3-small, straight REST (same key as the agent, no extra deps)."""
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise SystemExit("Set OPENAI_API_KEY in .env first (embeddings need it).")
    vectors = []
    for i in range(0, len(texts), BATCH):
        r = requests.post(EMBEDDING_URL, timeout=60, json={
            "model": EMBEDDING_MODEL, "input": texts[i:i + BATCH]},
            headers={"Authorization": f"Bearer {key}"})
        r.raise_for_status()
        vectors += [d["embedding"] for d in r.json()["data"]]
    return vectors


def store(collection_name: str, chunks: list[dict], texts_key: str) -> None:
    import chromadb
    import numpy as np
    client = chromadb.PersistentClient(path=CHROMA)
    col = client.get_or_create_collection(collection_name)
    existing = col.count()
    if existing:
        col.delete(ids=[f"{collection_name}-{i}" for i in range(existing)])
    if not chunks:
        print(f"  {collection_name}: nothing to index (0 chunks) — left empty")
        return
    vectors = embed([c[texts_key] for c in chunks])
    col.add(
        ids=[f"{collection_name}-{i}" for i in range(len(chunks))],
        embeddings=np.array(vectors, dtype=np.float32),
        documents=[c[texts_key] for c in chunks],
        metadatas=[{k: v for k, v in c.items() if k != texts_key and v is not None} for c in chunks],
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="chunk and print stats; no embeddings")
    args = parser.parse_args()

    docs = load_doc_chunks()
    print(f"docs: {len(glob.glob(os.path.join(DOCS, '*.md')))} files -> {len(docs)} chunks")
    videos = load_video_chunks()
    print(f"videos: {len(glob.glob(os.path.join(VIDEOS, '*.transcript.json')))} transcripts -> {len(videos)} windows")

    if args.dry_run:
        for c in docs[:3]:
            print(f"  [{c['file']} :: {c['section']}] {len(c['text'])} chars")
        for c in videos[:3]:
            print(f"  [{c['video']} @ {c['mmss']}] {len(c['text'])} chars")
        return

    if not os.environ.get("OPENAI_API_KEY"):
        raise SystemExit("Set OPENAI_API_KEY in .env first (embeddings need it).")
    store("docs", docs, "text")
    print(f"docs indexed into data/chroma/ ({len(docs)} chunks)")
    store("videos", videos, "text")
    print(f"videos indexed into data/chroma/ ({len(videos)} windows)")


if __name__ == "__main__":
    main()
