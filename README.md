# job-auto-apply: a Claude Code skill for job hunting

A **Claude Code skill** that turns Claude into a job-application assistant:

1. **Finds jobs.** It pulls company ATS feeds (Greenhouse, Rippling, SmartRecruiters), or you get a **daily job alert** with a numbered list.
2. **Tailors your resume.** It builds a clean 2-page PDF per company from *your own* facts in a JSON file. Nothing is invented.
3. **Applies for you.** It fills and submits forms in your real Chrome via **Claude in Chrome**: LinkedIn Easy Apply, Greenhouse, Rippling, Keka, amazon.jobs, simple startup forms and more.
4. **Logs everything.** A status table records what was submitted, what's waiting on you, and why.

You stay in control. The daily alert **only reports**. Claude applies when you say `apply 1, 4, 7` or `apply all good fits`, and it **hands back** anything that needs a human:

- captchas;
- email or SMS codes;
- passwords and account creation;
- legal agreements.

```
2 PM  â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”   numbered list   â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”  "apply 3, 6"  â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
 â”€â”€â”€â–¶ â”‚ job_alert.py â”‚ â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â–¶ â”‚   you    â”‚ â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â–¶ â”‚ Claude: tailor resume â†’   â”‚
      â”‚ + digest     â”‚  latest.md        â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜                â”‚ fill form â†’ submit â†’ log  â”‚
      â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜                                              â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
```

---

## What you need

