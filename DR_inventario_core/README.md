# DR_inventario_core

## Automated MariaDB backup and recovery pipeline

Automated backup system for the Inventario Core database, developed in Python. It generates backups from a containerized MariaDB instance, verifies that they can be restored in an isolated environment, and then transfers them to a local storage server.

A backup that has never been restored is just a file. This system does not consider a backup valid merely because it was generated: it must be restorable and pass the defined checks before it is distributed. If anything fails, it reports the exact stage over Telegram and the full detail stays in the log.

## Numbers

- **37 tables** as the minimum expected threshold; `CHECK TABLE` runs over every recovered table.
- **02:00** — daily unattended run under systemd, with no manual intervention.
- **7 days** of retention on the VPS, **30 days** on the local server.
- **1 smoke query** on the business-critical table: total records, unique identifiers, and empty values.

## Architecture

The project is split into independent modules coordinated by a central orchestrator. Each module performs one specific task; the orchestrator keeps control of the flow, the stages, and general error handling.

| Module | Responsibility |
|---|---|
| `pipeline.py` | Coordinates the stages, records the run, and centralizes error handling and notifications. |
| `config.py` | Loads and validates configuration variables from `.config.env`. |
| `get_dump.py` | Generates the backup with `mariadb-dump` and compresses it with gzip. |
| `dr_runner.py` | Restores the backup into a test MariaDB container and runs the validations. |
| `ship_to_local.py` | Transfers the validated backup to local storage over rsync. |
| `prune_backups.py` | Applies retention policies and manages quarantined files. |
| `notifier.py` | Sends run and failure notifications over Telegram. |
| `exceptions_handler.py` | Centralizes error formatting to ease diagnosis. |

## Execution flow

### 1. Backup generation

- Runs `mariadb-dump` from the production container, with `--single-transaction`, `--routines`, and `--triggers`.
- Compresses the output with gzip, through a pipe between processes.
- Writes a temporary `.part` file first.
- Publishes the final file only when generation and compression finish correctly.

The temporary file prevents an incomplete generation from being presented as a valid backup.

### 2. Restore and validation

Before transferring the backup, its recoverability is verified in an isolated MariaDB environment:

- Start the test container.
- Wait until MariaDB accepts connections.
- Create the test database.
- Restore the backup through a decompression-and-import pipeline, with no intermediate SQL file.
- Check the table count, using 37 as the minimum expected threshold.
- Run `CHECK TABLE` over the recovered tables.
- Run a functional validation query on `responsivas_celulares`, checking records, unique IMEI identifiers, and empty values.

At the end, the test environment is torn down whether validation succeeds or fails. Validation detects restore problems and structural and functional inconsistencies; it does not claim to replace an exhaustive audit of every business rule.

### 3. Transfer to local storage

Only after validation passes is the backup transferred to the local server, over rsync.

The destination is a CIFS/SMB share with automount: the mount activates on use, so the pipeline touches the directory to wake it before checking the mount point. If the local server does not respond or the transfer fails, the pipeline logs the error and stops the remaining stages. In particular, nothing is purged.

### 4. Retention and quarantine

Once the transfer completes, pruning runs on both destinations with independent retention: 7 days on the VPS and 30 days on the local server.

- Files are identified by a naming pattern and timestamps.
- Backups past their retention period are deleted.
- Files with invalid names or dates are moved to a quarantine folder for review instead of being deleted automatically. A file with a strange timestamp, for example from a system clock failure, goes to quarantine; it is not discarded.

If the transfer does not complete, pruning does not run.

### 5. Notifications and logging

- **Logging:** records events, stages, warnings, and error detail through a rotating file handler (200 MB per file, 3 historical files).
- **Telegram:** sends short success or failure notifications naming the stage. Technical detail lives in the log, not in the chat, to avoid alert fatigue.

Notifications are *best-effort*: a Telegram communication problem does not interrupt the main backup process.

## Design decisions

**Integrity is a gate, not a report.** Generating a file does not guarantee it can be recovered. That is why the backup must be restored and pass the checks before it is fit for distribution. Copying garbage to two places is not a backup; it is duplicated garbage.

**Separation of responsibilities.** Each module performs one specific task. The orchestrator keeps control of the flow, the stages, and general error handling. The arms execute; the brain decides.

**Temporary files during generation.** The backup does not get its final name until generation and compression finish correctly.

