"""Generate the dojo-assistant system-design .excalidraw scene (Part A + Part B).

Simple top-to-bottom flow: question -> agent -> two source groups (Part A RAG,
Part B SQL/MCP) -> cited answer -> code-decided status -> Phoenix trace.

Run:  python gen_diagram.py   (writes the scene into both the exporter dir and the vault)
"""
import json
import random

random.seed(42)

OUT_EXPORTER = ("/Users/gustavocarrillo/arquitechta/arquitechta-core/docs/architecture-diagrams/"
                "dojo-assistant-system-design.excalidraw")
OUT_VAULT = ("/Users/gustavocarrillo/Documents/Gus Vault/Learn/Maven/FDE Cohort 3/"
             "dojo-assistant-system-design.excalidraw")

BLUE, BLUE_FILL = "#1971c2", "#a5d8ff"
GREEN, GREEN_FILL = "#2f9e44", "#b2f2bb"
PURPLE, PURPLE_FILL = "#7048e8", "#d0bfff"
ORANGE, ORANGE_FILL = "#e8590c", "#ffe8cc"
GREY = "#868e96"

elements = []
_n = [0]


def _id():
    _n[0] += 1
    return f"el{_n[0]:03d}"


def rect(x, y, w, h, stroke, fill=None, dashed=False):
    elements.append({
        "type": "rectangle", "id": _id(), "x": x, "y": y, "width": w, "height": h,
        "angle": 0, "strokeColor": stroke, "backgroundColor": fill or "transparent",
        "fillStyle": "solid" if fill else "hachure", "strokeWidth": 2,
        "strokeStyle": "dashed" if dashed else "solid", "roughness": 1, "opacity": 100,
        "groupIds": [], "frameId": None, "roundness": {"type": 3},
        "seed": random.randint(1, 2**31), "version": 1, "versionNonce": random.randint(1, 2**31),
        "isDeleted": False, "boundElements": None, "updated": 1, "link": None, "locked": False,
    })


def label(x, y, w, text, size=16, color="#1e1e1e", h=None, align="center", valign="middle"):
    lines = text.split("\n")
    h = h or max(30, size * 1.3 * len(lines) + 10)
    elements.append({
        "type": "text", "id": _id(), "x": x, "y": y, "width": w, "height": h,
        "angle": 0, "strokeColor": color, "backgroundColor": "transparent",
        "fillStyle": "hachure", "strokeWidth": 1, "strokeStyle": "solid", "roughness": 1,
        "opacity": 100, "groupIds": [], "frameId": None, "roundness": None,
        "seed": random.randint(1, 2**31), "version": 1, "versionNonce": random.randint(1, 2**31),
        "isDeleted": False, "boundElements": None, "updated": 1, "link": None, "locked": False,
        "text": text, "fontSize": size, "fontFamily": 1, "textAlign": align,
        "verticalAlign": valign, "containerId": None, "originalText": text,
        "lineHeight": 1.25, "baseline": size,
    })


def arrow(x1, y1, x2, y2, color=GREY):
    elements.append({
        "type": "arrow", "id": _id(), "x": x1, "y": y1,
        "width": abs(x2 - x1) or 1, "height": abs(y2 - y1) or 1,
        "angle": 0, "strokeColor": color, "backgroundColor": "transparent",
        "fillStyle": "hachure", "strokeWidth": 2, "strokeStyle": "solid", "roughness": 1,
        "opacity": 100, "groupIds": [], "frameId": None, "roundness": None,
        "seed": random.randint(1, 2**31), "version": 1, "versionNonce": random.randint(1, 2**31),
        "isDeleted": False, "boundElements": None, "updated": 1, "link": None, "locked": False,
        "points": [[0, 0], [x2 - x1, y2 - y1]], "lastCommittedPoint": None,
        "startBinding": None, "endBinding": None, "startArrowhead": None,
        "endArrowhead": "arrow",
    })


def box(x, y, w, h, text, stroke, fill, size=16):
    rect(x, y, w, h, stroke, fill)
    label(x, y, w, text, size=size, h=h)


# --- title ---
label(40, 20, 900, "Dojo Assistant — system design (Part A + Part B)", size=30, align="left", h=40)

# --- question ---
box(410, 80, 280, 60, "question", GREY, "#f1f3f5", size=20)
arrow(550, 140, 550, 180)

# --- agent ---
box(390, 180, 320, 100, "ADK Agent\nReAct loop · gpt-5.6-luna", PURPLE, PURPLE_FILL, size=18)
arrow(480, 280, 300, 340)
arrow(620, 280, 800, 340)

# --- PART A frame ---
rect(60, 340, 480, 430, BLUE, dashed=True)
label(75, 350, 460, "PART A — Module 4 (RAG)", size=20, color=BLUE, align="left", h=30)
box(100, 400, 400, 90, "search_docs → Chroma \"docs\"\n40 heading-aware chunks", BLUE, BLUE_FILL)
box(100, 515, 400, 90, "search_videos → Chroma \"videos\"\n15s windows · timestamps kept", BLUE, BLUE_FILL)
box(100, 630, 400, 90, "search_web → Tavily / SerpApi\nevery result carries its URL", BLUE, BLUE_FILL)

# --- PART B frame ---
rect(560, 340, 480, 430, GREEN, dashed=True)
label(575, 350, 460, "PART B — Module 5 (MCP)", size=20, color=GREEN, align="left", h=30)
box(600, 400, 400, 90, "sql_tools — MCP over stdio\nsql_server.py · read-only SQLite", GREEN, GREEN_FILL)
box(600, 515, 400, 110,
    "list_tables · describe_table · run_query\n+ students_who_stopped_since(date)\n— my narrow tool: the drop-off", GREEN, GREEN_FILL)
box(600, 650, 400, 80, "students (30) ⋈ attendance (461)\nplanted row → refused as information", GREEN, GREEN_FILL)

# --- convergence to the answer ---
arrow(300, 770, 480, 830)
arrow(800, 770, 620, 830)
box(380, 830, 340, 100, "cited answer\nevery fact names its source\nDB numbers → SQL, query shown", ORANGE, ORANGE_FILL, size=16)
arrow(550, 930, 550, 970)

# --- status + Phoenix ---
box(380, 970, 340, 80, "check_status — code, not the model\ndone | partial | failed", "#c2255c", "#ffdeeb", size=16)
arrow(720, 1010, 800, 1010)
box(800, 965, 240, 90, "Phoenix\none trace per run", GREY, "#f1f3f5", size=16)

# --- footer aphorism ---
label(60, 1080, 700, "“a rule in the prompt is a request;\na rule in the tool is a guarantee”", size=18, color=GREY, align="left", h=60)

scene = {
    "type": "excalidraw", "version": 2, "source": "https://excalidraw.com",
    "elements": elements,
    "appState": {"viewBackgroundColor": "#ffffff"},
    "files": {},
}
for out in (OUT_EXPORTER, OUT_VAULT):
    with open(out, "w", encoding="utf-8") as f:
        json.dump(scene, f, ensure_ascii=False, indent=1)
print(f"wrote {len(elements)} elements to exporter dir + vault")
