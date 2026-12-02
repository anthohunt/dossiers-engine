#!/usr/bin/env python3
"""Watch the syncs and alert the phone when one keeps failing.

A failing sync shows nowhere unless someone looks. Each sync records its state in DOSSIERS_STATE
(default ~/.local/state/dossiers-engine):
  <name>.status.json   {"ok": true}  or  {"ok": false, "error": "text"}   (scripts/sync.sh writes sync.status.json)
  <name>.error         a non-empty text file means failure; its content is the reason (for other sync tools)
When a sync has been failing for more than 15 minutes, a ntfy notification (priority 3) goes to the phone, at most
once every 6 hours per sync. Run it every 5 minutes (sync-watch.timer or cron).
ntfy settings: the NTFY_ENV file (see ../ntfy.env.example).
"""
import argparse
import glob
import json
import os
import time
import urllib.request

D = os.environ.get("DOSSIERS_STATE", os.path.expanduser("~/.local/state/dossiers-engine"))
STATE = os.path.join(D, "sync-watch.json")
THRESHOLD, REMINDER = 15 * 60, 6 * 3600


def env():
    e = {}
    for line in open(os.environ.get("NTFY_ENV", os.path.expanduser("~/.config/dossiers-engine/ntfy.env"))):
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.strip().split("=", 1)
            e[k] = v.strip().strip('"')
    return e


def states():
    """{sync name: None if ok, else the error text}."""
    out = {}
    for f in sorted(glob.glob(os.path.join(D, "*.status.json"))):
        name = os.path.basename(f)[: -len(".status.json")]
        try:
            j = json.load(open(f, encoding="utf-8-sig"))
            out[name] = None if j.get("ok") else (j.get("error") or "failed")
        except Exception as ex:
            out[name] = "unreadable state: %s" % ex
    for f in sorted(glob.glob(os.path.join(D, "*.error"))):
        name = os.path.basename(f)[: -len(".error")]
        out[name] = open(f).read().strip() or None
    return out


def notify(title, msg):
    e = env()
    req = urllib.request.Request(
        e["NTFY_URL"] + "/" + e["NTFY_TOPIC"], data=msg.encode(), method="POST",
        headers={"Authorization": "Bearer " + e["NTFY_TOKEN"], "Priority": "3",
                 "Tags": "warning", "Title": title.encode("ascii", "ignore").decode()})
    urllib.request.urlopen(req, timeout=15)


def check(now=None, send=notify):
    """One pass: update sync-watch.json and send the alerts that are due. Returns the alerts sent."""
    os.makedirs(D, exist_ok=True)
    st = json.load(open(STATE)) if os.path.exists(STATE) else {}
    now = time.time() if now is None else now
    sent = []
    for name, err in states().items():
        if not err:
            st[name] = {}
            continue
        s = st.setdefault(name, {})
        s.setdefault("since", now)
        if now - s["since"] >= THRESHOLD and now - s.get("notified", now - REMINDER) >= REMINDER:
            minutes = int((now - s["since"]) // 60)
            send("Sync failing: " + name, "For %d min. %s" % (minutes, err[:300]))
            s["notified"] = now
            sent.append(name)
    json.dump(st, open(STATE, "w"))
    return sent


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    check()
