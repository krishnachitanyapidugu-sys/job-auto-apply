#!/usr/bin/env python3
"""Daily job alert for the JobFound Atom feed (https://jobfound.org/feeds/jobs).

Keeps state in <state dir>/seen_ids.json so jobs shown in a previous run are not
shown again. If no new jobs pass the filters, it prints nothing. Exit code 2 = feed fetch failed.

State dir: $JOB_ALERT_STATE, else ./state next to this script.
Outputs:   state/last_matches.json (read by alert_digest.py), state/message.txt

CUSTOMISE the filters below (stack keywords, title regexes, max years, locations) for your profile.
Defaults target Python / AI / backend roles needing < 3 years, in India or remote.
"""

from __future__ import annotations

import html
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
import xml.etree.ElementTree as ET

import requests

FEED_URL = "https://jobfound.org/feeds/jobs"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

BASE_DIR = Path(__file__).resolve().parent
STATE_DIR = Path(os.environ.get("JOB_ALERT_STATE") or (BASE_DIR / "state"))
MAX_YEARS_EXCLUSIVE = 3   # drop jobs whose minimum experience is >= this
MAX_SHOWN = 20
SEEN_PATH = STATE_DIR / "seen_ids.json"
LAST_RUN_PATH = STATE_DIR / "last_run.json"
LAST_MATCHES_PATH = STATE_DIR / "last_matches.json"
MESSAGE_PATH = STATE_DIR / "message.txt"

ATOM_NS = {"a": "http://www.w3.org/2005/Atom"}
STACK_KEYWORDS = [
    "django", "fastapi", "llm", "rag", "langchain", "aws", "docker", "kafka",
    "postgresql", "redis", "celery", "react", "pytorch",
]

PYTHON_TITLE_RE = re.compile(r"\b(python|django|fastapi|flask)\b", re.I)
AI_TITLE_RE = re.compile(
    r"\b(ai|artificial intelligence|llm|genai|generative ai|rag|langchain|ml|"
    r"machine learning|ai agents?|applied ai|deep learning)\b",
    re.I,
)
JAVA_ROLE_RE = re.compile(
    r"\b(java|j2ee|kotlin)\b|\bspring\s*(boot|framework|mvc|cloud)?\b",
    re.I,
)
BLACKLIST_TITLE_RE = re.compile(
    r"senior|\bsr\.?\b|lead|principal|staff|manager|architect|intern|marketing|"
    r"\bseo\b|data entry|billing|designer",
    re.I,
)
BACKEND_TITLE_RE = re.compile(r"\b(back[- ]?end|full[- ]?stack)\b", re.I)
GOOD_LOCATION_RE = re.compile(r"\b(india|remote|global|worldwide|anywhere)\b", re.I)
USA_LOCATION_RE = re.compile(r"\b(usa|united states|us)\b", re.I)