| Requirement | Why |
|---|---|
| [Claude Code](https://claude.com/claude-code) (desktop app or CLI) | Runs the skill |
| **Claude in Chrome** extension, connected | Fills forms in *your* signed-in Chrome (LinkedIn etc.) |
| Python 3.9+ with `pip install reportlab pypdf requests` | Resume PDFs + job feed |
| A **scheduled task** (Claude desktop app â†’ Scheduled, or `/schedule`) | Optional, for the daily alert |

## Setup (about 10 minutes)

### 1. Install the skill

```bash
git clone https://github.com/krishnachitanyapidugu-sys/job-auto-apply ~/.claude/skills/job-auto-apply
pip install reportlab pypdf requests
```

On Windows the folder is `C:\Users\<you>\.claude\skills\job-auto-apply`. Claude Code picks up skills in `~/.claude/skills/` automatically.

### 2. Create your profile folder

Choose a folder (the default is `~/Desktop/resumes`) and copy the templates into it:

```bash
mkdir -p ~/Desktop/resumes/job-alerts
cp ~/.claude/skills/job-auto-apply/templates/application-profile.example.md ~/Desktop/resumes/application-profile.md
cp ~/.claude/skills/job-auto-apply/templates/resume_bank.example.json     ~/Desktop/resumes/resume_bank.json
```

Then fill them with **your real details**:

- **`application-profile.md`**: contact details, notice period, CTC, education, work authorization and standard screening answers. Claude adds new answers here as you give them, so it never asks twice.
- **`resume_bank.json`**: your experience, projects (each bullet has a short key), skills and education. The `variants` entries are per-company tailorings: tag line, summary, skill order, and which projects and bullets to show.

> ðŸ’¡ Easiest path: give Claude your existing resume PDF and say *"fill resume_bank.json and application-profile.md from this"*. Then review what it wrote.

Test the resume build:

```bash
python ~/.claude/skills/job-auto-apply/scripts/build_resumes.py ~/Desktop/resumes
# â†’ ~/Desktop/resumes/Resume_Backend.pdf, Resume_AIEngineer.pdf
```

The script uses Segoe UI on Windows, DejaVu on Linux, and Helvetica otherwise.

### 3. Connect Chrome

Install **Claude in Chrome**, connect it to Claude Code, and **sign in to LinkedIn** (and any job sites you use) in that Chrome. Claude works in its own tab group and never types your passwords.

### 4. (Optional) Daily job alert

`scripts/job_alert.py` reads the public [JobFound](https://jobfound.org) Atom feed. The filters are at the top of the file: stack keywords, title regexes, blacklisted titles (senior, leadâ€¦), maximum years (`MAX_YEARS_EXCLUSIVE`) and good locations. **Edit them for your profile.** It remembers jobs it has already shown in `scripts/state/` (or `$JOB_ALERT_STATE`).

Try it once:

```bash
python ~/.claude/skills/job-auto-apply/scripts/job_alert.py
python ~/.claude/skills/job-auto-apply/scripts/alert_digest.py ~/.claude/skills/job-auto-apply/scripts/state/last_matches.json ~/Desktop/resumes/job-alerts
```

Then schedule it. In the Claude desktop app, open **Scheduled â†’ New task**, set a daily time such as 2 PM, and paste the prompt from [`templates/daily-job-alert.prompt.md`](templates/daily-job-alert.prompt.md), with `<SKILL>` and `<PROFILE>` replaced by your paths. Local scheduled tasks run only while the app is open and the computer is awake; a missed run happens at the next launch.

## Using it

| You say | Claude does |
|---|---|
| `find jobs at Stripe, Rubrik, Rippling` | Pulls their ATS feeds, filters them for you, and writes `job-matches.md` |
| `apply to these` / `apply to all` | Tailors a resume per company, fills each form, submits, and logs it |
| *(daily alert arrives)* `apply 3, 4, 6` | Opens each job from `job-alerts/latest.md` (Easy Apply or the company site) and applies |
| `apply all good fits` | Same, for every job the alert flagged as a good fit |
| `tailor my resume for <company>` | Adds a `variants` entry and builds the PDF |
| `what's pending?` | Reads the status table: what's submitted and what's waiting on you |

At the end Claude reports three groups:

- âœ… submitted (confirmed);
- â³ waiting on you, with the exact step (captcha, code, password, address);
- âŒ not applied, and why.

## How it works

```
job-auto-apply/
â”œâ”€â”€ SKILL.md                      # the workflow Claude follows (rules, steps, hand-offs)
â”œâ”€â”€ references/form-playbook.md   # per-ATS form mechanics and traps (LinkedIn, Greenhouse, Rippling, Keka, Amazon, select2, shadow DOM...)
â”œâ”€â”€ scripts/
â”‚   â”œâ”€â”€ build_resumes.py          # resume_bank.json â†’ tailored 2-page PDFs (reportlab)
â”‚   â”œâ”€â”€ job_alert.py              # JobFound feed â†’ filtered, de-duplicated matches
â”‚   â””â”€â”€ alert_digest.py           # matches â†’ numbered job-alerts/latest.md
â””â”€â”€ templates/                    # example profile, resume bank, scheduled-task prompt
```

Techniques from `form-playbook.md` worth knowing:

- **File-picker intercept.** LinkedIn's "Upload resume" opens a native OS dialog. Overriding `HTMLInputElement.prototype.click` for file inputs keeps the hidden input in the page instead, so Claude can upload the tailored PDF with `file_upload`.
- **React-select:** type a filter, then **Tab** (never Enter). When the first match is wrong, click the option by ref ("India" matches "British Indian Ocean Territory" first!).
- **Verify before submit:** dump every field's value with JS, then fix anything empty. Some forms clear dropdowns silently.
- **"Apply on company website"** on LinkedIn: decode the `url` parameter of `linkedin.com/safety/go/` and apply on the real site.

## Safety and honesty rules (built into the skill)

- Resumes and answers use **only** facts from your files. No invented metrics, skills, GPA or years.
- Unknown screening questions are asked **once** and saved.
- Never solved or bypassed: CAPTCHAs, verification codes, passwords and account creation, unapproved NDA or arbitration agreements.
- Weak fits (wrong country, a different main stack, more years asked than you have) are flagged before applying.

## Privacy

Your profile folder (`application-profile.md`, `resume_bank.json`, PDFs, job alerts) stays on your machine. **Don't commit it.** The `.gitignore` excludes `state/`, PDFs and personal files if you keep them inside the repo.

## License

MIT
