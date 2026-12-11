#!/usr/bin/env python3
"""Tier 1 calibration & sensitivity benchmark across real public pre-LLM and 2024-2025 corpora."""

from __future__ import annotations

import argparse
import html as html_lib
import json
import math
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

CAL_DIR = Path(__file__).resolve().parent
REPO_ROOT = CAL_DIR.parent.parent
SCRIPTS_DIR = REPO_ROOT / "skills" / "unslop-write" / "scripts"
CORPUS_PATH = CAL_DIR / "corpus.json"
MANIFEST_PATH = REPO_ROOT / "benchmarks" / "results" / "manifest.json"
RESULTS_PATH = REPO_ROOT / "benchmarks" / "results" / "calibration.json"

USER_AGENT = "unslop-write-benchmark/1.1 (https://github.com/RetsardCo/unslop-write)"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import audit  # noqa: E402

PEP_IDS = [
    "0008", "0020", "0257", "0333", "0343",
    "0380", "0405", "0484", "0492", "0498",
    "0506", "0515", "0526", "0557", "0572",
    "0585", "0586", "0591", "0593", "0604",
]

RFC_IDS = [
    1918, 2119, 2616, 2822, 3986,
    4180, 5246, 5322, 6749, 7230,
    7231, 7519, 7540, 8259, 8446,
    4648, 5789, 6455, 7617, 8174,
]

PYTHON_PRE2022_RELEASES = [
    "python-350", "python-351", "python-352", "python-353", "python-354",
    "python-360", "python-361", "python-362", "python-363", "python-364",
    "python-365", "python-366", "python-367", "python-368", "python-370",
    "python-371", "python-372", "python-373", "python-374", "python-375",
    "python-376", "python-377", "python-378", "python-379", "python-380",
    "python-381", "python-382", "python-383", "python-384", "python-385",
    "python-386", "python-387", "python-388", "python-389", "python-390",
    "python-391", "python-392", "python-394", "python-395", "python-396",
    "python-397", "python-398", "python-399", "python-3100", "python-3101",
]

GUTENBERG_IDS = [
    1342, 11, 1661, 84, 2701, 74, 76, 98, 1400, 345,
    174, 46, 1260, 768, 215, 219, 43, 35, 36, 1184,
    2591, 120, 16, 55, 244, 158, 161, 145, 514, 1080,
]


def _http_get(url: str, timeout: int = 25, retries: int = 5) -> bytes:
    import urllib.error
    import urllib.request

    last_err: Optional[Exception] = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            last_err = exc
            wait_s = 4.0 * (2 ** attempt) if exc.code in (429, 503) else 1.5 * (2 ** attempt)
            time.sleep(wait_s)
        except Exception as exc:
            last_err = exc
            time.sleep(1.5 * (2 ** attempt))
    raise RuntimeError(f"Failed fetching {url}: {last_err}")


def _reconstruct_openalex_abstract(inv_idx: Optional[Dict[str, List[int]]]) -> str:
    if not inv_idx or not isinstance(inv_idx, dict):
        return ""
    max_pos = -1
    for positions in inv_idx.values():
        for p in positions:
            if p > max_pos:
                max_pos = p
    if max_pos < 0 or max_pos > 2000:
        return ""
    words = [""] * (max_pos + 1)
    for token, positions in inv_idx.items():
        for p in positions:
            if 0 <= p <= max_pos:
                words[p] = token
    text = " ".join(w for w in words if w)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"^(?:Abstract|ABSTRACT|Summary)[:.\s]+", "", text).strip()
    return text


