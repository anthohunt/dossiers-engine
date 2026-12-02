#!/usr/bin/env python3
"""Normalise the front-matter and the links of the dossiers $DOSSIERS_DIR/topics/*.md.

One format, readable by Obsidian (flat properties) and by the scripts (gen-index.py and projector/project.py
read line by line):

    slug, type, status, updated, aliases, links, tasklist, calendar, repos, description

- A nested `metadata:` block (written by Claude Code's memory tool) is flattened; `name: ""`, `node_type`,
  `originSessionId` and `modified` are removed.
- `links:` becomes a list of "[[slug]]" (Obsidian counts them as links).
- Badly written links (dashes instead of underscores, a trailing `.md`, a missing prefix) are fixed in the
  header and in the body.

Idempotent: when there is nothing to change, no file is rewritten.
"""
import argparse, glob, json, os, re, sys, datetime
import yaml

ROOT = os.environ.get("DOSSIERS_DIR", "")
TOPICS = os.path.join(ROOT, "topics")
ORDRE = ["slug", "type", "status", "updated", "aliases", "links",
         "tasklist", "calendar", "repos", "description"]
LISTES = {"aliases", "links", "repos"}
JETES = {"node_type", "originSessionId", "modified"}
# Former dossier names: optional file scripts/renames.json {"old-name": "new_slug"}
_REN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "renames.json")
RENOMMES = json.load(open(_REN, encoding="utf-8")) if os.path.exists(_REN) else {}
PLAIN = re.compile(r"^[\w\d][\w\d .,/@()'+-]*$")


def slugs_connus():
    s = set()
    for p in glob.glob(os.path.join(ROOT, "**", "*.md"), recursive=True):
        if "/.git/" not in p:
            s.add(os.path.basename(p)[:-3])
    return s


def resoudre(cible, connus):
    c = cible.strip().strip("[]").strip()
    c = RENOMMES.get(c, c)
    if c in connus:
        return c
    essais = [c[:-3] if c.endswith(".md") else c]
    base = essais[0]
    essais += [base.replace("-", "_"), "project_" + base, "project_" + base.replace("-", "_"),
               "reference_" + base, "feedback_" + base]
    for e in essais:
        if e in connus:
            return e
    return None


def en_liste(v):
    if v is None or v == "":
        return []
    if isinstance(v, list):
        return [x for x in v if x not in (None, "")]
    if isinstance(v, str):
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            v = v[1:-1]
        return [x.strip().strip("'\"").strip("[]") for x in v.split(",") if x.strip()]
    return [v]


def unir(*listes):
    vu, out = set(), []
    for l in listes:
        for x in l:
            k = str(x).strip()
            if k and k not in vu:
                vu.add(k)
                out.append(k)
    return out


def scalaire(v):
    if isinstance(v, (datetime.date, datetime.datetime)):
        return v.isoformat()[:10]
    return v


def emettre(k, v):
    if k in LISTES:
        txt = yaml.safe_dump(v, default_flow_style=True, allow_unicode=True, width=100000).strip()
        return f"{k}: {txt}"
    v = scalaire(v)
    if isinstance(v, str) and PLAIN.match(v) and v.strip() == v and ": " not in v:
        return f"{k}: {v}"
    if isinstance(v, str):
        txt = yaml.safe_dump(v, allow_unicode=True, width=100000).strip()
        if txt.endswith("\n..."):
            txt = txt[:-4].strip()
        txt = txt.removesuffix("...").strip()
        return f"{k}: {txt}"
    return f"{k}: {yaml.safe_dump(v, default_flow_style=True, allow_unicode=True).strip().removesuffix('...').strip()}"


LIEN = re.compile(r"\[\[([^\]\|#\n]+)((?:[#|][^\]\n]*)?)\]\]")


def normaliser(path, connus, rapport):
    texte = open(path, encoding="utf-8").read()
    if not texte.startswith("---"):
        return None
    brut, sep, corps = texte[3:].partition("\n---")
    if not sep:
        return None
    fm = yaml.safe_load(brut) or {}
    meta = fm.pop("metadata", None) or {}
    nom = os.path.basename(path)[:-3]
    if fm.get("name", None) in ("", None):
        fm.pop("name", None)
    plat = {}
    for k in set(fm) | set(meta):
        a, b = fm.get(k), meta.get(k)
        if k in JETES:
            continue
        if k in LISTES:
            plat[k] = unir(en_liste(a), en_liste(b))
        elif k == "updated":
            vals = [str(scalaire(x)) for x in (a, b) if x]
            plat[k] = max(vals) if vals else None
        else:
            plat[k] = a if a not in (None, "") else b
    plat["slug"] = plat.get("slug") or nom
    # header links -> resolved "[[slug]]"
    liens = []
    for l in plat.get("links", []):
        c = l.strip()
        if c.startswith("[[") and c.endswith("]]"):
            c = c[2:-2]
        r = resoudre(c, connus)
        if r is None:
            rapport.append(f"{nom}: header link not found -> {c}")
            r = c
        if r != nom:
            liens.append(f"[[{r}]]")
    plat["links"] = unir(liens)
    lignes = []
    for k in ORDRE + sorted(k for k in plat if k not in ORDRE):
        v = plat.get(k)
        if v in (None, "", []):
            continue
        lignes.append(emettre(k, v))

    def corriger(m):
        cible, suite = m.group(1), m.group(2)
        r = resoudre(cible, connus)
        if r is None:
            rapport.append(f"{nom}: body link not found -> {cible.strip()}")
            return m.group(0)
        return f"[[{r}{suite}]]"

    corps = LIEN.sub(corriger, corps)
    neuf = "---\n" + "\n".join(lignes) + "\n---" + corps
    return neuf if neuf != texte else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry", action="store_true", help="report what would change, write nothing")
    ap.add_argument("--quiet", action="store_true", help="print only when files changed")
    a = ap.parse_args()
    dry, quiet = a.dry, a.quiet
    if not ROOT or not os.path.isdir(TOPICS):
        sys.exit("normalize.py: set DOSSIERS_DIR to your dossiers repository (it must contain topics/)")
    connus = slugs_connus()
    rapport, changes = [], 0
    for p in sorted(glob.glob(os.path.join(TOPICS, "*.md"))):
        try:
            neuf = normaliser(p, connus, rapport)
        except yaml.YAMLError as e:
            rapport.append(f"{os.path.basename(p)}: unreadable header ({e.__class__.__name__})")
            continue
        if neuf is not None:
            changes += 1
            if not dry:
                open(p, "w", encoding="utf-8", newline="\n").write(neuf)
    if not quiet or changes:
        print(f"{'to normalise' if dry else 'normalised'}: {changes} dossiers")
    if not quiet:
        for r in rapport:
            print("  " + r)


if __name__ == "__main__":
    main()
