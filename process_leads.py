#!/usr/bin/env python3
"""Clean and score output from gosom/google-maps-scraper.

This script keeps business-level fields, removes duplicates, filters to India,
and prioritizes businesses with no or weak websites. It does not send outreach.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse


def norm(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (value or "").lower())


def clean_url(value: str) -> str:
    value = (value or "").strip()
    if not value:
        return ""
    if not value.startswith(("http://", "https://")):
        value = "https://" + value
    return value.rstrip("/")


def emails(value: str) -> list[str]:
    return sorted(set(re.findall(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", value or "", re.I)))


def parse_complete_address(row: dict) -> dict:
    raw = row.get("complete_address") or ""
    if not isinstance(raw, str):
        return {}
    try:
        parsed = json.loads(raw)
    except (ValueError, TypeError):
        return {}
    if not isinstance(parsed, dict):
        return {}
    return {
        "city": str(parsed.get("city", "") or ""),
        "state": str(parsed.get("state", "") or ""),
        "country": str(parsed.get("country", "") or ""),
    }


def is_india(row: dict) -> bool:
    text = " ".join(str(row.get(k, "")) for k in ("address", "country", "country_code"))
    if "india" in text.lower():
        return True
    code = str(row.get("country_code", "")).lower()
    if code in {"in", "ind"}:
        return True
    return parse_complete_address(row).get("country", "").lower() in {"in", "ind", "india"}


def generic_business_emails(found: list[str], cfg: dict) -> list[str]:
    personal = set(cfg.get("personal_email_domains", []))
    prefixes = set(cfg.get("generic_email_prefixes", []))
    keep_personal = cfg.get("keep_personal_email_domains", False)
    out = []
    for email in found:
        local, _, domain = email.lower().partition("@")
        if not keep_personal and domain in personal:
            continue
        if local.split("+")[0] in prefixes or domain not in personal:
            out.append(email.lower())
    return sorted(set(out))


def score(row: dict, business_emails: list[str]) -> tuple[int, str]:
    website = clean_url(row.get("website", ""))
    category = (row.get("category") or row.get("category_name") or "").lower()
    score = 0
    reasons = []
    if not website:
        score += 35
        reasons.append("no website listed")
    else:
        score += 8
        host = urlparse(website).netloc.lower()
        if host.startswith("www."):
            host = host[4:]
        if host in {"facebook.com", "instagram.com", "linktr.ee", "wa.me", "youtube.com"}:
            score += 27
            reasons.append("social-only website link")
    if business_emails:
        score += 15
        reasons.append("public business email found")
    if row.get("phone"):
        score += 8
        reasons.append("business phone listed")
    if row.get("review_count") or row.get("reviews_count"):
        score += 7
        reasons.append("active listing signal")
    if any(term in category for term in ("clinic", "salon", "gym", "restaurant", "hotel", "agency", "institute", "manufacturer", "exporter", "designer")):
        score += 15
        reasons.append("target niche")
    return min(score, 100), "; ".join(reasons)


def main() -> int:
    if len(sys.argv) != 4:
        print("Usage: process_leads.py config.json raw.csv cleaned.csv", file=sys.stderr)
        return 2
    cfg = json.loads(Path(sys.argv[1]).read_text())
    raw_path, out_path = Path(sys.argv[2]), Path(sys.argv[3])
    with raw_path.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    output = []
    seen = set()
    now = datetime.now(timezone.utc).isoformat()
    for row in rows:
        if cfg.get("only_india") and not is_india(row):
            continue
        website = clean_url(row.get("website", ""))
        if cfg.get("only_missing_website"):
            host = urlparse(website).netloc.lower()
            if host.startswith("www."):
                host = host[4:]
            social_only = host in {"facebook.com", "instagram.com", "linktr.ee", "wa.me", "youtube.com"}
            if website and not social_only:
                continue
        addr_parts = parse_complete_address(row)
        title = (row.get("title") or row.get("name") or "").strip()
        address = (row.get("address") or row.get("complete_address") or "").strip()
        phone = (row.get("phone") or "").strip()
        key = norm(website) or (norm(title) + "|" + norm(address)) or norm(phone)
        if not key or key in seen:
            continue
        seen.add(key)
        found = emails(" ".join(str(row.get(k, "")) for k in ("emails", "email", "contact_email")))
        business_emails = generic_business_emails(found, cfg)
        lead_score, reason = score(row, business_emails)
        output.append({
            "business_name": title,
            "category": row.get("category") or row.get("category_name") or "",
            "address": address,
            "city": row.get("city") or addr_parts.get("city", ""),
            "state": row.get("state") or addr_parts.get("state", ""),
            "country": row.get("country") or row.get("country_code") or addr_parts.get("country", ""),
            "public_business_phone": phone,
            "public_business_email": "; ".join(business_emails),
            "website": website,
            "website_status": "missing" if not website else "listed—manual quality check recommended",
            "source_listing_url": row.get("link") or row.get("url") or "",
            "rating": row.get("review_rating") or row.get("total_score") or "",
            "reviews": row.get("review_count") or row.get("reviews_count") or "",
            "lead_score": lead_score,
            "priority": "A" if lead_score >= 70 else ("B" if lead_score >= 50 else "C"),
            "qualification_reason": reason,
            "source_collected_at": now,
            "outreach_status": "not contacted"
        })
    output.sort(key=lambda r: (-int(r["lead_score"]), r["business_name"].lower()))
    fieldnames = list(output[0].keys()) if output else ["business_name", "lead_score"]
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(output)
    write_excel(out_path, output)
    print(json.dumps({"raw_rows": len(rows), "clean_rows": len(output), "output": str(out_path)}, ensure_ascii=False))
    return 0


def write_excel(csv_path: Path, rows: list[dict]) -> Path:
    xlsx_path = csv_path.with_suffix(".xlsx")
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font
        from openpyxl.utils import get_column_letter
    except ImportError:
        return xlsx_path
    wb = Workbook()
    ws = wb.active
    ws.title = "Leads"
    headers = list(csv_path_headers(csv_path, rows))
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for r in rows:
        ws.append([r.get(h, "") for h in headers])
    widths = {}
    for c, h in enumerate(headers, 1):
        col_vals = [str(r.get(h, "")) for r in rows] + [h]
        widths[c] = min(max(len(v) for v in col_vals) + 2, 60)
    for c, w in widths.items():
        ws.column_dimensions[get_column_letter(c)].width = w
    ws.auto_filter.ref = ws.dimensions
    ws.freeze_panes = "A2"
    wb.save(xlsx_path)
    return xlsx_path


def csv_path_headers(csv_path: Path, rows: list[dict]) -> list[str]:
    if rows:
        return list(rows[0].keys())
    with csv_path.open(newline="", encoding="utf-8") as f:
        return csv.DictReader(f).fieldnames or ["business_name", "lead_score"]


if __name__ == "__main__":
    raise SystemExit(main())