def _fetch_openalex_batch(
    filter_expr: str,
    target_count: int,
    seen_ids: Set[str],
    sort_expr: str = "cited_by_count:desc",
    min_words: int = 70,
    max_words: int = 450,
) -> List[Dict[str, Any]]:
    import urllib.parse

    docs: List[Dict[str, Any]] = []
    page = 1
    while len(docs) < target_count and page <= 8:
        params = urllib.parse.urlencode(
            {
                "filter": filter_expr,
                "sort": sort_expr,
                "per-page": "200",
                "page": str(page),
                "select": "id,doi,title,publication_year,abstract_inverted_index",
            }
        )
        url = f"https://api.openalex.org/works?{params}"
        payload = json.loads(_http_get(url).decode("utf-8"))
        results = payload.get("results", [])
        if not results:
            break
        for w in results:
            wid = str(w.get("id", ""))
            if not wid or wid in seen_ids:
                continue
            abs_text = _reconstruct_openalex_abstract(w.get("abstract_inverted_index"))
            word_count = len(abs_text.split())
            if word_count < min_words or word_count > max_words:
                continue
            if "http://" in abs_text or "https://" in abs_text:
                continue
            if not re.match(r"^[A-Z]", abs_text):
                continue
            seen_ids.add(wid)
            docs.append(
                {
                    "id": wid,
                    "doi": w.get("doi"),
                    "year": w.get("publication_year"),
                    "title": w.get("title"),
                    "source_url": w.get("doi") or wid,
                    "text": abs_text,
                }
            )
            if len(docs) >= target_count:
                break
        page += 1
        time.sleep(1.0)
    return docs


def _extract_pep_prose(raw_text: str) -> str:
    lines = raw_text.splitlines()
    body_start = 0
    for idx, line in enumerate(lines):
        if line.strip() == "":
            body_start = idx + 1
            break
    prose_lines: List[str] = []
    in_code = False
    for line in lines[body_start:]:
        s = line.strip()
        if s.startswith(".. ") or s.endswith("::"):
            in_code = True
            continue
        if in_code:
            if s == "" or line.startswith((" ", "\t")):
                continue
            in_code = False
        if re.match(r"^[=\-~`^#*+]{3,}$", s):
            continue
        if s.startswith(("Copyright", "This document has been placed in the public domain")):
            break
        if len(s) >= 25 and not line.startswith(("    ", "\t")) and not s.startswith((":", "|", "+--")):
            clean = re.sub(r"``([^`]+)``", r"`\1`", s)
            clean = re.sub(r":\w+:`([^`]+)`", r"`\1`", clean)
            prose_lines.append(clean)
        elif s == "" and prose_lines and prose_lines[-1] != "":
            prose_lines.append("")
    text = "\n".join(prose_lines)
    paras = [re.sub(r"\s+", " ", p).strip() for p in text.split("\n\n") if len(p.split()) >= 25]
    selected: List[str] = []
    words = 0
    for p in paras:
        selected.append(p)
        words += len(p.split())
        if words >= 220:
            break
    return "\n\n".join(selected)


def _extract_rfc_prose(raw_text: str) -> str:
    cleaned = re.sub(r"\x0c", "\n", raw_text)
    lines = cleaned.splitlines()
    started = False
    paras: List[str] = []
    cur: List[str] = []
    for line in lines:
        s = line.strip()
        if not started:
            if re.match(r"^1\.\s+Introduction\b", s, re.IGNORECASE):
                started = True
            continue
        if re.match(r"^\[Page \d+\]$", s) or "Standards Track" in s or "Request for Comments" in s:
            continue
        if re.match(r"^\d+(?:\.\d+)*\.\s+[A-Z]", s):
            if cur:
                paras.append(" ".join(cur))
                cur = []
            continue
        if s == "":
            if cur:
                paras.append(" ".join(cur))
                cur = []
        elif not re.search(r"[|+]{2,}|<-+->|==+>", s) and len(s) >= 15:
            cur.append(s)
    if cur:
        paras.append(" ".join(cur))
    good = [re.sub(r"\s+", " ", p).strip() for p in paras if 25 <= len(p.split()) <= 180]
    selected: List[str] = []
    words = 0
    for p in good:
        selected.append(p)
        words += len(p.split())
        if words >= 220:
            break
    return "\n\n".join(selected)


