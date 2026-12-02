#!/bin/bash
# Git sync of the dossiers repository. Run it every minute (cron or a systemd timer).
# It never fails silently: on a real conflict it writes $DOSSIERS_DIR/.sync_broken, and it always records the
# outcome in $DOSSIERS_STATE/sync.status.json, which sync-watch reads to alert the phone.
# Linux only (GNU flock, stat and date).

set -Eeuo pipefail
export GIT_TERMINAL_PROMPT=0

ENGINE="$(cd "$(dirname "$0")" && pwd)"            # scripts/ of this engine repository
STATE="${DOSSIERS_STATE:-$HOME/.local/state/dossiers-engine}"   # logs and sync state, outside the repository
PYTHON="${DOSSIERS_PYTHON:-python3}"                # interpreter with PyYAML
# Interpreter with the Google libraries; projection is off when unset. The French name is still read.
PROJECTOR_PYTHON="${DOSSIERS_PROJECTOR_PYTHON:-${DOSSIERS_PROJECTEUR_PYTHON:-}}"
mkdir -p "$STATE"
STATUS="$STATE/sync.status.json"

status() {  # status <ok:true|false> [error]
  "$PYTHON" -c 'import json,sys,time;json.dump({"ok":sys.argv[1]=="true","error":sys.argv[2],"at":int(time.time())},open(sys.argv[3],"w"))' \
    "$1" "${2:-}" "$STATUS" 2>/dev/null || true
}

die() { echo "sync.sh: $1" >&2; status false "$1"; exit 1; }

[ -n "${DOSSIERS_DIR:-}" ] || die "DOSSIERS_DIR is not set (path of your private dossiers repository)"
REPO="$(cd "$DOSSIERS_DIR" 2>/dev/null && pwd)" || die "DOSSIERS_DIR does not exist: $DOSSIERS_DIR"
[ "$REPO" != "$(cd "$ENGINE/.." && pwd)" ] || die "DOSSIERS_DIR points to the engine itself; use a separate private repository"
export DOSSIERS_DIR="$REPO"
command -v flock >/dev/null || die "flock not found (util-linux); this script runs on Linux only"

SENTINEL_BROKEN="$REPO/.sync_broken"
ERROR_LOG="$STATE/sync-errors.log"

# One writer at a time (advisory lock). Another sync already running is not an error.
exec 200>"$STATE/sync.lock"
flock -n 200 || exit 0

cd "$REPO"
BRANCH="$(git symbolic-ref --short HEAD 2>/dev/null)" || die "$REPO is not a git repository on a branch"

fail() {
  local reason="$1" head timestamp
  head=$(git rev-parse HEAD 2>/dev/null || echo "?")
  timestamp=$(date -Is)
  {
    echo "[$timestamp] SYNC BROKEN"
    echo "  reason: $reason"
    echo "  HEAD: $head"
    echo "  ahead/behind: $(git rev-list --left-right --count "$BRANCH...origin/$BRANCH" 2>/dev/null || echo '?/?')"
    echo "  git status:"
    git status -s 2>&1 | sed 's/^/    /'
    echo "---"
  } | tee -a "$ERROR_LOG"
  cat > "$SENTINEL_BROKEN" <<EOF
$timestamp
$reason

HEAD: $head
Details: $ERROR_LOG
To resolve: in $REPO, run "git pull --rebase origin $BRANCH", fix the conflicting files, "git rebase --continue",
then run sync.sh again; it removes this file once a full sync succeeds.
EOF
  status false "$reason"
  exit 1
}

trap 'fail "unexpected failure at line $LINENO"' ERR

# 1) Commit local changes.
git add -A
if ! git diff --cached --quiet; then
  git commit -m "sync: $(date -Is)" >/dev/null
fi

# 2) Fetch and integrate the remote: fast-forward, else rebase, else merge, else stop with .sync_broken.
git fetch origin "$BRANCH" >/dev/null 2>&1 || fail "fetch failed"

LOCAL=$(git rev-parse "$BRANCH")
REMOTE=$(git rev-parse "origin/$BRANCH")
BASE=$(git merge-base "$BRANCH" "origin/$BRANCH" 2>/dev/null || echo "")

if [ "$LOCAL" = "$REMOTE" ] || [ "$REMOTE" = "$BASE" ]; then
  :  # in sync, or only ahead: pushed at step 5
elif [ "$LOCAL" = "$BASE" ]; then
  git pull --ff-only origin "$BRANCH" >/dev/null 2>&1 || fail "fast-forward pull failed"
elif git pull --rebase --autostash origin "$BRANCH" >/dev/null 2>&1; then
  :
else
  git rebase --abort 2>/dev/null || true
  if ! git merge --no-edit "origin/$BRANCH" >/dev/null 2>&1; then
    git merge --abort 2>/dev/null || true
    fail "diverged and both rebase and merge failed (local=$LOCAL remote=$REMOTE)"
  fi
fi

# 3) One header format (readable by Obsidian), then the index.
"$PYTHON" "$ENGINE/normalize.py" --quiet >/dev/null 2>&1 || true
"$PYTHON" "$ENGINE/gen-index.py" >/dev/null 2>&1 || fail "memory index generation failed"

# 4) Projector: writes [task:ID] / [cal:ID] back into the dossiers. Under systemd or cron (INVOCATION_ID or
#    DOSSIERS_CRON=1) it runs at most once every 9 minutes; a manual run always projects.
PROJ_STAMP="$STATE/projector.stamp"
if [ -n "$PROJECTOR_PYTHON" ] && [ -x "$PROJECTOR_PYTHON" ] && { { [ -z "${INVOCATION_ID:-}" ] && [ "${DOSSIERS_CRON:-0}" != 1 ]; } || [ ! -f "$PROJ_STAMP" ] || [ $(( $(date +%s) - $(stat -c %Y "$PROJ_STAMP") )) -ge 540 ]; }; then
  touch "$PROJ_STAMP"
  "$PROJECTOR_PYTHON" "$ENGINE/projector/project.py" --no-commit >> "$REPO/.projector.log" 2>&1 || true
fi

git add -A
if ! git diff --cached --quiet; then
  git commit -m "sync: index+project" >/dev/null 2>&1
fi

# 5) Push; on a race with another machine, fetch, rebase and retry once.
if ! git push origin "$BRANCH" >/dev/null 2>&1; then
  git fetch origin "$BRANCH" >/dev/null 2>&1 || true
  if git pull --rebase --autostash origin "$BRANCH" >/dev/null 2>&1; then
    git push origin "$BRANCH" >/dev/null 2>&1 || fail "push failed after rebase-retry"
  else
    git rebase --abort 2>/dev/null || true
    fail "push failed, retry rebase also failed"
  fi
fi

# Success only after the full round trip.
rm -f "$SENTINEL_BROKEN"
date -Is > "$STATE/sync.success"
status true
