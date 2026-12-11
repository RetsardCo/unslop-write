from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT / "benchmarks") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "benchmarks"))

import charts  # noqa: E402


def _hex_to_rgb(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


def _rel_lum(hex_color: str) -> float:
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = _hex_to_rgb(hex_color)
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def _contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = _rel_lum(fg), _rel_lum(bg)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def test_theme_wcag_contrast_ratios() -> None:
    for theme_name, theme in charts.THEMES.items():
        for surface_key in ("bg", "surface"):
            bg = theme[surface_key]
            assert _contrast_ratio(theme["ink"], bg) >= 12.0, (theme_name, surface_key, "ink")
            assert _contrast_ratio(theme["ink_muted"], bg) >= 6.0, (theme_name, surface_key, "ink_muted")
            assert _contrast_ratio(theme["accent_verify"], bg) >= 4.5, (theme_name, surface_key, "accent_verify")
            assert _contrast_ratio(theme["accent_secondary"], bg) >= 4.5, (theme_name, surface_key, "accent_secondary")
            assert _contrast_ratio(theme["accent_redline"], bg) >= 4.5, (theme_name, surface_key, "accent_redline")
        assert _contrast_ratio(theme["ink"], theme["redline_tint"]) >= 10.0, (theme_name, "redline_tint", "ink")
        assert _contrast_ratio(theme["accent_redline"], theme["redline_tint"]) >= 4.5, (
            theme_name,
            "redline_tint",
            "accent_redline",
        )


def test_editorial_svgs_in_sync_valid_xml_and_no_snake_case_labels() -> None:
    assert charts.generate_all(check_only=True) == 0

    snake_re = re.compile(
        r"\b(?:bibtex_cite|biblatex_natbib|numeric_range|author_year|footnote_bracket|"
        r"latex_percent|stat_pvalue_ci|signed_sci_unit|duplicate_drop|protected_span_drop|"
        r"temporal_fabrication|entity_acronym_fabrication|emotion_fabrication|"
        r"placeholder_or_ratio|clean_research|clean_technical|clean_everyday|clean_narrative|"
        r"out_of_scope_semantic)\b"
    )

    out_dir = REPO_ROOT / "docs" / "charts"
    for legacy in charts.LEGACY_FILES:
        assert not (out_dir / legacy).exists(), f"Legacy SVG still exists: {legacy}"

    for theme_name in ("light", "dark"):
        for prefix in ("hero-editorial", "calibration-editorial", "verify-editorial"):
            svg_path = out_dir / f"{prefix}-{theme_name}.svg"
            assert svg_path.is_file(), f"Missing {svg_path}"
            svg_raw = svg_path.read_text(encoding="utf-8")
            assert "&amp;#" not in svg_raw, f"Double-escaped HTML entity found in {svg_path.name}"
            root = ET.fromstring(svg_raw)
            all_text = " ".join(t.strip() for elem in root.iter() if elem.tag.endswith("text") for t in elem.itertext() if t)
            assert not snake_re.search(all_text), f"Raw snake_case identifier found in {svg_path.name}: {all_text}"