**No purge after a failed transfer.** If the copy to local storage is not confirmed, the existing backup set is kept and everything is copied again the next day. A backup is never deleted without a confirmed local copy.

**Quarantine before deletion.** Files that do not match the expected pattern are set aside for review, avoiding destructive decisions on inconsistent information.

**External configuration.** Paths, credentials, and retention periods are managed through environment variables. Configuration is validated at startup: if a required variable is missing, the process does not start half-configured.

**Errors by stage.** Every failure says where it happened; warnings accumulate in the log without aborting the run.

## Configuration

The project uses a `.config.env` file located next to the configuration modules.

Required variables:

| Variable | Description |
|---|---|
| `CONTAINER_NAME` | Production MariaDB container. |
| `DB_USER` | Database user. |
| `DB_PASSWORD` | Database user password. |
| `MARIADB_ROOT_PASSWORD` | MariaDB administration password. |
| `DB_NAME` | Database name. |
| `BACKUP_DIR` | Local backup generation directory. |
| `RETENTION_DAYS` | Retention days on the VPS. |
| `MOUNT_POINT` | Local storage mount point. |
| `LOG_DIR` | Log directory. |
| `REMOTE_BACKUP_DIR` | Backup directory on the local server. |
| `REMOTE_RETENTION_DAYS` | Retention days on the local server. |

Optional variables:

- `TELEGRAM_TOKEN`
- `TELEGRAM_CHAT_ID`

Real credentials and tokens must not be included in the repository.

## Technical requirements

- Linux.
- Python 3.
- Docker and Docker Compose.
- MariaDB and `mariadb-dump`.
- gzip.
- rsync.
- python-dotenv.
- pyTelegramBotAPI, for notifications.
- A storage destination reachable from the server running the pipeline.

## Repository structure

```text
DR_inventario_core/
├── pipeline.py
├── config.py
├── get_dump.py
├── dr_runner.py
├── ship_to_local.py
├── prune_backups.py
├── notifier.py
├── exceptions_handler.py
├── systemd/
│   ├── inventario-core-dr.service
│   └── inventario-core-dr.timer
├── .config.env.example
├── .env.example
├── .gitignore
├── README.md
└── README.es.md
```

The `.config.env` file holds the real environment configuration and is not included in the repository; `.config.env.example` is the reference for preparing an installation. They are not duplicates: `.config.env.example` configures the Python pipeline, while `.env.example` configures the test MariaDB container that Docker Compose starts. Check `.config.env` permissions to restrict access to credentials.

## Execution

To run manually, from the configured virtual environment:

```bash
python pipeline.py
```

The process returns a non-zero exit code when any main stage fails, so systemd records the run result correctly instead of as a silent success.

## Automation with systemd

Scheduled execution is managed by two units, included in the repository under `systemd/` with example values (`TU_USUARIO`, `TU_DIRECTORIO`, `TU_RUTA_DE_VENV`) that each installation adjusts to its environment:

- **`inventario-core-dr.service`:** defines the user, working directory, and virtual-environment Python interpreter that starts `pipeline.py`. It is `Type=oneshot`: the service ends when the pipeline finishes.
- **`inventario-core-dr.timer`:** schedules the daily run at 02:00 (`OnCalendar=*-*-* 02:00:00`), with `Persistent=true` to recover a missed run if the server was off at that time.

Installation:

```bash
sudo cp systemd/inventario-core-dr.service /etc/systemd/system/
sudo cp systemd/inventario-core-dr.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now inventario-core-dr.timer
```

Verification:

```bash
systemctl list-timers inventario-core-dr.timer   # next run
systemctl status inventario-core-dr.service       # service status
sudo systemctl start inventario-core-dr.service   # manual run through systemd
journalctl -u inventario-core-dr.service -n 100   # latest records
```

The timer handles scheduling; the service runs the pipeline. Both files are part of the repository so the deployment configuration lives next to the code.

## Scope and considerations

This project was built to back up one specific Inventario Core database. Its functional checks follow the known rules and structure of that system.

It does not aim to be a generic backup tool for any MariaDB instance.

Its goal is to automate a verifiable recovery process, reduce manual intervention, and keep evidence of every run's result.

## Project status

Modular pipeline implemented and operational.

Automated execution under systemd is configured and tested. The flow covers backup generation, isolated restore, validations, transfer to local storage, retention policies, and result notification.
