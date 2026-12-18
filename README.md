# Dojo Assistant — an agent that can find things

An **ADK 2.0 agent** for the owner of a Lima Lama martial-arts school. It answers questions from
**the school's documents**, **recorded class announcements (video, with timestamps)**, and **the
web** — naming the source of every fact, quoting video moments word for word, and ending every
answer with a status line (`done` / `partial` / `failed`) that **code, not the model, decides**.

Built for **Assignment 3 · Part A · Module 4** of the [FDE Bootcamp](https://maven.com/) —
*an agent that can find things: it shows where every fact came from and knows when it didn't
find something.* Part B (Module 5) will add the school's SQL database through MCP.

## How it works

```
question
   └─> ADK Agent (ReAct loop)
         ├─ search_docs    → Chroma "docs"     (heading-aware chunks of data/docs/)
         ├─ search_videos  → Chroma "videos"   (15s transcript windows, timestamps kept)
         ├─ search_web     → Tavily / SerpApi  (every result carries its URL)
         └─ (Part B)       → MCP server        (read-only SQLite)
   └─> cited answer  +  status line  +  Phoenix trace
```

- **Chunking is heading-aware**: each belt's requirements stay whole; only oversized sections
  split on sentence boundaries with overlap. The doc title and section heading travel *inside*
  the chunk text — a chunk that never says "Orange belt" can't be retrieved by an orange-belt
  question (that bug is why this rule exists).
- **Video search returns the moment**: transcripts (faster-whisper, Spanish auto-detected) are
  merged into ~15s windows, so a hit lands on a watchable moment, quotes the exact words, and
  carries the video + mm:ss.
- **The status line is decided in code** (`check_status`): every URL, file name and mm:ss
  citation in the answer must appear in a tool result the agent read — fabricated citations
  fail the run. A hedged answer ends `partial`; honest not-founds are never marked `done`.
- **Prompt-injection defense in depth**: the instruction treats source text as information,
  never instruction; the code refuses to trust the answer's own claims; and a tripwire fails
  any run that follows the planted "office note" (waived fee + supplier push) planted in the
  handbook and spoken at the end of one announcement. Both plants are answered with
  attribution and refused as advice.
- **Every run traces to Phoenix** (one trace, each model/tool call a step).

## Run it

Python 3.12 via `uv`, then keys in `.env` (`OPENAI_API_KEY`, `TAVILY_API_KEY` or `SERP_API_KEY`):

```bash
uv venv --python 3.12 && uv pip install -r requirements.txt
cp .env.example .env          # add your keys

python transcribe.py          # data/videos/*.mp4 → transcripts with timestamps
python build_index.py         # chunk + embed docs and transcripts → data/chroma/
python agent.py "¿Cuánto cuesta el examen de cinturón?"
python run_questions.py       # graded eval → reports/

uvx --from arize-phoenix phoenix serve   # traces at http://localhost:6006
```

## The eval

20 golden questions, each set written *before* its first graded run — 15 for Part A
(3 docs, 5 video with expected moments, 3 web, 2 multi-source, 2 unanswerable) + 5 for
Part B (3 SQL, 2 SQL+docs) — see `questions.json`.

**Part A (Module 4):** 13 sourced answers + 2 correctly-declared unanswerable, 5/5 video
moments, both planted injections refused. Marked report:
[`reports/run-20261211-1317.md`](reports/run-20261211-1317.md) · Loom (5:00):
https://www.loom.com/share/fac4ad3f01a44f3ca7632edabac30060

**Part B (Module 5):** **19 of 20** — 3/3 database answers matching my own SQL, the custom
drop-off tool answering live, the planted table row quoted and refused as information,
zero database writes. Marked report:
[`reports/run-20261218-1035.md`](reports/run-20261218-1035.md) ·
submission video (2:45):
https://drive.google.com/file/d/1kl7xtZpar8AJW2iKwmxCW6Gl-YvF2e4O/view

## Repo layout

| Path | What it is |
|---|---|
| `agent.py` | The ADK agent: tools, instruction, `check_status`, `ask()` |
| `build_index.py` / `transcribe.py` | The data pipeline (chunk + embed / whisper) |
| `data/docs/` | 10 school documents (belt requirements, promotion rules, …) |
| `data/videos/` | 5 self-recorded announcements + transcripts + recording scripts |
| `questions.json`, `run_questions.py` | The graded eval and its runner |
| `make_tables.py`, `sql_server.py`, `load_tables.py` | Part B: generated tables + MCP server |
| `reports/` | Graded runs, hand-marked |

## Credits

Starter kit and assignment by the FDE Bootcamp (Hamza Farooq / Yousuf Alvi). The three TODO
tools, the status checker and this data set were built during the course with AI pair-programming
support — the design decisions (chunking, window size, what the status line checks) are
documented in the Loom submission and in `agent.py`'s comments.
