# Revue du 02/12/2026 : dossiers-engine (terminée)

- **Branche** : https://github.com/anthohunt/dossiers-engine/tree/revue-0212 (non fusionnée dans `main`)
- **CI verte** (ruff, bash -n, shellcheck, 21 tests, Python 3.10 et 3.13) : https://github.com/anthohunt/dossiers-engine/actions/runs/46908401505
- **Audit** : `docs/audit-0212.md` (53 critiques)
- **Durée** : environ 75 minutes.

## Statut de chaque critique

| # | Critique (résumé) | Statut |
|---|---|---|
| C1 | README sans visuel | **Fait** : vraie capture de terminal (`docs/img/terminal-dry-run.png`, produite par Playwright à partir de la sortie réelle des scripts sur `examples/`) et schéma d'architecture repris de `refonte`. Les GIF de `refonte` ne sont pas repris : ils montrent une alarme hebdomadaire qui ne fonctionne pas avec ntfy (C26), et ce sont des animations, pas des captures. |
| C2 | Description GitHub | **À valider par Anthony** (texte proposé plus bas) |
| C3 | Topics | **À valider par Anthony** (liste proposée plus bas) |
| C4 | Titre trop long, accroche floue | **Fait** |
| C5 | Homepage non canonique | **Fait** dans le README ; réglage GitHub **à valider** |
| C6 | Branches de travail publiques | **À valider par Anthony** : après fusion, supprimer `refonte` et `revue-0212` |
| C7 | macOS annoncé, échec silencieux sans flock | **Fait** : README dit « Linux only », et `sync.sh` échoue bruyamment sans `flock` |
| C8 | Aucun chiffre | **Non fait** : les chiffres d'usage (236 dossiers, ~5 700 commits) ne sont pas prouvés dans le dépôt. Le seul chiffre gardé est « 21 tests ». À ajouter par Anthony s'il veut les assumer. |
| C9 | Pas de section Limitations | **Fait** (EN et FR) |
| C10 | « every minute » contre 9 min | **Fait** |
| C11 | `git clone <this repository>` | **Fait** (URL réelle ; démarrage rejoué sur un clone neuf) |
| C12 | PyYAML « for the index » | **Fait** (`pip install -r requirements.txt`) |
| C13 | Deux scripts ntfy ambigus | **Fait** : l'adaptateur s'appelle `ntfy-alarm-adapter.sh` et son rôle est documenté |
| C14 | Format en franglais, RDV non défini | **Fait en partie** : glossaire et section « Dossier format » dans le README. Des alias anglais des sections ne sont pas ajoutés (cela changerait le format que le parseur lit). |
| C15 | Titre anglais sur document français | **Fait** (titres en français, renvoi au README) |
| C16 | Aucun badge | **Fait** (tests, Python, licence) |
| C17 | `.claude/settings.json` (bypassPermissions) publié sur `revue-0212` | **À valider par Anthony** : c'est le réglage de cette session, posé par lui. Ne pas le fusionner dans `main` (le retirer avant, ou fusionner sans ce commit 1f19555). `.claude/settings.local.json` est ignoré. |
| C18 | Scripts qui écrivent dans le moteur sans DOSSIERS_DIR | **Fait** : tous les scripts exigent `DOSSIERS_DIR`, et `sync.sh` refuse le dépôt moteur (testé) |
| C19 | .gitignore incomplet | **Fait** |
| C20 | Commentaires sur l'usage privé | **Fait** (« 61 topics », « like before » retirés) |
| C21 | GIF lourds dans l'historique de `refonte` | **Fait sur cette branche** (aucun GIF repris) ; `refonte` reste à supprimer (C6) |
| C22 | sync-watch ne reçoit jamais d'état | **Fait** : `sync.sh` écrit `sync.status.json` à chaque passage, `sync-watch` le lit (testé) |
| C23 | docker-compose ne charge pas server.yml | **Fait** (montage direct de `server.yml`) |
| C24 | Noms FR/EN mélangés | **Fait** : `normalize.py`, `check-journal.py`, `authorize.py`, `ntfy-alarm-adapter.sh`, `DOSSIERS_PROJECTOR_PYTHON` (l'ancien nom est encore lu) |
| C25 | Français sans accents, messages mêlés | **Fait** : commentaires et messages des scripts en anglais. Les noms des tests et les skills restent en français accentué. |
| C26 | Alarmes hebdomadaires réessayées sans fin | **Fait** : le code 3 marque la ligne `[alarm-unsupported]` (testé), et la limite est documentée. La récurrence n'est pas implémentée avec ntfy. |
| C27 | RDV de 23 h qui finit avant de commencer | **Fait** (et fin des journées entières à J+1 ; testé) |
| C28 | `--help` dangereux | **Fait** : argparse ou `--help` dans tous les scripts |
| C29 | Pas de CI | **Fait** |
| C30 | Tests manquants | **Fait en partie** : 10 → 21 tests (conflit, branche, statut, RDV, alarmes, sync-watch, adaptateur). `ntfy-alarm.sh` (réseau), `Calendar.update` et la couverture ne sont pas faits. |
| C31 | Lint | **Fait** : ruff configuré dans `pyproject.toml`, 0 erreur ; variables inutiles retirées |
| C32 | Dépendances | **Fait** : `pyproject.toml` (extra `google`), bornes basses, requirements chaînés, image ntfy `v2.38.3` |
| C33 | Branche `main` en dur | **Fait** (branche courante ; testé sur `master`) |
| C34 | Portée OAuth trop large | **Fait** (`calendar.events`) ; voir les gestes de production |
| C35 | Exemples périmés | **Fait en partie** : dates passées à 2027 (le dry-run ne montre plus d'alarme manquée). Elles ne sont pas générées à partir de la date du jour. |
| C36 | Alarme du jour passée réessayée | **Fait** (`[alarm-missed]` ; testé) |
| C37 | ics sans DTEND | **Fait** (testé) |
| C38 | Le projecteur fait `git add -A` | **Fait** : il ne commite que les dossiers modifiés, et `--no-commit` est utilisé depuis `sync.sh` (testé) |
| C39 | Procédure de résolution inexistante | **Fait** (procédure écrite dans `.sync_broken`, étapes renumérotées) |
| C40 | Skills incohérents | **Fait** (séparateur, `gws` retiré, `DOSSIERS_ENGINE`) |
| C41 | systemd en dur, gauth.py exécutable | **Fait** |
| C42 | Peu de commits sur main | **Fait par cette branche** (une vingtaine de commits atomiques, à fusionner) |
| C43 | Ni release ni tag | **À valider par Anthony** (geste plus bas) |
| C44 | Langue des commits mélangée | **Fait pour l'avenir** (tous les commits de la branche sont en anglais) ; l'historique de `main` n'est pas réécrit |
| C45 | Pas de CHANGELOG ni de tickets | **Fait en partie** : `CHANGELOG.md` ajouté. Pas de tickets créés (réglage GitHub). |
| C46 | basic-memory : paquet, badges | **Fait en partie** : badges et `pyproject.toml` ; pas de publication PyPI |
| C47 | gcalcli : captures avant/après | **Fait en partie** : capture réelle du Markdown et de la projection à blanc. Pas de capture de Google Tasks ou de l'Agenda : il faudrait un vrai compte, à faire par Anthony. |
| C48 | superpowers : plugin Claude Code | **Non fait** (empaquetage plugin et marketplace : chantier à part) |
| C49 | Pitch du site différent | **À valider par Anthony** (site en ligne) |
| C50 | Page FR qui affiche le README anglais | **À valider par Anthony** (`README.fr.md` existe maintenant) |
| C51 | og:image d'un autre projet | **À valider par Anthony** (site en ligne) |
| C52 | Nom différent site / dépôt | **À valider par Anthony** |
| C53 | Le site embarque le README sans visuels | **À valider par Anthony** (régénérer `fiches/git/dossiers.json` après fusion) |

## Réglages GitHub proposés (non appliqués)

- **Description** : `Per-subject Markdown memory for an AI assistant (Claude Code), projected to Google Tasks, Google Calendar and phone alarms (ntfy).`
- **Topics** : `agent-memory`, `claude-code`, `claude-code-skills`, `markdown`, `git`, `llm-memory`, `google-tasks`, `google-calendar`, `ntfy`, `obsidian`, `python`
- **Site** : `https://ingevision.cloud/en/?p=dossiers` (URL canonique)

## Gestes à valider par Anthony

1. **Fusion** : relire la branche `revue-0212`, retirer `.claude/settings.json` (commit 1f19555) avant de fusionner dans `main`, puis supprimer les branches `refonte` et `revue-0212`.
2. **Production (machines qui font tourner le moteur)** :
   - remplacer `alarme-ntfy.sh` par `ntfy-alarm-adapter.sh` dans `DOSSIERS_ALARM_CMD` (si ntfy est utilisé) ;
   - définir `DOSSIERS_DIR` partout où cron ou systemd lance un script (c'est désormais obligatoire) ;
   - lancer le serveur ntfy avec le nouveau montage `server.yml`, puis vérifier que l'accès anonyme est refusé (`curl -d test https://<ntfy>/alarms` doit répondre 403) ;
   - facultatif : relancer `authorize.py` pour obtenir un jeton limité à `calendar.events` (le jeton actuel continue de fonctionner).
3. **Release** : après fusion, créer le tag `v0.2.0` sur `main`, avec la section « Unreleased » de `CHANGELOG.md` comme notes.
4. **Site** : afficher `README.fr.md` sur la page FR, mettre `img/dossiers.webp` en og:image et reprendre la même phrase d'accroche que le README.
