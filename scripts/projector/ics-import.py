#!/usr/bin/env python3
"""ics-import.py: import an .ics invitation (read on stdin) into Google Calendar.

Adds an invitation received by e-mail (.ics attachment) without going through the calendar's web interface.
Reuses the projector's token (gauth.py, same calendar).

For each VEVENT: look the event up by iCalUID; missing -> events.import;
present -> patch the fields that changed; METHOD:CANCEL -> status cancelled.
Output: one JSON line {ok, events:[{action, summary, start, end, link, id}]}.
"""
import sys, json, argparse, datetime, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from icalendar import Calendar

TZ = os.environ.get("DOSSIERS_TZ", "UTC")
FIELDS = ("summary", "location", "description", "start", "end", "status", "sequence")


def _when(prop):
    """DTSTART/DTEND property -> Google dict ({date} or {dateTime, timeZone})."""
    v = prop.dt
    if isinstance(v, datetime.datetime):
        tzid = prop.params.get("TZID")
        if v.tzinfo is None:
            return {"dateTime": v.isoformat(), "timeZone": tzid or TZ}
        if tzid:
            return {"dateTime": v.replace(tzinfo=None).isoformat(), "timeZone": str(tzid)}
        return {"dateTime": v.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    return {"date": v.isoformat()}


def _text(ev, key):
    v = ev.get(key)
    return str(v).strip() if v is not None else None


def events_from_ics(raw):
    cal = Calendar.from_ical(raw)
    method = str(cal.get("METHOD") or "REQUEST").upper()
    out = []
    for ev in cal.walk("VEVENT"):
        uid = _text(ev, "UID")
        if not uid:
            continue
        body = {"iCalUID": uid, "start": _when(ev["DTSTART"])}
        if ev.get("DTEND") is not None:
            body["end"] = _when(ev["DTEND"])
        elif ev.get("DURATION") is not None:
            end = ev["DTSTART"].dt + ev["DURATION"].dt
            body["end"] = _when(type("P", (), {"dt": end, "params": ev["DTSTART"].params})())
        elif "date" in body["start"]:
            # All-day event without DTEND: one day (Google's end date is exclusive).
            body["end"] = {"date": (ev["DTSTART"].dt + datetime.timedelta(days=1)).isoformat()}
        else:
            body["end"] = dict(body["start"])
        for k in ("summary", "location", "description"):
            t = _text(ev, k.upper())
            if t:
                body[k] = t
        seq = ev.get("SEQUENCE")
        if seq is not None:
            body["sequence"] = int(seq)
        st = _text(ev, "STATUS")
        if method == "CANCEL" or (st and st.upper() == "CANCELLED"):
            body["status"] = "cancelled"
        elif st and st.upper() == "TENTATIVE":
            body["status"] = "tentative"
        else:
            body["status"] = "confirmed"
        rr = ev.get("RRULE")
        if rr is not None:
            body["recurrence"] = ["RRULE:" + rr.to_ical().decode()]
        out.append(body)
    return method, out


def _differs(ev, body):
    patch = {}
    for k in FIELDS:
        if k in body and ev.get(k) != body[k]:
            if k in ("start", "end"):
                # Google returns an offset: compare after a rough normalisation
                a, b = ev.get(k, {}), body[k]
                same = ("date" in a and a.get("date") == b.get("date")) or (
                    "dateTime" in a and b.get("dateTime") and a["dateTime"][:19] == b["dateTime"][:19]
                    and (not b.get("timeZone") or a.get("timeZone") == b.get("timeZone")))
                if same:
                    continue
            patch[k] = body[k]
    return patch


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="print the events, do not touch the calendar")
    ap.add_argument("--calendar", default="primary", help="calendar id (default: primary)")
    a = ap.parse_args()
    raw = sys.stdin.buffer.read()
    method, bodies = events_from_ics(raw)
    if not bodies:
        print(json.dumps({"ok": False, "error": "no VEVENT in the input"}))
        return 2
    if a.dry_run:
        print(json.dumps({"ok": True, "dry": True, "method": method,
                          "events": [{"action": "dry", **b} for b in bodies]}, ensure_ascii=False))
        return 0
    from gauth import calendar_service
    svc = calendar_service()
    results = []
    for body in bodies:
        found = svc.events().list(calendarId=a.calendar, iCalUID=body["iCalUID"],
                                  showDeleted=True, maxResults=5).execute().get("items", [])
        found = [f for f in found if not f.get("recurringEventId")] or found
        if found:
            ev = found[0]
            patch = _differs(ev, body)
            if patch:
                ev = svc.events().patch(calendarId=a.calendar, eventId=ev["id"], body=patch).execute()
                action = "updated" if body["status"] != "cancelled" else "cancelled"
            else:
                action = "up to date"
        else:
            if body["status"] == "cancelled":
                results.append({"action": "cancellation ignored (not found)", "summary": body.get("summary")})
                continue
            body.setdefault("reminders", {"useDefault": False, "overrides": [
                {"method": "popup", "minutes": 1440}, {"method": "popup", "minutes": 60}]})
            ev = svc.events().import_(calendarId=a.calendar, body=body).execute()
            action = "added"
        results.append({"action": action, "summary": ev.get("summary"), "start": ev.get("start"),
                        "end": ev.get("end"), "link": ev.get("htmlLink"), "id": ev.get("id")})
    print(json.dumps({"ok": True, "method": method, "events": results}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"}, ensure_ascii=False))
        sys.exit(1)
