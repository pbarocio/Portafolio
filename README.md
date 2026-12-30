# Pablo Barocio | Engineering Portfolio

[Versión en español](README.es.md)

Infrastructure, automation, and internal systems in production. The four projects in this repository were born from real operations problems at a five-branch company; I built them and they still run daily. They are not exercises: they are tools with users, metrics, and consequences if they fail.

## Projects

### 1. [Inventario Core](Inventario_Core/) — IT Asset Management System

**Python · Streamlit · MariaDB · Docker Compose**

Internal application that replaced the Excel-based inventory: employees, 357 assets, assignments, phone lines, email accounts, and custody document generation with folio and history. A relational model of 37 tables and 55 foreign keys, an 18-stage ETL pipeline, read-only synchronization with the ERP, and ~9,900 lines of Python. 259 custody documents generated in production.

![Inventario Core reporting and metrics module](Inventario_Core/docs/images/dashboard-reporteria.png)

[English README](Inventario_Core/README.md) · [Español](Inventario_Core/README.es.md)

### 2. [Infrastructure Monitoring](Monitoreo_Infraestructura/) — WAN Link and Device Supervision

**Python · MikroTik RouterOS REST API · Prometheus · Grafana · Blackbox Exporter · Docker Compose**

Custom exporters that read the routing table of 5 routers every 15 seconds and distinguish active, standby, and down links, something ping cannot see. A state machine that detects state changes within seconds and alerts on a link only after 20 sustained minutes down, to avoid alert fatigue from intermittency; immediate site-down detection, and Telegram notifications. It runs on a VPS outside the infrastructure it supervises.

![WAN link dashboard: active and down state per branch](Monitoreo_Infraestructura/docs/images/dashboard-enlaces-wan.png)

[English README](Monitoreo_Infraestructura/README.md) · [Español](Monitoreo_Infraestructura/README.es.md)

### 3. [Router Backup](Respaldo_Routers_Python/) — Automated MikroTik Backups

**Python · Netmiko · Paramiko · SSH · SFTP · Docker Compose · systemd**

Backs up 5 routers in 35 seconds end to end, daily at 3:00 a.m.: a readable `.rsc` export and a binary `.backup` for restoration, downloaded over SFTP on the same SSH connection, with Telegram alerts and an ephemeral container.

[English README](Respaldo_Routers_Python/README.md) · [Español](Respaldo_Routers_Python/README.es.md)

### 4. [DR Inventario Core](DR_inventario_core/) — Database Backup with Integrity Validation

**Python · MariaDB · Docker Compose · systemd · rsync · Telegram**

A backup that has never been restored is just a file. A daily 02:00 pipeline that generates the dump, restores it into an ephemeral MariaDB container, verifies all 37 tables with `CHECK TABLE` plus a smoke query on the critical table, and only then copies it to the local server. If the local copy fails, nothing is purged; anything that does not look like a valid backup goes to quarantine. Seven-day retention on the VPS and 30 days on the local server, short Telegram alerts, and full detail in a rotating log.

[English README](DR_inventario_core/README.md) · [Español](DR_inventario_core/README.es.md)

**Operations and security:** [Incident response: critical vulnerability in MikroTik routers](respuesta-incidentes-en.md) — exposure verification, indicator checks across 6 devices, fleet update, and daily monitoring.

## Areas of work

| Area | Technologies and tools |
|---|---|
| Automation | Python, systemd, Telegram |
| Infrastructure | Linux, Docker, Docker Compose |
| Networks and security | MikroTik RouterOS, VLAN, ZeroTier, SSH/SFTP, vulnerability management |
| Monitoring | Prometheus, Grafana, Blackbox Exporter |
| Applications and data | Streamlit, MariaDB, SQLite, SQL, ETL with pandas |
| Integration | REST APIs, read-only ERP, Google Sheets |

## How I work

- **Problem first, tool second.** Every system exists because something hurt in operations.
- **Understand before automating.** If I cannot explain how it works, it does not go to production.
- **Design for real people.** Alerts that do not fatigue, records that answer who had what and since when.
- **Traceability.** States, histories, and folios to reconstruct what happened.
- **Honest scope.** The documentation also says what each system does not do yet.

## About this repository

Published data is fictional: branches, employees, and identifiers are anonymized, and sensitive information from the real environments is not part of these publications. What is real is the code, the architecture, and the operation metrics.

---

**Pablo Barocio** — Computer Engineer
[GitHub](https://github.com/pbarocio) · [LinkedIn](https://www.linkedin.com/in/pablo-alberto-barocio-909400327)
