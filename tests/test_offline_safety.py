from __future__ import annotations

import ast
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "skills" / "unslop-write" / "scripts"

FORBIDDEN_NETWORK_MODULES = {
    "urllib",
    "http",
    "socket",
    "requests",
    "httpx",
    "aiohttp",
    "ftplib",
    "smtplib",
    "poplib",
    "imaplib",
    "telnetlib",
    "xmlrpc",
    "ssl",
    "asyncio",
}


def test_scripts_have_zero_network_imports_and_py39_compat() -> None:
    py_files = sorted(SCRIPTS_DIR.glob("*.py"))
    assert len(py_files) == 3

    for py_path in py_files:
        source = py_path.read_text(encoding="utf-8")
        assert "from __future__ import annotations" in source, f"Missing future annotations in {py_path.name}"

        tree = ast.parse(source, filename=str(py_path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    assert top not in FORBIDDEN_NETWORK_MODULES, f"Forbidden network import {alias.name} in {py_path.name}"
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    top = node.module.split(".")[0]
                    assert top not in FORBIDDEN_NETWORK_MODULES, f"Forbidden network import {node.module} in {py_path.name}"
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id in ("isinstance", "issubclass"):
                    for arg in node.args[1:]:
                        assert not isinstance(arg, ast.BinOp) or not isinstance(arg.op, ast.BitOr), (
                            f"Python 3.10+ runtime union '|' used in {py_path.name}"
                        )


def test_repo_has_no_hardcoded_user_home_paths() -> None:
    forbidden_user = "Kur" + "ados"
    forbidden_private_dir = "Capstone Project" + " 1"
    skip_dirs = {".git", "__pycache__", ".pytest_cache", ".venv", "venv"}

    for root, dirs, files in os.walk(REPO_ROOT):
        dirs[:] = [d for d in dirs if d not in skip_dirs]
        for fname in files:
            fpath = Path(root) / fname
            if fpath.suffix.lower() in {".pyc", ".png", ".jpg", ".docx", ".pdf"}:
                continue
            text = fpath.read_text(encoding="utf-8", errors="ignore")
            assert forbidden_user not in text, f"Found hardcoded username in {fpath.relative_to(REPO_ROOT)}"
            assert forbidden_private_dir not in text, f"Found private folder reference in {fpath.relative_to(REPO_ROOT)}"


def test_tools_scripts_have_zero_network_imports_if_present() -> None:
    tools_dir = REPO_ROOT / "tools"
    if not tools_dir.is_dir():
        return
    for py_path in sorted(tools_dir.glob("*.py")):
        tree = ast.parse(py_path.read_text(encoding="utf-8"), filename=str(py_path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] not in FORBIDDEN_NETWORK_MODULES
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert node.module.split(".")[0] not in FORBIDDEN_NETWORK_MODULES