def _extract_python_release_prose(raw_html: str) -> str:
    m = re.search(r'<article class="text">(.*?)</article>', raw_html, re.DOTALL | re.IGNORECASE)
    region = m.group(1) if m else raw_html
    p_blocks = re.findall(r"<(?:p|li)[^>]*>(.*?)</(?:p|li)>", region, re.DOTALL | re.IGNORECASE)
    paras: List[str] = []
    for pb in p_blocks:
        txt = re.sub(r"<[^>]+>", " ", pb)
        txt = html_lib.unescape(re.sub(r"\s+", " ", txt)).strip()
        if (
            len(txt.split()) >= 10
            and "MD5" not in txt
            and "SHA" not in txt
            and not txt.startswith(("Download", "Windows", "macOS", "Gzipped", "XZ compressed"))
        ):
            paras.append(txt)
        if sum(len(x.split()) for x in paras) >= 160:
            break
    return "\n\n".join(paras)


def _extract_gutenberg_prose(raw_text: str) -> str:
    start_m = re.search(r"\*\*\*\s*START OF (?:THE|THIS) PROJECT GUTENBERG EBOOK.*?\*\*\*", raw_text, re.IGNORECASE)
    end_m = re.search(r"\*\*\*\s*END OF (?:THE|THIS) PROJECT GUTENBERG EBOOK", raw_text, re.IGNORECASE)
    body = raw_text[start_m.end() if start_m else 0 : end_m.start() if end_m else len(raw_text)]
    body = body.replace("\r\n", "\n")
    paras = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", body)]
    # Skip frontmatter/TOC by picking middle-beginning narrative paragraphs with >= 35 words
    narrative_paras = [
        p for p in paras
        if 35 <= len(p.split()) <= 200
        and not p.isupper()
        and not re.match(r"^(?:CHAPTER|BOOK|PART|ACT|SCENE|CONTENTS|PREFACE|INTRODUCTION)\b", p, re.IGNORECASE)
        and "Project Gutenberg" not in p
    ]
    start_idx = min(3, max(0, len(narrative_paras) // 10))
    selected: List[str] = []
    words = 0
    for p in narrative_paras[start_idx:]:
        selected.append(p)
        words += len(p.split())
        if words >= 220:
            break
    return "\n\n".join(selected)


def fetch_corpus(reuse_existing: bool = False) -> Dict[str, Any]:
    existing_splits: Dict[str, Any] = {}
    if reuse_existing and CORPUS_PATH.is_file():
        existing_splits = json.loads(CORPUS_PATH.read_text(encoding="utf-8")).get("splits", {})

    seen_oa: Set[str] = set()
    for oa_key in ("research_dev", "research_heldout", "esl_anglophone", "esl_non_anglophone", "sensitivity_2024_2025"):
        for d in existing_splits.get(oa_key, []):
            if d.get("id"):
                seen_oa.add(d["id"])

    if len(existing_splits.get("research_dev", [])) >= 30:
        research_dev = existing_splits["research_dev"][:30]
    else:
        print("Fetching OpenAlex research_dev (2012-2015, n=30)...", file=sys.stderr)
        research_dev = _fetch_openalex_batch(
            "publication_year:2012-2015,has_abstract:true,language:en,type:article",
            30,
            seen_oa,
        )

    if len(existing_splits.get("research_heldout", [])) >= 100:
        research_heldout = existing_splits["research_heldout"][:100]
    else:
        print("Fetching OpenAlex research_heldout (2016-2018, n=100)...", file=sys.stderr)
        research_heldout = _fetch_openalex_batch(
            "publication_year:2016-2018,has_abstract:true,language:en,type:article",
            100,
            seen_oa,
        )

    if len(existing_splits.get("esl_anglophone", [])) >= 50:
        esl_anglo = existing_splits["esl_anglophone"][:50]
    else:
        print("Fetching OpenAlex ESL Anglophone (2012-2018, n=50)...", file=sys.stderr)
        esl_anglo = _fetch_openalex_batch(
            "publication_year:2012-2018,has_abstract:true,language:en,type:article,authorships.institutions.country_code:US|GB|CA|AU",
            50,
            seen_oa,
        )

    if len(existing_splits.get("esl_non_anglophone", [])) >= 50:
        esl_non_anglo = existing_splits["esl_non_anglophone"][:50]
    else:
        print("Fetching OpenAlex ESL Non-Anglophone (2012-2018, n=50)...", file=sys.stderr)
        esl_non_anglo = _fetch_openalex_batch(
            "publication_year:2012-2018,has_abstract:true,language:en,type:article,authorships.institutions.country_code:CN|JP|KR|DE|FR|BR",
            50,
            seen_oa,
        )

    if len(existing_splits.get("sensitivity_2024_2025", [])) >= 50:
        sens_2024_2025 = existing_splits["sensitivity_2024_2025"][:50]
    else:
        time.sleep(2.0)
        print("Fetching OpenAlex 2024-2025 excess-vocab cohort (n=50)...", file=sys.stderr)
        sens_2024_2025 = _fetch_openalex_batch(
            "publication_year:2024-2025,has_abstract:true,language:en,type:article,"
            "abstract.search:delve|tapestry|intricate|pivotal|paramount|meticulous|underscore|realm",
            50,
            seen_oa,
            sort_expr="cited_by_count:desc",
        )

    print("Fetching technical PEPs + RFCs (n=30)...", file=sys.stderr)
    technical_docs: List[Dict[str, Any]] = []
    for pep in PEP_IDS:
        if len([d for d in technical_docs if d["id"].startswith("pep-")]) >= 15:
            break
        url = f"https://raw.githubusercontent.com/python/peps/main/peps/pep-{pep}.rst"
        raw = _http_get(url).decode("utf-8", "replace")
        txt = _extract_pep_prose(raw)
        if len(txt.split()) >= 60:
            technical_docs.append({"id": f"pep-{pep}", "source_url": url, "year": "pre-2020", "text": txt})
    for rfc in RFC_IDS:
        if len(technical_docs) >= 30:
            break
        url = f"https://www.rfc-editor.org/rfc/rfc{rfc}.txt"
        raw = _http_get(url).decode("utf-8", "replace")
        txt = _extract_rfc_prose(raw)
        if len(txt.split()) >= 60:
            technical_docs.append({"id": f"rfc-{rfc}", "source_url": url, "year": "pre-2020", "text": txt})

    print("Fetching pre-2022 Python release announcements (n=30)...", file=sys.stderr)
    everyday_docs: List[Dict[str, Any]] = []
    for rel in PYTHON_PRE2022_RELEASES:
        if len(everyday_docs) >= 30:
            break
        url = f"https://www.python.org/downloads/release/{rel}/"
        raw = _http_get(url).decode("utf-8", "replace")
        txt = _extract_python_release_prose(raw)
        if len(txt.split()) >= 45:
            everyday_docs.append({"id": rel, "source_url": url, "year": "pre-2022", "text": txt})

    if len(existing_splits.get("narrative_heldout", [])) >= 30 and reuse_existing:
        narrative_docs = existing_splits["narrative_heldout"][:30]
    else:
        print("Fetching Project Gutenberg classic narrative excerpts (n=30)...", file=sys.stderr)
        narrative_docs = []
        for gid in GUTENBERG_IDS:
            url = f"https://www.gutenberg.org/cache/epub/{gid}/pg{gid}.txt"
            raw = _http_get(url).decode("utf-8", "replace")
            txt = _extract_gutenberg_prose(raw)
            if len(txt.split()) >= 80:
                narrative_docs.append({"id": f"pg-{gid}", "source_url": url, "year": "pre-1928", "text": txt})

    fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    corpus = {
        "fetched_at_utc": fetched_at,
        "splits": {
            "research_dev": research_dev,
            "research_heldout": research_heldout,
            "esl_anglophone": esl_anglo,
            "esl_non_anglophone": esl_non_anglo,
            "technical_heldout": technical_docs,
            "everyday_heldout": everyday_docs,
            "narrative_heldout": narrative_docs,
            "sensitivity_2024_2025": sens_2024_2025,
        },
    }
    manifest = {
        "fetched_at_utc": fetched_at,
        "user_agent": USER_AGENT,
        "split_counts": {k: len(v) for k, v in corpus["splits"].items()},
        "caveats": {
            "esl_proxy": "OpenAlex institutional country_code (US|GB|CA|AU vs CN|JP|KR|DE|FR|BR) is a geographic institutional affiliation proxy rather than verified author L1.",
            "sensitivity_cohort": "2024-2025 abstracts are queried for Kobak et al. (2025) excess words rather than LLM ground truth; audit.py is a deterministic pattern checklist, not an AI detector.",
        },
        "sources": {
            k: [{"id": d["id"], "source_url": d["source_url"], "year": d.get("year")} for d in v]
            for k, v in corpus["splits"].items()
        },
    }
    CORPUS_PATH.parent.mkdir(parents=True, exist_ok=True)
    CORPUS_PATH.write_text(json.dumps(corpus, indent=2) + "\n", encoding="utf-8")
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Saved corpus to {CORPUS_PATH} and manifest to {MANIFEST_PATH}", file=sys.stderr)
    return corpus


def wilson_ci(successes: int, total: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    if total <= 0:
        return (0.0, 0.0)
    p = successes / total
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p + z2 / (2.0 * total)) / denom
    margin = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * total)) / total)) / denom
    return (round(max(0.0, center - margin), 4), round(min(1.0, center + margin), 4))


