#!/bin/bash
# ntfy-alarm: an alarm that rings on the phone through a ntfy server (your own: see ntfy-server/).
# Usage: ntfy-alarm.sh "YYYY-MM-DD HH:MM" "Title" ["message"]   (time in DOSSIERS_TZ, UTC by default)
#        ntfy-alarm.sh now "Title" ["message"]
#        ntfy-alarm.sh cancel <id>          (cancels a scheduled alarm that has not rung yet, and its heads-up)
# Every dated alarm is preceded by a SILENT HEADS-UP 2 hours before (priority 2: no sound, no vibration, visible in
# the notification shade), published under the id "<id>-pre" so that it is cancelled with the alarm.
# If the alarm is less than 2 hours away, the heads-up is sent at once (except with "now").
# Each alarm is logged in a JSONL register (ALARM_REGISTER, default ~/.local/share/dossiers-engine/alarms.jsonl).
# Settings: the NTFY_ENV file (default ~/.config/dossiers-engine/ntfy.env) with NTFY_URL, NTFY_TOPIC, NTFY_TOKEN
# (see ntfy.env.example). Never commit that file. Linux only (GNU date).
set -euo pipefail
case "${1:-}" in -h|--help|"") sed -n '2,11p' "$0"; exit 0;; esac
. "${NTFY_ENV:-$HOME/.config/dossiers-engine/ntfy.env}"
REG="${ALARM_REGISTER:-$HOME/.local/share/dossiers-engine/alarms.jsonl}"
ZONE="${DOSSIERS_TZ:-UTC}"
mkdir -p "$(dirname "$REG")"
if [ "${1:-}" = cancel ]; then
  curl -sf -o /dev/null -w "cancelled: %{http_code}\n" -X DELETE -H "Authorization: Bearer $NTFY_TOKEN" "$NTFY_URL/$NTFY_TOPIC/$2"
  curl -s -o /dev/null -X DELETE -H "Authorization: Bearer $NTFY_TOKEN" "$NTFY_URL/$NTFY_TOPIC/$2-pre" || true
  python3 -c 'import json,sys,time;print(json.dumps({"op":"cancel","id":sys.argv[1],"at":int(time.time())}))' "$2" >> "$REG"
  exit
fi
WHEN=$1; TITLE=$2; MSG=${3:-$2}
H=(); TS=$(date +%s)
if [ "$WHEN" != now ]; then
  TS=$(TZ=$ZONE date -d "$WHEN" +%s) || { echo "invalid date: $WHEN" >&2; exit 1; }
  [ "$TS" -gt "$(date +%s)" ] || { echo "date in the past: $WHEN" >&2; exit 1; }
  H=(-H "At: $TS")
fi
OUT=$(curl -sf -H "Authorization: Bearer $NTFY_TOKEN" -H "Title: $TITLE" -H "Priority: 5" -H "Tags: alarm_clock" "${H[@]}" -d "$MSG" "$NTFY_URL/$NTFY_TOPIC")
ID=$(printf '%s' "$OUT" | python3 -c 'import json,sys;print(json.load(sys.stdin)["id"])') || { echo "unreadable ntfy answer: $OUT" >&2; exit 1; }
python3 -c 'import json,sys,time;print(json.dumps({"op":"create","id":sys.argv[1],"time":int(sys.argv[2]),"title":sys.argv[3],"msg":sys.argv[4],"source":"dossiers-engine (ntfy-alarm)","at":int(time.time())},ensure_ascii=False))' "$ID" "$TS" "$TITLE" "$MSG" >> "$REG"
HEADS_UP=7200
if [ "$WHEN" != now ]; then
  PRE=$((TS - HEADS_UP)); PH=()
  [ "$PRE" -gt "$(( $(date +%s) + 10 ))" ] && PH=(-H "At: $PRE")
  HHMM=$(TZ=$ZONE date -d @$TS +%H:%M)
  curl -sf -o /dev/null -H "Authorization: Bearer $NTFY_TOKEN" -H "Title: At $HHMM: $TITLE" -H "Priority: 2" -H "Tags: hourglass" "${PH[@]}" \
    -d "Alarm at $HHMM: $MSG" "$NTFY_URL/$NTFY_TOPIC/$ID-pre" && echo "silent heads-up: $(TZ=$ZONE date -d @$(( PRE > $(date +%s) ? PRE : $(date +%s) )) '+%Y-%m-%d %H:%M')"
fi
echo "\"id\":\"$ID\" \"time\":$TS ($(TZ=$ZONE date -d @$TS '+%Y-%m-%d %H:%M'))"
