#!/usr/bin/env python3
"""Local voice-profile calibrator over human-authored sample documents."""

from __future__ import annotations

import argparse
import importlib
import json
import os
import re
import statistics
import sys
from collections import Counter
from typing import Any, Dict, FrozenSet, List, Optional, Sequence, Set, Tuple

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

import audit  # noqa: E402

SUPPORTED_EXTS = {".md", ".tex", ".docx", ".txt", ".pdf"}
FIRST_PERSON_RE = re.compile(r"\b(?:i|we|my|our|me|us|mine|ours)\b", re.IGNORECASE)
TERM_TOKEN_RE = re.compile(r"\b[a-z][a-z\-]{3,28}\b")

STOPWORDS = {
    "about", "above", "after", "again", "against", "almost", "alone", "along",
    "already", "also", "although", "always", "among", "another", "around",
    "because", "been", "before", "being", "below", "between", "both", "cannot",
    "could", "does", "doing", "done", "down", "during", "each", "either",
    "else", "enough", "even", "ever", "every", "first", "from", "further",
    "have", "having", "here", "hers", "herself", "himself", "however", "into",
    "itself", "just", "known", "large", "last", "later", "least", "less",
    "like", "likely", "made", "make", "many", "might", "more", "most", "mostly",
    "much", "must", "myself", "neither", "never", "next", "none", "nothing",
    "often", "only", "other", "others", "ours", "ourselves", "over", "own",
    "perhaps", "quite", "rather", "really", "same", "several", "shall", "should",
    "since", "small", "some", "someone", "something", "sometimes", "still",
    "such", "than", "that", "their", "theirs", "them", "themselves", "then",
    "there", "these", "they", "this", "those", "though", "through", "thus",
    "together", "toward", "towards", "under", "until", "upon", "used", "using",
    "very", "want", "well", "were", "what", "whatever", "when", "where",
    "whether", "which", "while", "whose", "will", "with", "within", "without",
    "would", "your", "yours", "yourself", "yourselves",
    "section", "table", "figure", "paper", "study", "result", "results",
    "method", "methods", "data", "analysis", "model", "models", "system",
    "approach", "based", "using", "used", "show", "shown", "shows",
}


def default_max_em_dash(mode: str) -> float:
    return 6.0 if mode in ("everyday", "narrative") else 4.0


def _read_pdf_optional(path: str) -> Optional[str]:
    """Read PDF text if pymupdf, fitz, or pypdf is already installed; return None otherwise."""
    for mod_name in ("pymupdf", "fitz", "pypdf"):
        try:
            mod = importlib.import_module(mod_name)
        except ImportError:
            continue
        try:
            if mod_name in ("pymupdf", "fitz"):
                doc = mod.open(path)
                try:
                    pages = [page.get_text("text") for page in doc]
                finally:
                    doc.close()
                return "\n\n".join(pages)
            reader = mod.PdfReader(path)
            pages = [page.extract_text() or "" for page in reader.pages]
            return "\n\n".join(pages)
        except Exception as exc:
            print(f"Warning: failed to read PDF {path} via {mod_name}: {exc}", file=sys.stderr)
            return None
    print(f"Warning: skipping PDF {path} (neither pymupdf nor pypdf is installed).", file=sys.stderr)
    return None


def collect_files(paths: Sequence[str]) -> List[str]:
    """Recursively collect supported files in deterministic sorted order."""
    collected: Set[str] = set()
    for p in paths:
        if os.path.isfile(p):
            ext = os.path.splitext(p)[1].lower()
            if ext in SUPPORTED_EXTS:
                collected.add(os.path.abspath(p))
        elif os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs.sort()
                for fname in sorted(files):
                    ext = os.path.splitext(fname)[1].lower()
                    if ext in SUPPORTED_EXTS:
                        collected.add(os.path.abspath(os.path.join(root, fname)))
    return sorted(collected)


