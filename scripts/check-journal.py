#!/usr/bin/env python3
"""Check that splitting a long dossier into "current state" + journal lost nothing.

    check-journal.py <original.md> <slug>

- every line of the original body is found, unchanged, in topics/<slug>.md or journal/<slug>-journal.md;
- projected lines ([task:ID] / [cal:ID]) stay in topics/<slug>.md;
- "## État actuel" (current state) is at most 15 lines.
Exit 0 = compliant; otherwise the list of differences, exit 1.
"""
import argparse, os, re, sys

ROOT = os.environ.get("DOSSIERS_DIR", "")


def corps(path):
    t = open(path, encoding="utf-8").read()
    if t.startswith("---"):
        t = t[3:].partition("\n---")[2]
    return t


def lignes(t):
    return {l.strip() for l in t.splitlines() if l.strip()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("original", help="the dossier as it was before the split")
    ap.add_argument("slug", help="slug of the split dossier in $DOSSIERS_DIR/topics/")
    a = ap.parse_args()
    if not ROOT:
        sys.exit("check-journal.py: set DOSSIERS_DIR to your dossiers repository")
    topic = os.path.join(ROOT, "topics", a.slug + ".md")
    journal = os.path.join(ROOT, "journal", a.slug + "-journal.md")
    ecarts = []
    if not os.path.exists(journal):
        ecarts.append("journal missing")
    nouveau_topic = corps(topic)
    nouveau = lignes(nouveau_topic) | (lignes(corps(journal)) if os.path.exists(journal) else set())
    perdues = [l for l in lignes(corps(a.original)) if l not in nouveau]
    for l in perdues[:10]:
        ecarts.append("lost line: " + l[:120])
    if len(perdues) > 10:
        ecarts.append(f"... {len(perdues)} lost lines in total")
    for l in lignes(corps(a.original)):
        if re.search(r"\[(task|cal):[^\]]+\]", l) and l not in lignes(nouveau_topic):
            ecarts.append("projected line moved out of the dossier: " + l[:120])
    m = re.search(r"## État actuel\s*\n(.*?)(\n## |\Z)", nouveau_topic, re.S)
    if not m:
        ecarts.append('no "## État actuel" section')
    else:
        n = len([l for l in m.group(1).splitlines() if l.strip()])
        if n > 15:
            ecarts.append(f'"## État actuel" too long: {n} lines')
    taille = os.path.getsize(topic)
    print(f"{a.slug}: dossier {taille // 1024} KB, {'compliant' if not ecarts else str(len(ecarts)) + ' difference(s)'}")
    for e in ecarts:
        print("  " + e)
    sys.exit(1 if ecarts else 0)


if __name__ == "__main__":
    main()
