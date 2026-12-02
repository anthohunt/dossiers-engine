#!/usr/bin/env python3
"""Regenerate $DOSSIERS_DIR/MEMORY.md from the front-matter of topics/*.md (standard library only).

One line per dossier: slug, aliases (project and reference dossiers), and the first point of "## État actuel".
"""
import argparse, os, glob, re, sys
ROOT = os.environ.get("DOSSIERS_DIR", "")
TOPICS = os.path.join(ROOT, "topics")
MAX_ALIASES = 100  # alias characters kept per entry (MEMORY.md is loaded in every session)


def parse(path):
    t = open(path, encoding="utf-8").read()
    if not t.startswith("---"):
        return None
    fm_raw, _, body = t[3:].partition("---")
    fm = {}
    # A key holds its value inline (`aliases: [a, b]`) or opens a multi-line YAML list
    # (`aliases:` then `- item` lines). normalize.py writes the second form, so both are read.
    liste_en_cours = None
    for line in fm_raw.strip().splitlines():
        nu = line.strip()
        if liste_en_cours and nu.startswith("- "):
            item = nu[2:].strip().strip('"').strip("'")
            deja = fm[liste_en_cours]
            fm[liste_en_cours] = f"{deja}, {item}" if deja else item
            continue
        if ":" in line:
            k, _, v = line.partition(":")
            k, v = k.strip(), v.strip()
            fm[k] = v
            liste_en_cours = k if v == "" else None
        else:
            liste_en_cours = None
    hook = ""
    m = re.search(r"## État actuel\s*\n(.*?)(\n##|\Z)", body, re.S)
    if m:
        for ln in m.group(1).splitlines():
            ln = ln.strip()
            if ln[:1] in ("-", "•", "*"):
                hook = ln.lstrip("-•* ").strip()
                break
    return fm, hook


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    if not ROOT or not os.path.isdir(TOPICS):
        sys.exit("gen-index.py: set DOSSIERS_DIR to your dossiers repository (it must contain topics/)")
    rows = []
    for path in sorted(glob.glob(os.path.join(TOPICS, "*.md"))):
        if os.path.basename(path).startswith("_"):
            continue
        parsed = parse(path)
        if not parsed:
            continue
        fm, hook = parsed
        slug = fm.get("slug", os.path.basename(path)[:-3])
        hook = (hook[:55] + "…") if len(hook) > 55 else hook
        # Aliases = semantic-matching surface for project/reference dossiers.
        # Single-line `aliases: [a, b, c]` in front-matter -> shown in-context
        # so the spoken name resolves without grep. feedback/user have none.
        aliases = fm.get("aliases", "").strip().strip("[]").strip()
        # normalize.py writes the list as YAML: an alias holding ":" or "," is quoted; strip the quotes.
        aliases = ", ".join(a.strip().strip("'\"") for a in aliases.split(", ")) if aliases else ""
        # MEMORY.md is loaded whole into every session: keep the first aliases (the most telling come first)
        # and cut on a comma so that no alias is left half-written.
        if len(aliases) > MAX_ALIASES:
            aliases = aliases[:MAX_ALIASES].rsplit(",", 1)[0].strip() + ", …"
        typ = fm.get("type", "")
        if aliases and typ in ("project", "reference"):
            rows.append(f"- {slug} ⟨{aliases}⟩ — {hook}")
        else:
            rows.append(f"- {slug} — {hook}")
    header = ("# Memory Index (auto-generated — do not edit by hand)\n"
              "# Each topic's file = topics/<slug>.md\n\n")
    out = header + "\n".join(rows) + "\n"
    open(os.path.join(ROOT, "MEMORY.md"), "w", encoding="utf-8").write(out)
    print(f"wrote MEMORY.md: {len(rows)} topics, {len(out)} bytes")
    if len(out) > 40*1024:
        print("WARNING: index over 40KB", file=sys.stderr)


if __name__ == "__main__":
    main()
