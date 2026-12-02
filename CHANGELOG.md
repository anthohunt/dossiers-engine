# Changelog

## Unreleased (review of 2 December 2026)

- Scripts renamed to English: `normalize.py`, `check-journal.py`, `projector/authorize.py`, `ntfy-alarm-adapter.sh`.
  `DOSSIERS_PROJECTOR_PYTHON` replaces `DOSSIERS_PROJECTEUR_PYTHON` (still read).
- Every script requires `DOSSIERS_DIR` and has `--help`; `sync.sh` refuses to run on the engine repository.
- `sync.sh` follows the current branch, writes `sync.status.json` (read by `sync-watch`) and fails loudly without `flock`.
- Projector: late (23:xx) and all-day events end after they start; unsupported weekly alarms and missed same-day
  alarms are marked instead of retried; only the changed dossiers are committed.
- `ics-import.py`: an all-day event without `DTEND` lasts one day.
- OAuth scope narrowed to `calendar.events`.
- ntfy server: `server.yml` is now actually mounted; image pinned.
- `pyproject.toml`, ruff, shellcheck, GitHub Actions CI; 21 tests.
- README rewritten with a real terminal capture, the architecture diagram, limitations and a French version.

## 0.1.0 — 26 October 2026

First public version.
