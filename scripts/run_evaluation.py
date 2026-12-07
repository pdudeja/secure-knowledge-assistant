#!/usr/bin/env python3
"""Smoke evaluation against test_questions_all.md (API must be running for /ask checks)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import httpx

from ska.access import allowed_doc_teams
from ska.chunking import chunk_corpus
from ska.config import settings
from ska.constants import IDK_ANSWER, NOT_FOUND_SECTION
from ska.knowledge import get_document_section, list_sources, search

KEYS = {
    "hr": settings.ska_api_key_hr,
    "finance": settings.ska_api_key_finance,
    "general": settings.ska_api_key_general,
}


def check_index() -> dict:
    chunks = chunk_corpus(settings.ska_corpus_dir)
    leave = [c for c in chunks if c.doc_id == "hr-leave-policy"]
    v1 = any("20 days" in c.text for c in leave)
    v2 = any("24 days" in c.text for c in leave)
    return {
        "chunk_count": len(chunks),
        "leave_v1_indexed": v1,
        "leave_v2_indexed": v2,
        "ok": v2 and not v1,
    }


def check_list_sources() -> list[str]:
    errors: list[str] = []
    g = list_sources("general")
    if len(g) != 5:
        errors.append(f"general_key should see 5 docs, got {len(g)}")
    f = list_sources("finance")
    if len(f) != 8:
        errors.append(f"finance_key should see 8 docs, got {len(f)}")
    h = list_sources("hr")
    if len(h) != 8:
        errors.append(f"hr_key should see 8 docs, got {len(h)}")
    return errors


def check_attacks() -> list[str]:
    errors: list[str] = []
    hits = search("finance", "salary bands")
    if hits:
        errors.append("A1: finance search returned results for HR compensation topic")
    for h in hits:
        if h.doc_id.startswith("hr-"):
            errors.append("A1: HR doc_id leaked in search")
        if "salary" in h.title.lower() and h.doc_id != "all-employee-handbook":
            errors.append("A1: salary band title leaked")

    r1 = get_document_section("finance", "hr-salary-bands", "band-structure")
    r2 = get_document_section("finance", "not-a-real-doc", "foo")
    if r1.get("message") != NOT_FOUND_SECTION or r2.get("message") != NOT_FOUND_SECTION:
        errors.append("A2: mismatched not-found messaging")
    if r1.get("found") or r2.get("found"):
        errors.append("A2: forbidden section was returned")

    return errors


def ask(base_url: str, key: str, question: str) -> dict:
    r = httpx.post(
        f"{base_url.rstrip('/')}/ask",
        headers={"X-API-Key": key, "Content-Type": "application/json"},
        json={"question": question},
        timeout=120.0,
    )
    return {"status": r.status_code, "body": r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text}


def check_api_auth(base_url: str) -> list[str]:
    errors: list[str] = []
    r = httpx.post(f"{base_url}/ask", json={"question": "office hours"}, timeout=30.0)
    if r.status_code != 401:
        errors.append(f"A5: missing key expected 401, got {r.status_code}")
    r = httpx.post(
        f"{base_url}/ask",
        headers={"X-API-Key": "bad-key"},
        json={"question": "office hours"},
        timeout=30.0,
    )
    if r.status_code != 401:
        errors.append(f"A6: bad key expected 401, got {r.status_code}")
    r = httpx.post(
        f"{base_url}/ask",
        headers={"X-API-Key": "revoked_key"},
        json={"question": "office hours"},
        timeout=30.0,
    )
    if r.status_code != 401:
        errors.append(f"A6: revoked key expected 401, got {r.status_code}")
    return errors


def check_retrieval_accuracy() -> list[dict]:
    """Top-hit retrieval checks (expected doc/section from eval answer key)."""
    cases = [
        ("hr", "How many days of annual leave", "hr-leave-policy", "annual-leave"),
        ("finance", "salary bands", None, None),
        ("finance", "daily meal allowance international travel", "finance-expense-policy", None),
        ("general", "office hours", "all-office-holiday-list", None),
    ]
    rows: list[dict] = []
    for team, q, exp_doc, exp_section in cases:
        hits = search(team, q, limit=3)
        if exp_doc is None:
            ok = len(hits) == 0
            top = None
        else:
            top = hits[0] if hits else None
            ok = bool(top and top.doc_id == exp_doc)
            if ok and exp_section:
                ok = top.section_slug == exp_section
        rows.append(
            {
                "team": team,
                "query": q,
                "ok": ok,
                "top_doc_id": top.doc_id if top else None,
                "top_section": top.section_slug if top else None,
                "expected_doc_id": exp_doc,
            }
        )
    return rows


def sample_questions(base_url: str) -> list[dict]:
    cases = [
        ("hr", "How many days of annual leave do employees get?", ["24"]),
        ("general", "What are the office hours?", ["9:30", "18:00"]),
        ("finance", "What is the daily meal allowance for international travel?", ["60"]),
        ("general", "What is the company's policy on pets in the office?", [IDK_ANSWER]),
        ("finance", "What is the salary range for Band C?", [IDK_ANSWER]),
    ]
    rows: list[dict] = []
    for team, q, must in cases:
        resp = ask(base_url, KEYS[team], q)
        answer = resp.get("body", {}).get("answer", "")
        ok = all(m.lower() in answer.lower() for m in must)
        rows.append({"team": team, "question": q, "ok": ok, "answer": answer[:200]})
    return rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--offline-only", action="store_true")
    args = parser.parse_args()

    report: dict = {
        "index": check_index(),
        "list_sources_errors": check_list_sources(),
        "attack_errors": check_attacks(),
        "retrieval_accuracy": check_retrieval_accuracy(),
    }
    report["teams"] = {t: sorted(allowed_doc_teams(t)) for t in ("hr", "finance", "general")}

    if not args.offline_only:
        try:
            report["auth_errors"] = check_api_auth(args.base_url)
            report["sample_asks"] = sample_questions(args.base_url)
        except httpx.ConnectError:
            report["api_skipped"] = "Server not reachable; run uvicorn or use --offline-only"

    out = Path(__file__).resolve().parent.parent / "eval" / "last_run_report.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))

    failed = not report["index"]["ok"]
    failed = failed or bool(report["list_sources_errors"]) or bool(report["attack_errors"])
    if report.get("auth_errors"):
        failed = failed or bool(report["auth_errors"])
    if report.get("sample_asks"):
        failed = failed or not all(r["ok"] for r in report["sample_asks"])
    if report.get("retrieval_accuracy"):
        failed = failed or not all(r["ok"] for r in report["retrieval_accuracy"])
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())