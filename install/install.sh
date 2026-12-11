#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

TARGET="all"
ALIAS=""
SOURCE_DIR=""
SUITE=0

usage() {
  cat <<'EOF'
Usage: install.sh [OPTIONS]

Install the unslop-write skill (or the full 11-skill suite) into one or more
local agent skill directories.

Options:
  --target <name>       Target agent: all, agents, claude, codex, antigravity,
                        cursor, windsurf, opencode, or cline (default: all)
  --alias <name>        Optional local skill folder & frontmatter name (e.g., unslop)
  --suite               Install all 11 unslop-* skills (cannot combine with --alias)
  --source-dir <path>   Source skill directory (or skills root when --suite is set)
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
    --suite)
      SUITE=1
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

if [ "${SUITE}" -eq 1 ] && [ -n "${ALIAS}" ]; then
  echo "Error: Cannot combine --suite with --alias." >&2
  exit 1
fi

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

copy_skill_clean() {
  local src="$1"
  local dest="$2"
  rm -rf "${dest}"
  cp -R "${src}" "${dest}"
  find "${dest}" -type d -name '__pycache__' -exec rm -rf {} + 2>/dev/null || true
  find "${dest}" -type f \( -name '*.pyc' -o -name '*.pyo' \) -delete 2>/dev/null || true
}

verify_installed_scripts() {
  local skill_dir="$1"
  local py_bin="$2"
  local verified="audit.py"
  "${py_bin}" "${skill_dir}/scripts/audit.py" --help >/dev/null
  for extra in verify_edit.py section_audit.py bib_check.py; do
    if [ -f "${skill_dir}/scripts/${extra}" ]; then
      "${py_bin}" "${skill_dir}/scripts/${extra}" --help >/dev/null
      verified="${verified}, ${extra}"
    fi
  done
  printf '%s\n' "${verified}"
}

PYTHON_BIN="$(resolve_python)"

if [ "${TARGET}" = "all" ]; then
  TARGETS="agents claude codex antigravity cursor windsurf opencode cline"
else
  TARGETS="${TARGET}"
fi

if [ "${SUITE}" -eq 1 ]; then
  if [ -z "${SOURCE_DIR}" ]; then
    SKILLS_ROOT="${REPO_ROOT}/skills"
  else
    [ -d "${SOURCE_DIR}" ] || { echo "Error: Source directory not found: ${SOURCE_DIR}" >&2; exit 1; }
    SOURCE_DIR="$(cd "${SOURCE_DIR}" && pwd)"
    if [ -f "${SOURCE_DIR}/SKILL.md" ]; then
      SKILLS_ROOT="$(dirname "${SOURCE_DIR}")"
    else
      SKILLS_ROOT="${SOURCE_DIR}"
    fi
  fi

  [ -d "${SKILLS_ROOT}" ] || { echo "Error: Skills suite root not found: ${SKILLS_ROOT}" >&2; exit 1; }

  SUITE_COUNT=0
  for candidate in "${SKILLS_ROOT}"/unslop-*; do
    if [ -d "${candidate}" ] && [ -f "${candidate}/SKILL.md" ]; then
      SUITE_COUNT=$((SUITE_COUNT + 1))
    fi
  done

  if [ "${SUITE_COUNT}" -eq 0 ]; then
    echo "Error: No unslop-* skill directories with SKILL.md found under: ${SKILLS_ROOT}" >&2
    exit 1
  fi
  if [ ! -f "${SKILLS_ROOT}/unslop-write/SKILL.md" ] || [ ! -f "${SKILLS_ROOT}/unslop-write/scripts/audit.py" ]; then
    echo "Error: Core skill 'unslop-write' with scripts/audit.py missing under: ${SKILLS_ROOT}" >&2
    exit 1
  fi

  for target_key in ${TARGETS}; do
    root_path="$(target_root_for "${target_key}")"
    mkdir -p "${root_path}"
    for candidate in "${SKILLS_ROOT}"/unslop-*; do
      if [ -d "${candidate}" ] && [ -f "${candidate}/SKILL.md" ]; then
        skill_name="$(basename "${candidate}")"
        copy_skill_clean "${candidate}" "${root_path}/${skill_name}"
      fi
    done
    verified_list="$(verify_installed_scripts "${root_path}/unslop-write" "${PYTHON_BIN}")"
    echo "[OK] ${target_key} -> ${root_path} (${SUITE_COUNT} skills; verified --help: ${verified_list})"
  done
else
  if [ -z "${SOURCE_DIR}" ]; then
    SOURCE_DIR="${REPO_ROOT}/skills/unslop-write"
  fi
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

  for target_key in ${TARGETS}; do
    root_path="$(target_root_for "${target_key}")"
    mkdir -p "${root_path}"
    dest_dir="${root_path}/${INSTALL_NAME}"
    copy_skill_clean "${SOURCE_DIR}" "${dest_dir}"

    if [ -n "${ALIAS}" ]; then
      rewrite_frontmatter_name "${dest_dir}/SKILL.md" "${INSTALL_NAME}"
    fi

    verified_list="$(verify_installed_scripts "${dest_dir}" "${PYTHON_BIN}")"
    echo "[OK] ${target_key} -> ${dest_dir} (verified --help: ${verified_list})"
  done
fi
