#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

TARGET="all"
ALIAS=""
SOURCE_DIR="${REPO_ROOT}/skills/unslop-write"

usage() {
  cat <<'EOF'
Usage: install.sh [OPTIONS]

Install the unslop-write skill into one or more local agent skill directories.

Options:
  --target <name>       Target agent: all, agents, claude, codex, antigravity,
                        cursor, windsurf, opencode, or cline (default: all)
  --alias <name>        Optional local skill folder & frontmatter name (e.g., unslop)
  --source-dir <path>   Source skill directory (default: <repo>/skills/unslop-write)
  -h, --help            Show this help message and exit
EOF
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --target)
      [ "$#" -ge 2 ] || { echo "Error: --target requires a value." >&2; exit 1; }
      TARGET="$2"
      shift 2
      ;;
    --target=*)
      TARGET="${1#*=}"
      shift
      ;;
    --alias)
      [ "$#" -ge 2 ] || { echo "Error: --alias requires a value." >&2; exit 1; }
      ALIAS="$2"
      shift 2
      ;;
    --alias=*)
      ALIAS="${1#*=}"
      shift
      ;;
    --source-dir)
      [ "$#" -ge 2 ] || { echo "Error: --source-dir requires a value." >&2; exit 1; }
      SOURCE_DIR="$2"
      shift 2
      ;;
    --source-dir=*)
      SOURCE_DIR="${1#*=}"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Error: Unknown argument '$1'." >&2
      usage >&2
      exit 1
      ;;
  esac
done

case "${TARGET}" in
  all|agents|claude|codex|antigravity|cursor|windsurf|opencode|cline) ;;
  *)
    echo "Error: Unsupported --target '${TARGET}'." >&2
    exit 1
    ;;
esac

if [ ! -d "${SOURCE_DIR}" ]; then
  echo "Error: Source skill directory not found: ${SOURCE_DIR}" >&2
  exit 1
fi

SOURCE_DIR="$(cd "${SOURCE_DIR}" && pwd)"
if [ ! -f "${SOURCE_DIR}/SKILL.md" ] || [ ! -f "${SOURCE_DIR}/scripts/audit.py" ]; then
  echo "Error: SourceDir must contain SKILL.md and scripts/audit.py: ${SOURCE_DIR}" >&2
  exit 1
fi

if [ -n "${ALIAS}" ]; then
  INSTALL_NAME="${ALIAS}"
else
  INSTALL_NAME="$(basename "${SOURCE_DIR}")"
fi

case "${INSTALL_NAME}" in
  ''|[-_.]*|*[!A-Za-z0-9._-]*)
    echo "Error: Invalid install/alias name '${INSTALL_NAME}'." >&2
    exit 1
    ;;
esac

resolve_python() {
  for cand in python3 python; do
    if command -v "${cand}" >/dev/null 2>&1; then
      if "${cand}" -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >/dev/null 2>&1; then
        echo "${cand}"
        return 0
      fi
    fi
  done
  echo "Error: Python 3.9+ is required on PATH." >&2
  return 1
}

rewrite_frontmatter_name() {
  local skill_md="$1"
  local new_name="$2"
  local tmp_file
  tmp_file="$(mktemp)"

  awk -v new_name="${new_name}" '
    BEGIN { fm = 0; replaced = 0 }
    {
      line = $0
      cr = ""
      if (sub(/\r$/, "", line)) {
        cr = "\r"
      }
      if (NR == 1 && line == "---") {
        fm = 1
        print line cr
        next
      }
      if (fm == 1 && line == "---") {
        fm = 2
        print line cr
        next
      }
      if (fm == 1 && replaced == 0 && line ~ /^[[:space:]]*name:[[:space:]]*/) {
        print "name: " new_name cr
        replaced = 1
        next
      }
      print line cr
    }
    END {
      if (fm != 2 || replaced != 1) {
        exit 2
      }
    }
  ' "${skill_md}" > "${tmp_file}" || {
    rm -f "${tmp_file}"
    echo "Error: Failed to rewrite YAML frontmatter name in ${skill_md}." >&2
    return 1
  }

  mv "${tmp_file}" "${skill_md}"
}

target_root_for() {
  case "$1" in
    agents)      printf '%s\n' "${HOME}/.agents/skills" ;;
    claude)      printf '%s\n' "${HOME}/.claude/skills" ;;
    codex)       printf '%s\n' "${HOME}/.codex/skills" ;;
    antigravity) printf '%s\n' "${HOME}/.gemini/config/skills" ;;
    cursor)      printf '%s\n' "${HOME}/.cursor/skills" ;;
    windsurf)    printf '%s\n' "${HOME}/.codeium/windsurf/skills" ;;
    opencode)    printf '%s\n' "${HOME}/.config/opencode/skills" ;;
    cline)       printf '%s\n' "${HOME}/.cline/skills" ;;
    *)           return 1 ;;
  esac
}

PYTHON_BIN="$(resolve_python)"

if [ "${TARGET}" = "all" ]; then
  TARGETS="agents claude codex antigravity cursor windsurf opencode cline"
else
  TARGETS="${TARGET}"
fi

for target_key in ${TARGETS}; do
  root_path="$(target_root_for "${target_key}")"
  mkdir -p "${root_path}"

  dest_dir="${root_path}/${INSTALL_NAME}"
  rm -rf "${dest_dir}"
  cp -R "${SOURCE_DIR}" "${dest_dir}"

  find "${dest_dir}" -type d -name '__pycache__' -exec rm -rf {} + 2>/dev/null || true
  find "${dest_dir}" -type f \( -name '*.pyc' -o -name '*.pyo' \) -delete 2>/dev/null || true

  if [ -n "${ALIAS}" ]; then
    rewrite_frontmatter_name "${dest_dir}/SKILL.md" "${INSTALL_NAME}"
  fi

  "${PYTHON_BIN}" "${dest_dir}/scripts/audit.py" --help >/dev/null
  if [ -f "${dest_dir}/scripts/verify_edit.py" ]; then
    "${PYTHON_BIN}" "${dest_dir}/scripts/verify_edit.py" --help >/dev/null
    echo "[OK] ${target_key} -> ${dest_dir} (verified scripts/audit.py & scripts/verify_edit.py --help)"
  else
    echo "[OK] ${target_key} -> ${dest_dir} (verified scripts/audit.py --help)"
  fi
done