def compute_auroc(pos_scores: Sequence[float], neg_scores: Sequence[float]) -> float:
    if not pos_scores or not neg_scores:
        return 0.0
    wins = 0.0
    ties = 0.0
    for p in pos_scores:
        for n in neg_scores:
            if p > n:
                wins += 1.0
            elif p == n:
                ties += 0.5
    return round((wins + ties) / (len(pos_scores) * len(neg_scores)), 4)


def _score_split(docs: Sequence[Dict[str, Any]], mode: str, threshold: float = 5.0) -> Dict[str, Any]:
    scores: List[float] = []
    clean_count = 0
    detected_modes: Dict[str, int] = {}
    for d in docs:
        res = audit.audit_text(d["text"], mode=mode, source=d["id"], ext=".txt")
        idx = float(res["slop_index"])
        scores.append(idx)
        if idx < threshold:
            clean_count += 1
        dm = audit.detect_mode(d["text"], ".txt")
        detected_modes[dm] = detected_modes.get(dm, 0) + 1
    n = len(docs)
    clean_rate = round(clean_count / n, 4) if n else 0.0
    sorted_s = sorted(scores)
    median_s = round(sorted_s[n // 2], 2) if n else 0.0
    mean_s = round(sum(scores) / n, 2) if n else 0.0
    return {
        "n": n,
        "clean_count": clean_count,
        "clean_rate": clean_rate,
        "clean_rate_ci_95": list(wilson_ci(clean_count, n)),
        "mean_slop": mean_s,
        "median_slop": median_s,
        "max_slop": round(max(scores), 2) if scores else 0.0,
        "detect_mode_counts": detected_modes,
    }


def _find_slop_check(explicit_path: Optional[str]) -> Optional[Path]:
    if explicit_path:
        p = Path(explicit_path)
        return p if p.is_file() else None
    cand = (
        Path.home()
        / ".gemini"
        / "config"
        / "plugins"
        / "research-agent-skills"
        / "skills"
        / "unslop-academic-writing"
        / "scripts"
        / "slop_check.py"
    )
    return cand if cand.is_file() else None


def _run_head_to_head(baseline_path: Optional[Path]) -> Dict[str, Any]:
    hard_wrap_text = (
        "This paper investigates packet scheduling. It is important\n"
        "to note that queue depth affects jitter. In today's rapidly\n"
        "evolving landscape of edge routing, buffers matter.\n"
    )
    uniform_para_text = "\n\n".join(
        f"Section {i} presents clear measurements from node {i} across forty consecutive hourly runs. "
        "All instruments stayed calibrated inside nominal operating bounds with zero dropped telemetry frames recorded during inspection."
        for i in range(1, 7)
    )
    clean_email_text = (
        "Hi Maya,\n\n"
        "We pushed the v1.1 release notes to staging before noon and verified the 14 checksum files. "
        "Please let me know if you spot any missing links before Thursday.\n\n"
        "Thanks,\nAlex\n"
    )

    hw_audit = audit.audit_text(hard_wrap_text, mode="research", source="hard_wrap.txt", ext=".txt")
    up_audit = audit.audit_text(uniform_para_text, mode="research", source="uniform_para.txt", ext=".txt")
    em_audit = audit.audit_text(clean_email_text, mode="everyday", source="clean_email.txt", ext=".txt")

    result: Dict[str, Any] = {
        "unslop_write": {
            "hard_wrap_detected": len(hw_audit["findings"]) >= 2,
            "hard_wrap_slop_index": hw_audit["slop_index"],
            "uniform_paragraphs_detected": any(f["rule_id"] == "uniform-paragraphs" for f in up_audit["findings"]),
            "uniform_paragraphs_cv": up_audit["paragraph_length_cv"],
            "clean_everyday_email_slop_index": em_audit["slop_index"],
            "clean_everyday_email_false_positives": len(em_audit["findings"]),
        },
        "slop_check_baseline_available": baseline_path is not None,
    }

    if baseline_path is not None:
        import tempfile

        base_out: Dict[str, Any] = {}
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            for label, txt in (
                ("hard_wrap", hard_wrap_text),
                ("uniform_paragraphs", uniform_para_text),
                ("clean_everyday_email", clean_email_text),
            ):
                tmp_file = tmp_dir / f"{label}.txt"
                tmp_file.write_text(txt, encoding="utf-8")
                proc = subprocess.run(
                    [sys.executable, str(baseline_path), str(tmp_file), "--json"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    check=False,
                )
                if proc.stdout.strip():
                    try:
                        parsed = json.loads(proc.stdout)
                        findings = parsed.get("findings", [])
                        base_out[label] = {
                            "slop_index": parsed.get("slop_index"),
                            "finding_count": len(findings),
                            "rules": sorted({f.get("rule_id") for f in findings if f.get("rule_id")}),
                        }
                    except json.JSONDecodeError:
                        base_out[label] = {"error": "non-json output"}
                else:
                    base_out[label] = {"returncode": proc.returncode, "stderr": proc.stderr.strip()[:120]}
        result["slop_check_baseline"] = base_out

    return result


def evaluate_corpus(corpus: Dict[str, Any], baseline_path: Optional[Path]) -> Dict[str, Any]:
    splits = corpus["splits"]
    res_dev = _score_split(splits["research_dev"], mode="research")
    res_held = _score_split(splits["research_heldout"], mode="research")
    esl_anglo = _score_split(splits["esl_anglophone"], mode="research")
    esl_non = _score_split(splits["esl_non_anglophone"], mode="research")
    tech_held = _score_split(splits["technical_heldout"], mode="technical")
    every_held = _score_split(splits["everyday_heldout"], mode="everyday")
    narr_held = _score_split(splits["narrative_heldout"], mode="narrative")

    esl_gap_pp = round(abs(esl_anglo["clean_rate"] - esl_non["clean_rate"]) * 100.0, 2)

    # True-positive sensitivity vs 2012-2018 controls (first 50 of research_heldout)
    controls = splits["research_heldout"][:50]
    excess = splits["sensitivity_2024_2025"][:50]

    pos_scores = [float(audit.audit_text(d["text"], mode="research", source=d["id"], ext=".txt")["slop_index"]) for d in excess]
    neg_scores = [float(audit.audit_text(d["text"], mode="research", source=d["id"], ext=".txt")["slop_index"]) for d in controls]

    tp = sum(1 for s in pos_scores if s >= 5.0)
    fn = len(pos_scores) - tp
    tn = sum(1 for s in neg_scores if s < 5.0)
    fp = len(neg_scores) - tn

    sensitivity = round(tp / len(pos_scores), 4) if pos_scores else 0.0
    specificity = round(tn / len(neg_scores), 4) if neg_scores else 0.0
    auroc = compute_auroc(pos_scores, neg_scores)

    detect_research_hits = res_held["detect_mode_counts"].get("research", 0)
    detect_research_acc = round(detect_research_hits / res_held["n"], 4) if res_held["n"] else 0.0

    return {
        "fetched_at_utc": corpus.get("fetched_at_utc"),
        "note": "audit.py is a deterministic lexical/syntactic/rhythm pattern checklist, not an AI detector.",
        "held_out_clean_rates": {
            "research": res_held,
            "technical": tech_held,
            "everyday": every_held,
            "narrative": narr_held,
        },
        "research_dev": res_dev,
        "esl_parity": {
            "anglophone": esl_anglo,
            "non_anglophone": esl_non,
            "clean_rate_gap_pp": esl_gap_pp,
            "caveat": "Uses OpenAlex institutional country_code (US|GB|CA|AU vs CN|JP|KR|DE|FR|BR) as an institutional proxy rather than verified author L1.",
        },
        "detect_mode_research": {
            "correct": detect_research_hits,
            "total": res_held["n"],
            "accuracy": detect_research_acc,
            "ci_95": list(wilson_ci(detect_research_hits, res_held["n"])),
        },
        "sensitivity_2024_2025_vs_2012_2018": {
            "n_positive": len(pos_scores),
            "n_control": len(neg_scores),
            "threshold": 5.0,
            "tp": tp,
            "fn": fn,
            "tn": tn,
            "fp": fp,
            "sensitivity": sensitivity,
            "sensitivity_ci_95": list(wilson_ci(tp, len(pos_scores))),
            "specificity": specificity,
            "specificity_ci_95": list(wilson_ci(tn, len(neg_scores))),
            "auroc": auroc,
        },
        "head_to_head": _run_head_to_head(baseline_path),
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="benchmarks/calibration/run.py",
        description="Fetch or load pinned public corpora and evaluate audit.py calibration & sensitivity.",
    )
    parser.add_argument("--fetch", action="store_true", help="Fetch fresh corpora from public APIs into corpus.json")
    parser.add_argument("--topup", action="store_true", help="Fetch only missing/underfilled splits into corpus.json")
    parser.add_argument("--write-results", action="store_true", help="Write benchmarks/results/calibration.json")
    parser.add_argument("--baseline-script", default=None, help="Optional path to slop_check.py for head-to-head")
    parser.add_argument("--strict", action="store_true", help="Exit 1 unless all held-out clean >= 0.85, ESL gap <= 5pp, detect_mode >= 0.85")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    args = parser.parse_args(argv)

    if args.topup:
        corpus = fetch_corpus(reuse_existing=True)
    elif args.fetch or not CORPUS_PATH.is_file():
        corpus = fetch_corpus(reuse_existing=False)
    else:
        corpus = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))

    baseline_path = _find_slop_check(args.baseline_script)
    report = evaluate_corpus(corpus, baseline_path)

    if args.write_results:
        RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
        RESULTS_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("Tier 1 Calibration Summary:")
        for m, st in report["held_out_clean_rates"].items():
            print(f"  {m:10s}: {st['clean_count']}/{st['n']} clean (<5.0) = {st['clean_rate']:.1%} (CI {st['clean_rate_ci_95']}, mean={st['mean_slop']})")
        esl = report["esl_parity"]
        print(
            f"  ESL parity: Anglo={esl['anglophone']['clean_rate']:.1%} vs Non-Anglo={esl['non_anglophone']['clean_rate']:.1%} "
            f"(gap={esl['clean_rate_gap_pp']} pp)"
        )
        dm = report["detect_mode_research"]
        print(f"  detect_mode(research): {dm['correct']}/{dm['total']} = {dm['accuracy']:.1%}")
        sens = report["sensitivity_2024_2025_vs_2012_2018"]
        print(
            f"  2024-25 Excess vs 2012-18 Control: Sens={sens['sensitivity']:.1%}, "
            f"Spec={sens['specificity']:.1%}, AUROC={sens['auroc']:.4f}"
        )

    if args.strict:
        all_modes_ok = all(st["clean_rate"] >= 0.85 for st in report["held_out_clean_rates"].values())
        esl_ok = report["esl_parity"]["clean_rate_gap_pp"] <= 5.0
        dm_ok = report["detect_mode_research"]["accuracy"] >= 0.85
        return 0 if (all_modes_ok and esl_ok and dm_ok) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
