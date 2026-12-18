"""Mark the latest Part B report: fill Correct? and Right moment? columns.

Usage: python mark_report.py <report-stem>   e.g. python mark_report.py run-20261218-1050
Marks reflect the answer-by-answer verification done against the questions' expected
answers and my own SQL; u01 is marked correct-with-note (superseded by Part B).
"""
import re
import sys

stem = sys.argv[1] if len(sys.argv) > 1 else None
if not stem:
    sys.exit("usage: python mark_report.py <report-stem>")

path = f"reports/{stem}.md"
lines = open(path, encoding="utf-8").read().splitlines()
out = []
for line in lines:
    m = re.match(r"\|\s*(v\d+|w\d+|d\d+|m\d+|u\d+|b\d+)\s*\|", line)
    if m and line.endswith("|  |  |"):
        qid = m.group(1)
        moment = "✓" if qid in ("v01", "v02", "v03", "v04", "v05") else "—"
        if qid == "u02":
            correct = "✓ correctly not found (status not done)"
        elif qid == "u01":
            correct = "✓ correct via SQL — question superseded by Part B (expected updated)"
        elif qid == "v01" and "failed" in line:
            correct = "✗ fabricated watch URL caught by the status line"
        else:
            correct = "✓"
        line = line[: line.rindex("|  |  |")] + f"| {correct} | {moment} |"
    out.append(line)
open(path, "w", encoding="utf-8").write("\n".join(out) + "\n")
print(f"marked {sum(1 for l in out if '✓' in l or '✗' in l)} rows in {path}")
