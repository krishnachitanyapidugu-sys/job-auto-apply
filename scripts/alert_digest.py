"""Turn job_alert.py's state/last_matches.json into a numbered digest the user can say "apply 2, 5" to.

usage: python alert_digest.py <state/last_matches.json> <out dir, e.g. ~/Desktop/resumes/job-alerts>
Writes <out>/YYYY-MM-DD.md (local date) and <out>/latest.md. Prints the digest path, or nothing if no jobs.
"""
import json, sys, os, datetime

src, out = sys.argv[1], sys.argv[2]
data = json.load(open(src, encoding="utf-8"))
jobs = data.get("jobs") or []
if not jobs:
    sys.exit(0)
os.makedirs(out, exist_ok=True)
day = datetime.date.today().isoformat()
lines = [f"# Job alert, {day}", "",
         f"{data.get('new_matches', len(jobs))} new matches; top {len(jobs)} below. Say \"apply 1, 4, 7\" (or \"apply all\").", "",
         "| # | Role | Company | Location | Salary | Experience | Status |", "|---|---|---|---|---|---|---|"]
for i, j in enumerate(jobs, 1):
    strip = lambda v, p: (v or "Not listed").replace(p, "").strip() or "Not listed"
    lines.append(f"| {i} | [{j['title']}]({j['jobfound']}) | {j.get('company') or '?'} | {strip(j.get('location'), 'Location:')} | "
                 f"{strip(j.get('salary'), 'Salary:')} | {strip(j.get('experience'), 'Experience:')} | not applied |")
lines += ["", "## Apply links", ""]
for i, j in enumerate(jobs, 1):
    lines.append(f"{i}. {j['title']} at {j.get('company') or '?'}: {j.get('apply') or j['jobfound']}")
text = "\n".join(lines) + "\n"
for name in (f"{day}.md", "latest.md"):
    open(os.path.join(out, name), "w", encoding="utf-8").write(text)
print(os.path.join(out, f"{day}.md"))
