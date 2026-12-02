**English** · [Français](README.fr.md)

# dossiers-engine

[![tests](https://github.com/anthohunt/dossiers-engine/actions/workflows/tests.yml/badge.svg)](https://github.com/anthohunt/dossiers-engine/actions/workflows/tests.yml)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![License: Apache-2.0 / CC BY 4.0](https://img.shields.io/badge/license-Apache--2.0%20%2F%20CC%20BY%204.0-lightgrey)

**A long-term memory for an AI assistant: one Markdown file per subject in a private git repository.** The assistant
reads an index of all subjects at the start of each session and writes facts, decisions and next steps back into the
right file. Tasks, appointments and alarms written in a file become Google Tasks, Google Calendar events and phone
alarms, without duplicates.

![Real terminal session on the example dossiers: the Pending, RDV and Alarme sections of a dossier, the generated MEMORY.md index, and the projector's dry run listing the tasks and events it would create](docs/img/terminal-dry-run.png)

*Real output of the scripts on `examples/` (projector in dry-run mode, no Google account).*

## How it works

- **Write.** The `update-dossier` skill (Claude Code) edits `topics/<slug>.md`: current state, dated journal, actions,
  appointments, alarms.
- **Find.** `MEMORY.md`, one line per dossier with natural-language aliases, is generated from the headers and loaded at
  the start of each session, so "open the street party dossier" lands on the right file without a search.
- **Project.** Lines under `## Pending`, `## RDV` (appointments) and `## Alarme` become Google Tasks, Calendar events and
  phone alarms. The IDs are written back next to each line, so nothing is created twice.
- **Sync.** `scripts/sync.sh` commits, rebases, normalises headers, rebuilds the index, projects and pushes. A real
  conflict leaves a `.sync_broken` file and a failed `sync.status.json`; `sync-watch` alerts the phone after 15 minutes.
- **Stay private.** The engine is public, your dossiers are not. Invented examples are in `examples/`; the method is
  described in `docs/methode.md` (French).

![Architecture: the assistant writes a dossier; the sync commits it, rebuilds the index, runs the projector towards Google Tasks, Calendar and the phone, and pushes to a private remote that other machines pull; the next session reads the index](docs/architecture.svg)

<details><summary>Diagram in French</summary>

![Architecture de dossiers-engine](docs/architecture.fr.svg)

</details>

## Quick start (no Google account needed)

```bash
git clone https://github.com/anthohunt/dossiers-engine && cd dossiers-engine
python3 -m pip install -r requirements.txt                 # PyYAML
mkdir -p ~/my-dossiers/{topics,journal} && git -C ~/my-dossiers init
cp examples/topics/*.md ~/my-dossiers/topics/ && cp examples/journal/*.md ~/my-dossiers/journal/
export DOSSIERS_DIR=~/my-dossiers                          # every script requires it
python3 scripts/gen-index.py                               # writes ~/my-dossiers/MEMORY.md
python3 scripts/projector/project.py --dry-run             # shows what would be created
python3 -m unittest discover -s tests                      # 21 tests, no network
```

## Going further

**Google.** `pip install -r scripts/projector/requirements.txt`, a Google Cloud project with the Tasks and Calendar
APIs enabled and an OAuth client of type *Desktop app*, then once:
`python3 scripts/projector/authorize.py client_secret.json` (scopes: Tasks and Calendar events only; the token goes to
`~/.config/dossiers-engine/token.json`). Tasks go to the list named by `tasklist:` in a dossier's header; events go to
the primary calendar or to `calendar: <calendarId>`. Set `DOSSIERS_TZ` (e.g. `Europe/Paris`) to the time zone of the
hours you write.

**Sync.** Add a private remote to your dossiers repository, then run
`DOSSIERS_PROJECTOR_PYTHON=$(which python3) bash scripts/sync.sh` from cron every minute (with `DOSSIERS_CRON=1`) or a
systemd timer. Under cron or systemd the projector itself runs at most every 9 minutes; a manual run always projects.
Add `.projector.log` and `.sync_broken` to the dossiers repository's `.gitignore`.

**Alarms.** `DOSSIERS_ALARM_CMD` names the command that rings the phone. `scripts/ntfy-alarm-adapter.sh` translates the
projector's call into `scripts/ntfy-alarm.sh`, which talks to a [ntfy](https://docs.ntfy.sh) server
(`scripts/ntfy-server/` has a docker-compose file; settings in `scripts/ntfy.env.example`). Any other command that
accepts `--hour H --minute M --label TEXT [--days 2,3] [--silent] [--no-vibrate]` works too.

**Sync alerts.** `scripts/sync-watch/` (script and systemd units) sends a ntfy notification when a sync has been failing
for 15 minutes.

**Skills.** Copy `skills/update-dossier` and `skills/open-dossier` into `~/.claude/skills/`, set `DOSSIERS_DIR` and
`DOSSIERS_ENGINE` (this clone), and import `MEMORY.md` from your `CLAUDE.md`
([Claude Code](https://code.claude.com/docs/en/overview)).

Other settings: `DOSSIERS_STATE` (logs and sync state, default `~/.local/state/dossiers-engine`), `DOSSIERS_PYTHON`,
`DOSSIERS_GOOGLE_TOKEN`, `NTFY_ENV`, `ALARM_REGISTER`. Every script has `--help`.

## Dossier format

```markdown
---
slug: project_street_party
type: project            # project | reference | feedback | user
aliases: [street party, neighbours' lunch]
tasklist: Street party   # Google Tasks list (optional)
---
## État actuel           <- current state, its first point is the index summary
## Pending               <- "- text (due YYYY-MM-DD)"            -> Google Tasks
## RDV                   <- "- YYYY-MM-DD [HH:MM] text"          -> Google Calendar
## Alarme                <- "- YYYY-MM-DD HH:MM text"            -> phone alarm
```

The section names are French (`État actuel` = current state, `RDV` = appointment, `Alarme` = alarm) because the
scripts parse them; the skills are in French too. Striking a line (`~~…~~`) completes the task or deletes the event.

## Limitations

- **Linux only**: the shell scripts rely on GNU `flock`, `date -d` and `stat -c`. `sync.sh` stops with an error if
  `flock` is missing.
- **Weekly alarms** (`weekly:SAM 09:00 …`) need an alarm command that supports them. ntfy only schedules one-off
  messages, so with the provided adapter these lines are marked `[alarm-unsupported]`.
- **Appointments with an external attendee** (`@attendee=…`) are skipped on purpose (`NEEDS_CONFIRM`): an invitation
  would be sent to someone else.
- An alarm is set on its day only; an alarm whose time has passed is marked `[alarm-missed]`.
- The section names are French and are not configurable.

## Licenses

Code under Apache 2.0 (`LICENSE`, `NOTICE`); documentation, examples and skills under CC BY 4.0 (`LICENSE-docs`).
Dependencies are installed from PyPI, not redistributed. Changes are listed in `CHANGELOG.md`.

---

**Anthony Hunt** · [Project page](https://ingevision.cloud/en/?p=dossiers) · [LinkedIn](https://www.linkedin.com/in/anthony-hunt-3948a9196) · [GitHub](https://github.com/anthohunt)
