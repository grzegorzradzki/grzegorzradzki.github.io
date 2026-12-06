#!/usr/bin/env python3
"""Synchronize _bibliography/papers.bib and _data/metrics.yml.

Sources (all free, keyless):
  1. ORCID public API  — canonical list of works managed by the author
  2. OpenAlex API      — additional ORCID-linked works, citation counts, h-index, abstracts
  3. Crossref (doi.org)— authoritative BibTeX metadata per DOI

Optional:
  If SCOPUS_API_KEY (and optionally SCOPUS_INSTTOKEN) are set in the environment,
  per-DOI Scopus citation counts are also queried and stored as `scopus_citations`.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import html
import os
from pathlib import Path
import re
import sys
import time
from typing import Any
import unicodedata

import bibtexparser
from bibtexparser.bparser import BibTexParser
import requests
import yaml

ORCID_ID = "0000-0002-0688-1764"
USER_AGENT = (
    "gradzki.github.io-publication-updater/1.0 "
    "(https://grzegorzradzki.github.io; mailto:noreply@github.com)"
)

ROOT = Path(__file__).resolve().parents[1]
BIB_PATH = ROOT / "_bibliography" / "papers.bib"
OVERRIDES_PATH = ROOT / "_bibliography" / "overrides.yml"
METRICS_PATH = ROOT / "_data" / "metrics.yml"

MONTH_MAP = {
    "1": "Jan", "01": "Jan", "jan": "Jan", "january": "Jan",
    "2": "Feb", "02": "Feb", "feb": "Feb", "february": "Feb",
    "3": "Mar", "03": "Mar", "mar": "Mar", "march": "Mar",
    "4": "Apr", "04": "Apr", "apr": "Apr", "april": "Apr",
    "5": "May", "05": "May", "may": "May",
    "6": "Jun", "06": "Jun", "jun": "Jun", "june": "Jun",
    "7": "Jul", "07": "Jul", "jul": "Jul", "july": "Jul",
    "8": "Aug", "08": "Aug", "aug": "Aug", "august": "Aug",
    "9": "Sep", "09": "Sep", "sep": "Sep", "sept": "Sep", "september": "Sep",
    "10": "Oct", "oct": "Oct", "october": "Oct",
    "11": "Nov", "nov": "Nov", "november": "Nov",
    "12": "Dec", "dec": "Dec", "december": "Dec",
}

VENUE_ABBR_RULES: list[tuple[str, str]] = [
    ("ieee access", "IEEE Access"),
    ("journal of intelligent", "JINT"),
    ("enterprise information systems", "Enterprise IS"),
    ("sensors", "Sensors"),
    ("energies", "Energies"),
    ("applied sciences", "Appl. Sci."),
    ("sustainability", "Sustainability"),
    ("mathematical biosciences and engineering", "MBE"),
    ("applied computer science", "ACS"),
    ("management and production engineering review", "MPER"),
    ("supply chain and logistics engineering", "SCaLE"),
    ("ifac-papersonline", "IFAC"),
    ("fuzzy systems", "FUZZ-IEEE"),
    ("information systems development", "ISD"),
    ("lecture notes in computer science", "LNCS"),
    ("lecture notes in networks and systems", "LNNS"),
    ("advances in intelligent systems and computing", "AISC"),
    ("studies in systems, decision and control", "Studies in Sys."),
]

FIELD_ORDER = [
    "abbr",
    "bibtex_show",
    "title",
    "author",
    "editor",
    "journal",
    "booktitle",
    "series",
    "volume",
    "number",
    "pages",
    "year",
    "month",
    "publisher",
    "doi",
    "isbn",
    "issn",
    "openalex_id",
    "openalex_citations",
    "scopus_citations",
    "selected",
    "award_name",
    "award",
    "html",
    "pdf",
    "code",
    "slides",
    "poster",
    "website",
    "abstract",
]

STOPWORDS = {
    "a", "an", "and", "approaches", "approach", "assessing", "based", "by",
    "for", "from", "in", "of", "on", "the", "to", "towards", "toward", "under",
    "used", "with",
}


def norm_doi(raw: str | None, aliases: dict[str, str] | None = None) -> str:
    if not raw:
        return ""
    d = raw.strip()
    d = re.sub(r"^https?://(dx\.)?doi\.org/", "", d, flags=re.I)
    d = re.sub(r"^doi:\s*", "", d, flags=re.I)
    d = d.strip().lower()
    if aliases and d in aliases:
        d = aliases[d].lower()
    return d


def norm_title_key(title: str) -> str:
    clean = re.sub(r"<[^>]+>", " ", title or "")
    clean = unicodedata.normalize("NFKD", clean)
    clean = "".join(ch for ch in clean if ch.isalnum())
    return clean.lower()


def ascii_slug(text: str) -> str:
    text = text.replace("ł", "l").replace("Ł", "L")
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in nfkd if ch.isascii() and ch.isalpha()).lower()


def load_overrides() -> tuple[list[str], dict[str, str], dict[str, dict[str, Any]], list[dict[str, Any]]]:
    if not OVERRIDES_PATH.exists():
        return [], {}, {}, []
    data = yaml.safe_load(OVERRIDES_PATH.read_text(encoding="utf-8")) or {}
    aliases = {
        norm_doi(k): norm_doi(v)
        for k, v in (data.get("doi_aliases") or {}).items()
    }
    extra = [norm_doi(d, aliases) for d in (data.get("extra_dois") or []) if d]
    entries = {
        norm_doi(k, aliases): (v or {})
        for k, v in (data.get("entries") or {}).items()
    }
    manual = [dict(m) for m in (data.get("manual_entries") or []) if isinstance(m, dict)]
    return extra, aliases, entries, manual


def load_existing_bib(aliases: dict[str, str]) -> dict[str, dict[str, str]]:
    if not BIB_PATH.exists():
        return {}
    raw = BIB_PATH.read_text(encoding="utf-8")
    raw = re.sub(r"\A---\s*\n.*?\n---\s*\n?", "", raw, flags=re.S)
    if not raw.strip():
        return {}
    parser = BibTexParser(common_strings=True)
    parser.ignore_nonstandard_types = False
    db = bibtexparser.loads(raw, parser=parser)
    by_doi: dict[str, dict[str, str]] = {}
    for entry in db.entries:
        d = norm_doi(entry.get("doi") or entry.get("DOI"), aliases)
        if d:
            by_doi[d] = {k.lower(): str(v) for k, v in entry.items()}
            by_doi[d]["ENTRYTYPE"] = entry.get("ENTRYTYPE", "article").lower()
            by_doi[d]["ID"] = entry.get("ID", "")
    return by_doi


def get_json(session: requests.Session, url: str, headers: dict[str, str] | None = None) -> Any:
    hdrs = {"Accept": "application/json", **(headers or {})}
    for attempt in range(3):
        resp = session.get(url, headers=hdrs, timeout=25)
        if resp.status_code == 200:
            return resp.json()
        if resp.status_code in (429, 500, 502, 503, 504) and attempt < 2:
            time.sleep(2 ** attempt)
            continue
        resp.raise_for_status()
    raise RuntimeError(f"Unreachable: {url}")


def fetch_orcid_works(session: requests.Session, aliases: dict[str, str]) -> list[dict[str, Any]]:
    data = get_json(session, f"https://pub.orcid.org/v3.0/{ORCID_ID}/works")
    works: list[dict[str, Any]] = []
    for group in data.get("group", []):
        summaries = group.get("work-summary") or []
        if not summaries:
            continue
        s = summaries[0]
        ext_ids = (s.get("external-ids") or {}).get("external-id") or []
        doi = ""
        for eid in ext_ids:
            if (eid.get("external-id-type") or "").lower() == "doi":
                doi = norm_doi(eid.get("external-id-value"), aliases)
                if doi:
                    break
        title = (((s.get("title") or {}).get("title") or {}).get("value") or "").strip()
        pub_date = s.get("publication-date") or {}
        year = ((pub_date.get("year") or {}).get("value") or "").strip()
        wtype = (s.get("type") or "journal-article").lower()
        journal = ((s.get("journal-title") or {}).get("value") or "").strip()
        works.append({"doi": doi, "title": title, "year": year, "orcid_type": wtype, "journal": journal})
    return works


def reconstruct_abstract(inv_idx: dict[str, list[int]] | None) -> str:
    if not inv_idx:
        return ""
    positions: list[tuple[int, str]] = []
    for word, idxs in inv_idx.items():
        for pos in idxs:
            positions.append((pos, word))
    if not positions:
        return ""
    positions.sort(key=lambda x: x[0])
    text = " ".join(w for _, w in positions)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"^abstract[:.\s-]+", "", text, flags=re.I).strip()
    return text


def fetch_openalex_data(
    session: requests.Session, aliases: dict[str, str]
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    author = get_json(session, f"https://api.openalex.org/authors/https://orcid.org/{ORCID_ID}")
    works_resp = get_json(
        session,
        f"https://api.openalex.org/works?filter=authorships.author.orcid:{ORCID_ID}&per-page=200",
    )
    by_doi: dict[str, dict[str, Any]] = {}
    for w in works_resp.get("results", []):
        d = norm_doi(w.get("doi"), aliases)
        if not d:
            continue
        oa_id = (w.get("id") or "").rsplit("/", 1)[-1]
        by_doi[d] = {
            "doi": d,
            "openalex_id": oa_id,
            "citations": int(w.get("cited_by_count") or 0),
            "abstract": reconstruct_abstract(w.get("abstract_inverted_index")),
            "title": (w.get("title") or "").strip(),
            "year": str(w.get("publication_year") or ""),
        }
    return by_doi, author


def fetch_single_openalex_work(session: requests.Session, doi: str) -> dict[str, Any] | None:
    resp = session.get(
        f"https://api.openalex.org/works/https://doi.org/{doi}",
        headers={"Accept": "application/json"},
        timeout=20,
    )
    if resp.status_code != 200:
        return None
    w = resp.json()
    oa_id = (w.get("id") or "").rsplit("/", 1)[-1]
    return {
        "doi": doi,
        "openalex_id": oa_id,
        "citations": int(w.get("cited_by_count") or 0),
        "abstract": reconstruct_abstract(w.get("abstract_inverted_index")),
        "title": (w.get("title") or "").strip(),
        "year": str(w.get("publication_year") or ""),
    }


def fetch_crossref_bibtex(session: requests.Session, doi: str) -> dict[str, str] | None:
    headers = {"Accept": "application/x-bibtex; charset=utf-8"}
    for attempt in range(3):
        resp = session.get(f"https://doi.org/{doi}", headers=headers, timeout=25, allow_redirects=True)
        if resp.status_code == 200 and "@" in resp.text:
            bib_text = re.sub(
                r"(\bmonth\s*=\s*)([A-Za-z0-9]+)(?=\s*[,}])",
                r"\1{\2}",
                resp.text,
                flags=re.I,
            )
            parser = BibTexParser(common_strings=True, interpolate_strings=False)
            parser.ignore_nonstandard_types = False
            db = bibtexparser.loads(bib_text, parser=parser)
            if db.entries:
                raw = db.entries[0]
                out = {k.lower(): str(v) for k, v in raw.items()}
                out["ENTRYTYPE"] = raw.get("ENTRYTYPE", "article").lower()
                return out
        if resp.status_code in (429, 500, 502, 503, 504) and attempt < 2:
            time.sleep(2 ** attempt)
            continue
        break
    return None


def fetch_scopus_citations(session: requests.Session, doi: str) -> int | None:
    api_key = os.environ.get("SCOPUS_API_KEY", "").strip()
    if not api_key:
        return None
    headers = {"X-ELS-APIKey": api_key, "Accept": "application/json"}
    insttoken = os.environ.get("SCOPUS_INSTTOKEN", "").strip()
    if insttoken:
        headers["X-ELS-Insttoken"] = insttoken
    resp = session.get(
        "https://api.elsevier.com/content/search/scopus",
        headers=headers,
        params={"query": f"DOI({doi})", "field": "citedby-count"},
        timeout=20,
    )
    if resp.status_code != 200:
        return None
    entries = (resp.json().get("search-results") or {}).get("entry") or []
    if entries and "citedby-count" in entries[0]:
        try:
            return int(entries[0]["citedby-count"])
        except (TypeError, ValueError):
            return None
    return None


def fix_author_casing(author_str: str) -> str:
    parts = [p.strip() for p in re.split(r"\s+and\s+", author_str) if p.strip()]
    fixed: list[str] = []
    for p in parts:
        tokens = [t.strip() for t in p.split(",")]
        new_tokens = []
        for tok in tokens:
            letters = [ch for ch in tok if ch.isalpha()]
            if len(letters) > 2 and all(ch.isupper() for ch in letters):
                tok = "-".join(seg.capitalize() for seg in tok.split("-"))
            new_tokens.append(tok)
        fixed.append(", ".join(new_tokens))
    return " and ".join(fixed)


def clean_single_line(val: str) -> str:
    val = html.unescape(str(val))
    val = re.sub(r"\s+", " ", val).strip()
    # Balance braces so BibTeX parser never chokes on stray '{' or '}' in abstracts
    depth = 0
    balanced: list[str] = []
    for ch in val:
        if ch == "{":
            depth += 1
            balanced.append(ch)
        elif ch == "}":
            if depth > 0:
                depth -= 1
                balanced.append(ch)
        else:
            balanced.append(ch)
    val = "".join(balanced) + ("}" * depth)
    return val


def infer_abbr(entry: dict[str, str]) -> str:
    haystack = " ".join(
        entry.get(k, "") for k in ("journal", "booktitle", "series", "collection")
    ).lower()
    for needle, label in VENUE_ABBR_RULES:
        if needle in haystack:
            return label
    etype = entry.get("ENTRYTYPE", "article").lower()
    if etype in ("inproceedings", "conference"):
        return "Conf."
    if etype in ("inbook", "incollection"):
        return "Chapter"
    return "Journal"


def make_bib_key(entry: dict[str, str], used: set[str]) -> str:
    author = entry.get("author", "radzki")
    first_author = re.split(r"\s+and\s+", author)[0]
    surname = first_author.split(",")[0].strip().split()[-1] if first_author else "radzki"
    surname_slug = ascii_slug(surname) or "radzki"
    year = re.sub(r"\D", "", entry.get("year", ""))[:4] or "0000"
    words = [ascii_slug(w) for w in re.findall(r"[A-Za-zÀ-ž]+", entry.get("title", ""))]
    word = next((w for w in words if len(w) >= 4 and w not in STOPWORDS), (words[0] if words else "paper"))
    base = f"{surname_slug}{year}{word}"
    key = base
    suffix_idx = 0
    while key in used:
        suffix_idx += 1
        key = f"{base}{chr(ord('a') + suffix_idx - 1)}"
    used.add(key)
    return key


def normalize_entry(raw: dict[str, str], doi: str, oa_info: dict[str, Any] | None) -> dict[str, str]:
    entry: dict[str, str] = {}
    etype = raw.get("ENTRYTYPE", "article").lower()
    if etype not in {"article", "inproceedings", "incollection", "inbook", "book", "misc"}:
        etype = "article"
    if etype == "inbook" and raw.get("booktitle"):
        etype = "incollection"
    entry["ENTRYTYPE"] = etype

    for k, v in raw.items():
        kl = k.lower()
        if kl in {"entrytype", "id", "url", "collection"} or not str(v).strip():
            continue
        entry[kl] = clean_single_line(v)

    if doi:
        entry["doi"] = doi
    if "author" in entry:
        entry["author"] = fix_author_casing(entry["author"])
    if "pages" in entry:
        entry["pages"] = re.sub(r"\s*[–—-]+\s*", "--", entry["pages"])
    if "month" in entry:
        m = MONTH_MAP.get(entry["month"].strip().lower().rstrip("."))
        if m:
            entry["month"] = m
        else:
            entry.pop("month", None)

    # All-caps titles from some Polish journals -> preserve acronyms like UAV/UAVs/NP/VRP/PaaS
    title = entry.get("title", "")
    alpha = [c for c in title if c.isalpha()]
    if len(alpha) > 10 and sum(c.isupper() for c in alpha) / len(alpha) > 0.85:
        title = title.title()
        for acr in ("Uavs", "Uav", "Vrp", "Isd", "Paas", "Np"):
            title = re.sub(rf"\b{acr}\b", {"Uavs": "UAVs", "Paas": "PaaS"}.get(acr, acr.upper()), title)
        for small in ("In", "Of", "To", "And", "For", "With", "On", "A", "An", "The"):
            title = re.sub(rf"(?<!^)\b{small}\b", small.lower(), title)
        entry["title"] = title

    if oa_info:
        if oa_info.get("openalex_id"):
            entry["openalex_id"] = oa_info["openalex_id"]
        entry["openalex_citations"] = str(oa_info.get("citations", 0))
        if oa_info.get("abstract") and not entry.get("abstract"):
            entry["abstract"] = clean_single_line(oa_info["abstract"])

    entry["bibtex_show"] = "true"
    entry["abbr"] = entry.get("abbr") or infer_abbr(entry)
    return entry


def format_bib_entry(entry: dict[str, str]) -> str:
    etype = entry["ENTRYTYPE"]
    bib_id = entry["ID"]
    lines = [f"@{etype}{{{bib_id},"]
    ordered_keys = [k for k in FIELD_ORDER if k in entry]
    extra_keys = sorted(
        k for k in entry.keys() if k not in set(FIELD_ORDER) | {"ENTRYTYPE", "ID", "hidden"}
    )
    all_keys = ordered_keys + extra_keys
    for idx, k in enumerate(all_keys):
        comma = "," if idx < len(all_keys) - 1 else ""
        lines.append(f"  {k} = {{{entry[k]}}}{comma}")
    lines.append("}")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true", help="Print summary without writing files")
    ap.add_argument("--refresh-crossref", action="store_true", help="Re-fetch Crossref BibTeX even if cached")
    ap.add_argument("--allow-shrink", action="store_true", help="Allow fewer entries than currently in papers.bib")
    args = ap.parse_args()

    extra_dois, aliases, per_entry_overrides, manual_entries = load_overrides()
    existing_by_doi = load_existing_bib(aliases)

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})

    orcid_works = fetch_orcid_works(session, aliases)
    oa_by_doi, oa_author = fetch_openalex_data(session, aliases)

    ordered_dois: list[str] = []
    seen_dois: set[str] = set()
    orcid_fallback_by_doi: dict[str, dict[str, Any]] = {}
    fallback_without_doi: list[dict[str, Any]] = []

    for w in orcid_works:
        d = w["doi"]
        if d:
            orcid_fallback_by_doi[d] = w
            if d not in seen_dois:
                seen_dois.add(d)
                ordered_dois.append(d)
        else:
            fallback_without_doi.append(w)

    for d in list(oa_by_doi.keys()) + extra_dois:
        if d and d not in seen_dois:
            seen_dois.add(d)
            ordered_dois.append(d)

    entries: list[dict[str, str]] = []
    seen_title_keys: set[str] = set()

    for doi in ordered_dois:
        oa_info = oa_by_doi.get(doi)
        if oa_info is None:
            oa_info = fetch_single_openalex_work(session, doi)

        cached = None if args.refresh_crossref else existing_by_doi.get(doi)
        raw = cached or fetch_crossref_bibtex(session, doi)
        if raw is None:
            fb = orcid_fallback_by_doi.get(doi) or oa_info or {}
            if not fb.get("title"):
                print(f"[WARN] Could not resolve metadata for DOI {doi}", file=sys.stderr)
                continue
            raw = {
                "ENTRYTYPE": "article",
                "title": fb.get("title", ""),
                "author": "Radzki, Grzegorz",
                "year": str(fb.get("year") or ""),
                "journal": fb.get("journal", ""),
            }

        entry = normalize_entry(raw, doi, oa_info)

        scopus_cites = fetch_scopus_citations(session, doi)
        if scopus_cites is not None:
            entry["scopus_citations"] = str(scopus_cites)

        override = per_entry_overrides.get(doi) or {}
        if override.get("hidden") is True or str(override.get("hidden", "")).lower() == "true":
            continue
        for ok, ov in override.items():
            if ok == "hidden":
                continue
            entry[ok.lower()] = clean_single_line(str(ov))

        tkey = norm_title_key(entry.get("title", ""))
        if tkey and tkey in seen_title_keys:
            continue
        if tkey:
            seen_title_keys.add(tkey)

        entries.append(entry)

    for fb in fallback_without_doi:
        tkey = norm_title_key(fb.get("title", ""))
        if not tkey or tkey in seen_title_keys:
            continue
        seen_title_keys.add(tkey)
        entries.append(
            normalize_entry(
                {
                    "ENTRYTYPE": "article",
                    "title": fb["title"],
                    "author": "Radzki, Grzegorz",
                    "year": fb.get("year", ""),
                    "journal": fb.get("journal", ""),
                },
                "",
                None,
            )
        )

    for m in manual_entries:
        mdoi = norm_doi(m.get("doi"), aliases)
        entry = normalize_entry({k: str(v) for k, v in m.items()}, mdoi, oa_by_doi.get(mdoi) if mdoi else None)
        tkey = norm_title_key(entry.get("title", ""))
        if not tkey or tkey in seen_title_keys:
            continue
        seen_title_keys.add(tkey)
        entries.append(entry)

    prev_count = len(existing_by_doi)
    if prev_count > 0 and len(entries) < int(prev_count * 0.9) and not args.allow_shrink:
        print(
            f"[ERROR] Refusing to shrink papers.bib from {prev_count} to {len(entries)} entries.",
            file=sys.stderr,
        )
        return 1
    if len(entries) < 20:
        print(f"[ERROR] Too few entries ({len(entries)}); aborting to protect site data.", file=sys.stderr)
        return 1

    MONTH_RANK = {v: i for i, v in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}
    entries.sort(
        key=lambda e: (
            int(re.sub(r"\D", "", e.get("year", "0"))[:4] or 0),
            MONTH_RANK.get(e.get("month", ""), 0),
            e.get("title", "").lower(),
        ),
        reverse=True,
    )

    used_keys: set[str] = set()
    for e in entries:
        e["ID"] = make_bib_key(e, used_keys)

    bib_content = "---\n---\n\n" + "\n\n".join(format_bib_entry(e) for e in entries) + "\n"

    summary_stats = oa_author.get("summary_stats") or {}
    # Keep `updated` stable if neither bibliography nor metrics numbers changed
    existing_metrics = (
        yaml.safe_load(METRICS_PATH.read_text(encoding="utf-8"))
        if METRICS_PATH.exists()
        else {}
    ) or {}
    new_metrics = {
        "works_count": len(entries),
        "cited_by_count": int(oa_author.get("cited_by_count") or 0),
        "h_index": int(summary_stats.get("h_index") or 0),
        "i10_index": int(summary_stats.get("i10_index") or 0),
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }
    prev_bib = BIB_PATH.read_text(encoding="utf-8") if BIB_PATH.exists() else ""
    same_numbers = all(
        existing_metrics.get(k) == new_metrics[k]
        for k in ("works_count", "cited_by_count", "h_index", "i10_index")
    )
    if prev_bib == bib_content and same_numbers and existing_metrics.get("updated"):
        new_metrics["updated"] = existing_metrics["updated"]

    metrics_content = (
        "# Auto-generated by scripts/update_publications.py from ORCID + OpenAlex.\n"
        + yaml.safe_dump(new_metrics, sort_keys=False, allow_unicode=True)
    )

    print(
        f"Collected {len(entries)} publications | "
        f"citations={new_metrics['cited_by_count']} | h-index={new_metrics['h_index']}"
    )
    if args.dry_run:
        return 0

    BIB_PATH.write_text(bib_content, encoding="utf-8")
    METRICS_PATH.write_text(metrics_content, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
