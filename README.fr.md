[English](README.md) · **Français**

# dossiers-engine

[![tests](https://github.com/anthohunt/dossiers-engine/actions/workflows/tests.yml/badge.svg)](https://github.com/anthohunt/dossiers-engine/actions/workflows/tests.yml)

**Une mémoire longue pour un assistant d'IA : un fichier Markdown par sujet, dans un dépôt git privé.** L'assistant lit
un index de tous les sujets au début de chaque session et réécrit faits, décisions et prochaines étapes dans le bon
fichier. Les tâches, rendez-vous et alarmes écrits dans un fichier deviennent tâches Google, événements d'agenda et
alarmes du téléphone, sans doublon.

![Vraie session de terminal sur les dossiers d'exemple : les sections Pending, RDV et Alarme d'un dossier, l'index MEMORY.md généré, puis le projecteur à blanc qui liste les tâches et événements qu'il créerait](docs/img/terminal-dry-run.png)

*Sortie réelle des scripts sur `examples/` (projecteur à blanc, sans compte Google).*

## Fonctionnement

- **Écrire.** Le skill `update-dossier` (Claude Code) modifie `topics/<slug>.md` : état actuel, journal daté, actions,
  rendez-vous, alarmes.
- **Retrouver.** `MEMORY.md`, une ligne par dossier avec des alias en langage courant, est généré à partir des en-têtes
  et chargé au début de chaque session : « ouvre le dossier de la fête du quartier » mène au bon fichier sans recherche.
- **Projeter.** Les lignes de `## Pending`, `## RDV` et `## Alarme` deviennent tâches Google, événements d'agenda et
  alarmes du téléphone. Les identifiants sont écrits en retour à côté de chaque ligne : rien n'est créé deux fois.
- **Synchroniser.** `scripts/sync.sh` commite, rebase, remet les en-têtes au format, refait l'index, projette et
  pousse. Un vrai conflit laisse un fichier `.sync_broken` et un `sync.status.json` en échec ; `sync-watch` prévient le
  téléphone au bout de 15 minutes.
- **Rester privé.** Le moteur est public, vos dossiers non. Des exemples inventés sont dans `examples/` ; la méthode est
  dans `docs/methode.md`.

![Architecture de dossiers-engine : l'assistant écrit un dossier ; la synchro le commite, refait l'index, lance le projecteur vers Google Tasks, l'agenda et le téléphone, et pousse vers un dépôt distant privé que les autres machines tirent ; la session suivante lit l'index](docs/architecture.fr.svg)

## Démarrage (sans compte Google)

```bash
git clone https://github.com/anthohunt/dossiers-engine && cd dossiers-engine
python3 -m pip install -r requirements.txt                 # PyYAML
mkdir -p ~/mes-dossiers/{topics,journal} && git -C ~/mes-dossiers init
cp examples/topics/*.md ~/mes-dossiers/topics/ && cp examples/journal/*.md ~/mes-dossiers/journal/
export DOSSIERS_DIR=~/mes-dossiers                         # obligatoire pour tous les scripts
python3 scripts/gen-index.py                               # écrit ~/mes-dossiers/MEMORY.md
python3 scripts/projector/project.py --dry-run             # montre ce qui serait créé
python3 -m unittest discover -s tests                      # 21 tests, sans réseau
```

## Aller plus loin

- **Google.** `pip install -r scripts/projector/requirements.txt`, un projet Google Cloud avec les API Tasks et Calendar
  et un client OAuth *Desktop app*, puis une fois `python3 scripts/projector/authorize.py client_secret.json` (portées :
  Tasks et événements d'agenda seulement). Réglez `DOSSIERS_TZ` (par exemple `Europe/Paris`).
- **Synchro.** Ajoutez un dépôt distant privé, puis lancez
  `DOSSIERS_PROJECTOR_PYTHON=$(which python3) bash scripts/sync.sh` chaque minute par cron (`DOSSIERS_CRON=1`) ou un
  minuteur systemd ; le projecteur tourne alors au plus toutes les 9 minutes.
- **Alarmes.** `DOSSIERS_ALARM_CMD` désigne la commande qui fait sonner le téléphone : `scripts/ntfy-alarm-adapter.sh`
  avec un serveur [ntfy](https://docs.ntfy.sh) (`scripts/ntfy-server/`), ou la vôtre.
- **Skills.** Copiez `skills/update-dossier` et `skills/open-dossier` dans `~/.claude/skills/`, définissez
  `DOSSIERS_DIR` et `DOSSIERS_ENGINE` (ce clone) et importez `MEMORY.md` depuis votre `CLAUDE.md`.

Chaque script a `--help`. Le format d'un dossier est décrit dans le [README anglais](README.md#dossier-format).

## Limites

- **Linux seulement** (`flock`, `date -d`, `stat -c` de GNU).
- **Alarmes hebdomadaires** : ntfy ne programme que des messages ponctuels ; avec l'adaptateur fourni, ces lignes
  reçoivent `[alarm-unsupported]`.
- **Rendez-vous avec un invité externe** : sautés exprès (`NEEDS_CONFIRM`), une invitation partirait chez un tiers.
- Une alarme dont l'heure est passée est marquée `[alarm-missed]`.

## Licences

Code sous Apache 2.0 (`LICENSE`, `NOTICE`) ; documentation, exemples et skills sous CC BY 4.0 (`LICENSE-docs`).

---

**Anthony Hunt** · [Page du projet](https://ingevision.cloud/?p=dossiers) · [LinkedIn](https://www.linkedin.com/in/anthony-hunt-3948a9196) · [GitHub](https://github.com/anthohunt)