def clean_html(value: str | None) -> str:
    value = html.unescape(value or "")
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def fetch_feed(url: str = FEED_URL, retries: int = 3, timeout: int = 25) -> bytes | None:
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/atom+xml,application/xml,text/xml,*/*",
    }
    last_error = None
    for attempt in range(retries):
        try:
            response = requests.get(url, headers=headers, timeout=timeout)
            if response.status_code == 200 and response.content:
                return response.content
            last_error = f"HTTP {response.status_code}"
        except requests.RequestException as exc:
            last_error = repr(exc)
        if attempt < retries - 1:
            time.sleep(5)
    print(f"Feed fetch failed: {last_error}", file=sys.stderr)
    return None


def load_seen_ids() -> list[str]:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    try:
        data = json.loads(SEEN_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def save_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp_path, path)


def category_value(categories: list[tuple[str, str]], kind: str) -> str:
    for term, label in categories:
        combined = f"{term} {label}".lower()
        if kind == "location" and (term.lower().startswith("location") or label.lower().startswith("location:")):
            return label if label.lower().startswith("location:") else f"Location: {label}"
        if kind == "salary" and "salary" in combined:
            return label if label.lower().startswith("salary:") else f"Salary: {label}"
        if kind == "experience" and (
            "experience" in combined
            or label.lower() in {"entry level", "fresher"}
            or term.lower().startswith("experience")
        ):
            if label.lower().startswith("experience") or label.lower() in {"entry level", "fresher"}:
                return label
            return f"Experience: {label}"
        if kind == "jobtype" and ("job type" in combined or term.lower() in {"full-time", "part-time", "contract", "internship"}):
            return label if label.lower().startswith("job type") else f"Job Type: {label}"
        if kind == "category" and not any(x in combined for x in ["location", "salary", "experience", "job type"]):
            return label
    return ""


def parse_feed(feed_xml: bytes) -> list[dict]:
    root = ET.fromstring(feed_xml)
    jobs = []
    for entry in root.findall("a:entry", ATOM_NS):
        categories = []
        for category in entry.findall("a:category", ATOM_NS):
            term = category.attrib.get("term", "")
            label = category.attrib.get("label", "")
            categories.append((term, label))

        jobfound_url = ""
        apply_url = ""
        for link in entry.findall("a:link", ATOM_NS):
            rel = link.attrib.get("rel", "")
            href = link.attrib.get("href", "")
            if rel == "alternate":
                jobfound_url = href
            elif rel == "related":
                apply_url = href

        jobs.append(
            {
                "id": (entry.findtext("a:id", namespaces=ATOM_NS) or "").strip(),
                "title": clean_html(entry.findtext("a:title", namespaces=ATOM_NS)),
                "company": clean_html(entry.findtext("a:author/a:name", namespaces=ATOM_NS)),
                "location": category_value(categories, "location"),
                "salary": category_value(categories, "salary"),
                "experience": category_value(categories, "experience"),
                "jobtype": category_value(categories, "jobtype"),
                "category": category_value(categories, "category"),
                "published": (entry.findtext("a:published", namespaces=ATOM_NS) or entry.findtext("a:updated", namespaces=ATOM_NS) or "").strip(),
                "jobfound": jobfound_url,
                "apply": apply_url,
                "description": clean_html(entry.findtext("a:summary", namespaces=ATOM_NS)),
            }
        )
    return jobs


def experience_min_years(experience: str, title: str, description: str) -> int | None:
    exp_text = experience or ""
    combined = " ".join([exp_text, title or "", (description or "")[:500]]).lower()

    if re.search(r"\b(entry level|fresher|graduate|junior|associate)\b", combined):
        return 0

    numbers = [int(number) for number in re.findall(r"\d+", exp_text)]
    if numbers:
        return min(numbers)

    match = re.search(r"(\d+)\s*(?:-|to)\s*(\d+)\+?\s*years", combined)
    if match:
        return int(match.group(1))

    match = re.search(r"(\d+)\+\s*years", combined)
    if match:
        return int(match.group(1))

    match = re.search(r"(\d+)\s*years", combined)
    if match:
        return int(match.group(1))

    return None


def location_is_good(location: str) -> bool:
    return bool(GOOD_LOCATION_RE.search(location or ""))


def location_is_usa_only(location: str) -> bool:
    return bool(USA_LOCATION_RE.search(location or "")) and not location_is_good(location)


def base_score(job: dict) -> int:
    title = job["title"]
    text = f"{title} {job['description']}".lower()
    score = 0
    if PYTHON_TITLE_RE.search(title):
        score += 4
    if AI_TITLE_RE.search(title):
        score += 4
    if BACKEND_TITLE_RE.search(title):
        score += 3
    for keyword in STACK_KEYWORDS:
        if keyword in text:
            score += 1
    return score


def score_job(job: dict) -> int | None:
    title = job["title"]
    text = f"{title} {job['description']}"

    if BLACKLIST_TITLE_RE.search(title):
        return None
    if JAVA_ROLE_RE.search(title) and not re.search(r"\bpython\b", title, re.I):
        return None
    if not (PYTHON_TITLE_RE.search(text) or AI_TITLE_RE.search(text)):
        return None

    minimum_years = experience_min_years(job["experience"], title, job["description"])
    if minimum_years is None or minimum_years >= MAX_YEARS_EXCLUSIVE:
        return None

    score = base_score(job)
    if location_is_good(job["location"]):
        return score + 3

    # USA-only roles are included only when they are exceptional.
    if location_is_usa_only(job["location"]) and PYTHON_TITLE_RE.search(title) and AI_TITLE_RE.search(title) and score >= 15:
        return score

    return None


def label_value(value: str, prefix: str) -> str:
    if not value:
        return "Not listed"
    cleaned = re.sub(r"^\s*" + re.escape(prefix) + r"\s*", "", value, flags=re.I).strip()
    return cleaned or "Not listed"


def build_message(matches: list[dict], shown: list[dict]) -> str:
    lines = [f"{len(matches)} new Python/AI jobs since last check — showing top {len(shown)}.", ""]
    for index, job in enumerate(shown, 1):
        lines.append(f"{index}. {job['title']} — {job['company'] or 'Unknown company'}")
        lines.append(
            "   Location: {location} | Salary: {salary} | Experience: {experience}".format(
                location=label_value(job["location"], "Location:"),
                salary=label_value(job["salary"], "Salary:"),
                experience=label_value(job["experience"], "Experience:"),
            )
        )
        lines.append(f"   Jobfound: {job['jobfound']}")
        lines.append(f"   Apply: {job['apply']}")
        lines.append("")
    return "\n".join(lines).strip()


def main() -> int:
    seen_ids = load_seen_ids()
    seen_set = set(seen_ids)

    feed_xml = fetch_feed()
    if feed_xml is None:
        save_json(
            LAST_RUN_PATH,
            {
                "last_run": datetime.now(timezone.utc).isoformat(),
                "fetch_error": "failed after retries",
                "new_matches": 0,
                "shown": 0,
            },
        )
        return 2

    save_json(LAST_RUN_PATH, {"last_run": datetime.now(timezone.utc).isoformat(), "entries": None})
    jobs = [job for job in parse_feed(feed_xml) if job["id"] and job["id"] not in seen_set]

    matches = []
    for job in jobs:
        score = score_job(job)
        if score is not None:
            job["score"] = score
            matches.append(job)

    matches.sort(key=lambda job: (job["score"], job["published"]), reverse=True)
    shown = matches[:MAX_SHOWN]

    if shown:
        for job in shown:
            if job["id"] not in seen_set:
                seen_ids.append(job["id"])
                seen_set.add(job["id"])
        save_json(SEEN_PATH, seen_ids)

    save_json(
        LAST_RUN_PATH,
        {
            "last_run": datetime.now(timezone.utc).isoformat(),
            "entries": len(jobs),
            "new_matches": len(matches),
            "shown": len(shown),
        },
    )
    save_json(LAST_MATCHES_PATH, {"new_matches": len(matches), "shown": len(shown), "jobs": shown})

    # Silence rule: print nothing unless at least one new matching job exists.
    if not shown:
        return 0

    message = build_message(matches, shown)
    MESSAGE_PATH.write_text(message + "\n", encoding="utf-8")
    print(message)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
