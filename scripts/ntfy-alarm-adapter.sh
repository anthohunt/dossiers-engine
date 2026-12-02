#!/bin/bash
# Adapter: turns the projector's alarm call (DOSSIERS_ALARM_CMD) into a ntfy-alarm.sh call.
#   ntfy-alarm-adapter.sh --hour 7 --minute 15 --label "Title" [--days 2,3] [--silent] [--no-vibrate]
# ntfy only schedules one-off messages: the alarm rings today at the given time. --days (weekly alarms), --silent
# and --no-vibrate cannot be honoured, so they exit with code 3: the projector then marks the line
# [alarm-unsupported] instead of pretending it was set.
set -euo pipefail
HOUR=; MIN=; LABEL=
while [ $# -gt 0 ]; do case "$1" in
  --hour) HOUR=$2; shift;; --minute) MIN=$2; shift;; --label) LABEL=$2; shift;;
  --days|--silent|--no-vibrate) echo "option not supported with ntfy: $1" >&2; exit 3;;
  -h|--help) sed -n '2,6p' "$0"; exit 0;;
esac; shift; done
[ -n "$HOUR" ] && [ -n "$MIN" ] && [ -n "$LABEL" ] || { echo "usage: --hour H --minute M --label TEXT" >&2; exit 2; }
ZONE="${DOSSIERS_TZ:-UTC}"
exec "$(dirname "$0")/ntfy-alarm.sh" "$(TZ=$ZONE date +%F) $(printf '%02d:%02d' "$HOUR" "$((10#$MIN))")" "$LABEL"
