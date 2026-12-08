---
name: job-auto-apply
description: End-to-end job hunting with Claude Code + Claude in Chrome. Finds matching roles (company ATS feeds or a daily job-alert digest), builds a tailored 2-page resume PDF per company from the user's own facts, fills and submits applications in the user's Chrome (LinkedIn Easy Apply, Greenhouse, Rippling, Keka, SmartRecruiters, company sites), and logs every application. Use when the user says "apply to jobs", "find jobs at <companies>", "apply 1, 4, 7" after a job alert, "apply all good fits", "tailor my resume for <company>", pastes job links, or asks to track or continue applications.
---

# Job search → tailored resume → apply → log

Everything about the user lives in their **profile folder** (default `~/Desktop/resumes/`, the user may choose another; see README):

| File | What it holds |
|---|---|
| `application-profile.md` | Contact details, CTC, notice period, education, work authorization, standing answers to screening questions, and the **Application status** table. **Read it first, every time.** |
| `resume_bank.json` | The facts the resume generator may use: person, experience, projects and bullets, skills, education, and one `variants` entry per company. |
| `job-alerts/latest.md` | Today's numbered job digest (from the daily alert). |
| `Resume_<Company>.pdf` | Generated resumes. |

Form mechanics per ATS are in **`references/form-playbook.md`**. Read it before filling any form.

## Hard rules

- **Never invent facts.** Resumes and answers use only what is in `resume_bank.json` and `application-profile.md`. Never make up metrics, employers, skills, GPA or years of experience.
- **Hand these to the user, never work around them:** CAPTCHAs, email or SMS verification codes, passwords and account creation, permission prompts, and legal agreements (NDA, arbitration) they have not approved.
- Standard "I consent to processing my data for this application" boxes may be ticked only if the profile says the user approved that.
- Unknown screening facts: ask once with AskUserQuestion, grouping all unknowns into a single question set, then save each answer to the profile so it's never asked again.
- Leave a waiting tab (captcha, code, upload) open and continue other work in a **new** tab.

## 1. Find roles

Pick whichever source applies:

- **Company list:** for each company, find its ATS and pull the public job feed (endpoints in the playbook). Filter to the user's locations, stack and experience band. **Read the full listing** before shortlisting and drop clear mismatches with a reason. Write the shortlist to `job-matches.md`.
- **Daily alert:** `scripts/job_alert.py` + `scripts/alert_digest.py` (see section 5).

Flag weak fits before applying: wrong country, freelance, a different primary stack, or years asked above the user's. Let the user drop them.

## 2. Tailored resumes

- Generator: `python scripts/build_resumes.py <profile-dir> [Key ...]`. It reads `<profile-dir>/resume_bank.json` and writes `Resume_<Key>.pdf` (A4, 2 pages). No keys builds every variant.
- To add a company, add a `variants.<Key>` entry with `tag`, a `summary` aimed at the job description, the `skills` row order, and `order`: which projects and bullets to show, in what order. Read the job description first.
- Check the page count (`pypdf`) and that it reads well.
- Copy the PDFs into the session's working folder before uploading, because Chrome's `file_upload` may refuse other paths.

## 3. Apply (Claude in Chrome)

Load the Chrome tools in one ToolSearch call. Then, for each role:

1. Open the apply page and list the fields with JS (playbook).
2. Fill the fields from the profile: `form_input` for text, type then **Tab** for react-select dropdowns, and click the option by ref when the first match is wrong.
3. Upload the matching `Resume_<Company>.pdf`. For buttons that open a native file picker, use the **file-picker intercept** trick in the playbook.
4. Read back every field with JS, fix anything empty or wrong, submit, and confirm the success page.
5. Update the **Application status** table straight away.

## 4. Log

After each application, update:

- the profile's **Application status** table (company, role, resume, status, notes);
- the digest row's Status (`applied <date>` or `needs you: <reason>`) when it came from an alert.

## 5. Daily alert → "apply 1, 4, 7"

Setup is in the README. A scheduled Claude Code task runs every afternoon:

1. `python scripts/job_alert.py`. This reads a jobs feed, filters it and keeps a seen-jobs state. It prints nothing when there's nothing new and exits 2 on a fetch failure.
2. `python scripts/alert_digest.py <state>/last_matches.json <profile-dir>/job-alerts`. This writes `YYYY-MM-DD.md` and `latest.md`, each a numbered table.
3. Reply with the count, the numbered list, a good / stretch / weak flag for each job, and "Say 'apply 1, 4, 7'". **It never applies by itself.**

When the user says **"apply 2, 5"**, **"apply all"** or **"apply all good fits"**:

1. Read `job-alerts/latest.md` and pick out those numbers.
2. **LinkedIn links:** open the job in the user's signed-in Chrome.
   - If it shows **Easy Apply**, use it.
   - If it shows **"Apply on company website"**, read the real URL: it is the `url` param of the `linkedin.com/safety/go/` link. Then apply there using the playbook.
3. Build a resume variant for the company if there isn't one yet.
4. Answer screening questions from the profile. Ask about anything new.
5. Mark each job `applied <date>` or `needs you: <reason>` in the digest and the profile.

## 6. Wrap up

Report a short table with three groups:

- submitted (confirmed);
- filled and waiting on the user, and exactly what they must do;
- not applied, and why.

Be honest about stretch fits and anything that went wrong.