def build_shingles(text: str, k: int = 5) -> FrozenSet[Tuple[str, ...]]:
    """Build normalized k-word shingle set for near-duplicate detection."""
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    if len(tokens) < k:
        return frozenset([tuple(tokens)]) if tokens else frozenset()
    return frozenset(tuple(tokens[i : i + k]) for i in range(len(tokens) - k + 1))


def jaccard_similarity(a: FrozenSet[Tuple[str, ...]], b: FrozenSet[Tuple[str, ...]]) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union if union > 0 else 0.0


def calibrate_paths(
    paths: Sequence[str],
    mode: str = "auto",
    max_slop: float = 5.0,
    max_em_dash: Optional[float] = None,
    dedupe_threshold: float = 0.75,
) -> Dict[str, Any]:
    """Scan sample docs, dedupe near-duplicates, filter slop outliers, and compute profile."""
    if mode not in audit.VALID_MODES:
        raise ValueError(f"Invalid mode '{mode}'. Expected one of {audit.VALID_MODES}.")
    em_dash_cap = default_max_em_dash(mode) if max_em_dash is None else max_em_dash

    files = collect_files(paths)
    docs_scanned = 0
    docs_deduped = 0
    docs_excluded_outliers = 0
    docs_skipped_unreadable = 0

    kept_shingles: List[FrozenSet[Tuple[str, ...]]] = []
    used_records: List[Dict[str, Any]] = []
    all_sentence_words: List[float] = []
    first_person_total = 0
    total_words = 0
    term_counts: Counter[str] = Counter()

    for path in files:
        ext = os.path.splitext(path)[1].lower()
        if ext == ".pdf":
            text = _read_pdf_optional(path)
            if text is None:
                docs_skipped_unreadable += 1
                continue
            read_ext = ".txt"
        else:
            try:
                text, read_ext = audit.read_input_file(path)
            except Exception as exc:
                print(f"Warning: skipping unreadable file {path}: {exc}", file=sys.stderr)
                docs_skipped_unreadable += 1
                continue

        if not text.strip():
            continue

        docs_scanned += 1
        shingles = build_shingles(text, k=5)
        is_dup = any(jaccard_similarity(shingles, prev) >= dedupe_threshold for prev in kept_shingles)
        if is_dup:
            docs_deduped += 1
            continue

        res = audit.audit_text(text, mode=mode, source=path, ext=read_ext)
        if res["words"] == 0:
            continue

        if res["slop_index"] > max_slop or res["em_dash_per_1k"] > em_dash_cap:
            docs_excluded_outliers += 1
            continue

        # Only append shingles AFTER passing outlier filter so outliers never dedupe later clean docs
        kept_shingles.append(shingles)

        blocks, _ = audit.extract_prose_blocks(text, read_ext)
        is_tex = read_ext == ".tex"
        prose_chunks: List[str] = []
        for b in blocks:
            raw_u, masked_u, _ = b.unwrap(is_tex)
            if not b.is_heading and raw_u.strip():
                prose_chunks.append(masked_u)
                for sent in audit.split_sentences(raw_u):
                    wc = audit.count_words(sent, is_tex)
                    if wc > 0:
                        all_sentence_words.append(float(wc))

        prose_text = " ".join(prose_chunks)
        first_person_total += len(FIRST_PERSON_RE.findall(prose_text))
        total_words += res["words"]

        for tok in TERM_TOKEN_RE.findall(prose_text.lower()):
            if tok not in STOPWORDS and not tok.startswith("-"):
                term_counts[tok] += 1

        used_records.append(res)

    docs_used = len(used_records)
    if docs_used == 0:
        return {
            "mode": mode,
            "max_slop": max_slop,
            "max_em_dash": em_dash_cap,
            "docs_scanned": docs_scanned,
            "docs_deduped": docs_deduped,
            "docs_excluded_outliers": docs_excluded_outliers,
            "docs_skipped_unreadable": docs_skipped_unreadable,
            "docs_used": 0,
            "median_sentence_words": 0.0,
            "sentence_cv_range": [0.0, 0.0],
            "paragraph_cv_range": [0.0, 0.0],
            "median_em_dash_per_1k": 0.0,
            "first_person_rate": 0.0,
            "top_domain_terms": [],
        }

    sent_cvs = [float(r["sentence_length_cv"]) for r in used_records if r["sentences"] >= 2]
    para_cvs = [float(r["paragraph_length_cv"]) for r in used_records if r["paragraphs"] >= 2]
    em_rates = [float(r["em_dash_per_1k"]) for r in used_records]

    median_sentence_words = round(statistics.median(all_sentence_words), 2) if all_sentence_words else 0.0
    sentence_cv_range = [round(min(sent_cvs), 3), round(max(sent_cvs), 3)] if sent_cvs else [0.0, 0.0]
    paragraph_cv_range = [round(min(para_cvs), 3), round(max(para_cvs), 3)] if para_cvs else [0.0, 0.0]
    median_em_dash = round(statistics.median(em_rates), 2) if em_rates else 0.0
    first_person_rate = round(first_person_total / total_words, 4) if total_words > 0 else 0.0

    top_terms = [
        {"term": term, "count": count}
        for term, count in sorted(term_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:20]
    ]

    return {
        "mode": mode,
        "max_slop": max_slop,
        "max_em_dash": em_dash_cap,
        "docs_scanned": docs_scanned,
        "docs_deduped": docs_deduped,
        "docs_excluded_outliers": docs_excluded_outliers,
        "docs_skipped_unreadable": docs_skipped_unreadable,
        "docs_used": docs_used,
        "median_sentence_words": median_sentence_words,
        "sentence_cv_range": sentence_cv_range,
        "paragraph_cv_range": paragraph_cv_range,
        "median_em_dash_per_1k": median_em_dash,
        "first_person_rate": first_person_rate,
        "top_domain_terms": top_terms,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="calibrate.py",
        description="Calibrate a local voice profile from clean human-authored samples.",
    )
    parser.add_argument("paths", nargs="+", help="File or directory path(s) (.md, .tex, .docx, .txt, optional .pdf)")
    parser.add_argument("--out", default=None, help="Output JSON profile path (default: voice-profile.json unless --json)")
    parser.add_argument("--mode", choices=audit.VALID_MODES, default="auto", help="Writing mode for outlier filtering (default: auto)")
    parser.add_argument("--max-slop", type=float, default=5.0, help="Exclude samples with slop_index > FLOAT (default: 5.0)")
    parser.add_argument("--max-em-dash", type=float, default=None, help="Exclude samples with em_dash_per_1k > FLOAT (default: 4.0 research/technical, 6.0 everyday/narrative)")
    parser.add_argument("--dedupe-threshold", type=float, default=0.75, help="5-word shingle Jaccard threshold (default: 0.75)")
    parser.add_argument("--json", action="store_true", help="Print JSON profile to stdout")

    args = parser.parse_args(argv)
    for p in args.paths:
        if not os.path.exists(p):
            print(f"Error: path not found: {p}", file=sys.stderr)
            return 2

    profile = calibrate_paths(
        paths=args.paths,
        mode=args.mode,
        max_slop=args.max_slop,
        max_em_dash=args.max_em_dash,
        dedupe_threshold=args.dedupe_threshold,
    )

    out_path = args.out if args.out is not None else (None if args.json else "voice-profile.json")
    if out_path is not None:
        out_dir = os.path.dirname(os.path.abspath(out_path))
        if out_dir and not os.path.isdir(out_dir):
            os.makedirs(out_dir, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(profile, f, indent=2)
            f.write("\n")

    if args.json:
        print(json.dumps(profile, indent=2))
    else:
        print(
            f"Calibrated voice profile ({out_path}): "
            f"scanned={profile['docs_scanned']}, deduped={profile['docs_deduped']}, "
            f"excluded_outliers={profile['docs_excluded_outliers']}, used={profile['docs_used']}, "
            f"median_sentence_words={profile['median_sentence_words']}, "
            f"median_em_dash_per_1k={profile['median_em_dash_per_1k']}"
        )

    return 0 if profile["docs_used"] >= 1 else 1


if __name__ == "__main__":
    sys.exit(main())
