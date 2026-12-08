Daily job alert (report only, never apply).

Paths: replace <SKILL> with the folder this skill is installed in (e.g. ~/.claude/skills/job-auto-apply)
and <PROFILE> with your profile folder (e.g. ~/Desktop/resumes).

1. Run: python "<SKILL>/scripts/job_alert.py"
   - Exit code 2 → reply "Job feed fetch failed today" and stop.
   - No output → reply "No new matching jobs today." and stop.
2. Run: python "<SKILL>/scripts/alert_digest.py" "<SKILL>/scripts/state/last_matches.json" "<PROFILE>/job-alerts"
3. Read <PROFILE>/application-profile.md, then reply with:
   - how many new matches;
   - the numbered list (role, company, location, salary, experience), each flagged good / stretch / weak against the profile (stretch = asks more years than I have; weak = wrong country, freelance, different main stack);
   - the line: Say "apply 1, 4, 7" or "apply all good fits".
Do NOT open a browser or apply to anything.
