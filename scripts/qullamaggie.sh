#!/usr/bin/env bash
#
# Run the Qullamaggie studies with delisted stocks and the live reports.
#
#   ./scripts/qullamaggie.sh              # everything
#   ./scripts/qullamaggie.sh delisted     # only studies whose label contains "delisted"
#   ./scripts/qullamaggie.sh rules portfolio
#   ./scripts/qullamaggie.sh -l           # list the labels without running anything
#   ./scripts/qullamaggie.sh -n delisted  # dry run: print the commands that would run
#
# Parameters come from docs/research/qullamaggie-backtest-v4.md; every study is invoked bare. The older
# studies were removed on 2026-12-28 and are under the git tag research-v4.
#
# Memory: every study runs inside its own cgroup scope capped at MEM_MAX with swap disabled.
# On WSL every user process shares one unbounded /init.scope and systemd-oomd is not installed,
# so an uncapped runaway kills the terminal and can wedge the whole VM rather than just failing.
# MemorySwapMax=0 is the important half — it prevents the swap-thrash that makes the OOM kill
# unreapable. A study that dies at exit 137 was OOM-killed: raise MEM_MAX or narrow its input,
# do not just re-run it. Studies run strictly one at a time for the same reason.
#
# The studies with delisted stocks read the local copy of the bars, which
# scripts/qullamaggie-delisted.py --build-cache stores; the live reports read Postgres.
#
# Failures do not stop the run — every study is attempted and the summary at the end lists what
# failed, so an overnight run is not lost to one broken study. Exit status is non-zero if any
# study failed.

set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT" || exit 1

MEM_MAX="${MEM_MAX:-4G}"
LOG_DIR="${LOG_DIR:-/tmp/qullamaggie-runs/$(date +%Y%m%d-%H%M%S)}"

# label|script and arguments. The label is what the positional filters match on.
STUDIES=(
  # ── Survivorship check ──
  "delisted|qullamaggie-delisted.py"
  "rules-delisted|qullamaggie-rules-delisted.py"
  "ranking-delisted|qullamaggie-ranking-delisted.py"
  "portfolio-delisted|qullamaggie-portfolio-delisted.py"
  # ── Live signal generation (screen reports, meaningful only on the day they run) ──
  "signals-v4|qullamaggie-signals-v4.py"
  "trades-v4|qullamaggie-trades-v4.py"
)

usage() {
  sed -n '3,10p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
  exit "${1:-0}"
}

list_studies() {
  printf '%s\n' "${STUDIES[@]}" | cut -d'|' -f1
}

DRY_RUN=0
while getopts ":lnh" opt; do
  case $opt in
    l) list_studies; exit 0 ;;
    n) DRY_RUN=1 ;;
    h) usage 0 ;;
    *) echo "unknown option -$OPTARG" >&2; usage 1 ;;
  esac
done
shift $((OPTIND - 1))

if ! command -v systemd-run >/dev/null 2>&1; then
  echo "systemd-run not found — refusing to run uncapped." >&2
  echo "These studies load millions of rows; an uncapped OOM takes down the whole WSL distro," >&2
  echo "not just the script. See CLAUDE.md, 'Commands'." >&2
  exit 1
fi

# Keep the declared order; a study is selected if its label contains any of the filters.
selected=()
for entry in "${STUDIES[@]}"; do
  label=${entry%%|*}
  if [[ $# -eq 0 ]]; then
    selected+=("$entry")
    continue
  fi
  for filter in "$@"; do
    if [[ $label == *"$filter"* ]]; then
      selected+=("$entry")
      break
    fi
  done
done

if [[ ${#selected[@]} -eq 0 ]]; then
  echo "No studies match: $*" >&2
  echo "Available labels:" >&2
  list_studies >&2
  exit 1
fi

# Resolve the target database the way the studies will — same .env, same profile overlay — so a
# missing ACTIVE_PROFILE=hetzner-db shows up here rather than as empty deep-history results. A
# profile with no matching file raises, which aborts the run before any study starts.
if ! db_target=$(uv run python -c '
import os
from dotenv import load_dotenv
from turtlex.config.settings import load_config_data
load_dotenv()
db = load_config_data()["database"]
print(f"{db["host"]}:{db["port"]}/{db["dbname"]} as {db["user"]} (ACTIVE_PROFILE={os.getenv("ACTIVE_PROFILE") or "unset"})")
'); then
  echo "Could not resolve the database configuration — see the error above." >&2
  exit 1
fi
echo "Database: $db_target"

if [[ $DRY_RUN -eq 1 ]]; then
  for entry in "${selected[@]}"; do
    read -ra argv <<<"${entry#*|}"
    echo "systemd-run --user --scope -q -p MemoryMax=$MEM_MAX -p MemorySwapMax=0 uv run scripts/${argv[*]}"
  done
  exit 0
fi

mkdir -p "$LOG_DIR"

echo "Qullamaggie research run — ${#selected[@]} studies, MemoryMax=$MEM_MAX"
echo "Logs: $LOG_DIR"
echo

failed=()
oomed=()
started_at=$SECONDS

for entry in "${selected[@]}"; do
  label=${entry%%|*}
  read -ra argv <<<"${entry#*|}"
  echo "──────────────────────────────────────────────────────────────────────"
  echo "▶ $label"
  step_started=$SECONDS

  systemd-run --user --scope -q -p MemoryMax="$MEM_MAX" -p MemorySwapMax=0 \
    uv run "scripts/${argv[0]}" "${argv[@]:1}" 2>&1 | tee "$LOG_DIR/$label.log"
  status=${PIPESTATUS[0]}

  elapsed=$((SECONDS - step_started))
  if [[ $status -eq 0 ]]; then
    printf '✔ %s (%dm%02ds)\n\n' "$label" $((elapsed / 60)) $((elapsed % 60))
  elif [[ $status -eq 137 ]]; then
    oomed+=("$label")
    printf '✘ %s — OOM-killed at MemoryMax=%s (%dm%02ds)\n\n' "$label" "$MEM_MAX" $((elapsed / 60)) $((elapsed % 60))
  else
    failed+=("$label")
    printf '✘ %s — exit %d (%dm%02ds)\n\n' "$label" "$status" $((elapsed / 60)) $((elapsed % 60))
  fi
done

total=$((SECONDS - started_at))
echo "──────────────────────────────────────────────────────────────────────"
printf 'Done in %dh%02dm. %d ok, %d failed, %d OOM.\n' \
  $((total / 3600)) $(((total % 3600) / 60)) \
  $((${#selected[@]} - ${#failed[@]} - ${#oomed[@]})) "${#failed[@]}" "${#oomed[@]}"
[[ ${#failed[@]} -gt 0 ]] && printf 'failed: %s\n' "${failed[*]}"
if [[ ${#oomed[@]} -gt 0 ]]; then
  printf 'OOM:    %s\n' "${oomed[*]}"
  echo "Raise MEM_MAX or narrow the study's input — re-running unchanged will OOM again."
fi
echo "Logs: $LOG_DIR"

[[ ${#failed[@]} -eq 0 && ${#oomed[@]} -eq 0 ]]
