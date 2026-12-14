# Inventario Core — IT Asset Management System

[Versión en español](README.es.md)

An internal application I built and operate in production to manage the technology inventory of a five-branch company: employees, assets, assignments, phone lines, email accounts, and custody document (responsiva) generation. Python and Streamlit for the interface, MariaDB as the relational database, and Docker Compose for deployment.

Current operation in numbers: **357 assets** under management, **265 assigned**, **259 custody documents** generated and reprintable by folio, a data model of **37 tables with 55 foreign keys**, an 18-stage numbered ETL pipeline, and ~9,900 lines of Python across both components (3,970 in the ETL and 5,925 in the interface). Two IT staff members use it daily.

![Reporting and metrics module](docs/images/dashboard-reporteria.png)

## The problem

The inventory lived in Excel files used as a makeshift database. Every employee hire or departure meant updating several sheets, protecting formulas, and keeping the same information duplicated across documents. Generating a custody document meant moving data between sheets, using macros to spell out amounts in words, and running Word mail merge.

Beyond the time, the process was fragile: capture errors, accidentally modified formulas, and files that stopped agreeing with each other.

## Origin and evolution

The first version was a local Python tool with SQLite, meant as personal automation. Once it proved it solved a real operations problem, it evolved out of necessity, not fashion:

- Streamlit web interface to operate from any branch.
- A formal relational model instead of loose sheets.
- Migration from SQLite to MariaDB for concurrent access by more than one user.
- Docker Compose to deploy the application and database repeatably.
- A numbered ETL to rebuild the database and load the initial information.
- Synchronization with the company ERP and automated custody document generation.

## Architecture

Two components over the same database, with separated responsibilities.

### ETL (`ETL/`)

A pipeline of scripts numbered 0 to 17, coordinated by `pipeline.py`, which stops at the first error rather than continuing with an incomplete load. Scripts 0–2 create the database, the 37 tables, and the catalogs; from 3 onward they load employees, phone lines, emails, inventory by asset type, assignments, historical custody records, and network devices, from the original Excel with pandas and openpyxl.

Employee information is checked against the ERP through a **read-only** SSH tunnel: the system queries, it never modifies the ERP.

### Web application (`Interfaz/`)

Nine Streamlit modules:

1. **Home** — overview and module access.
2. **VPS Synchronizer** — compares employees against the ERP with Unicode normalization (NFD) to match names across accents and capitalization; unlinks equipment from departed staff: the custody record moves to inactive status, the asset is released with its new status, and the reason is noted in the equipment history, without deleting records.
3. **Emails and Employees** — email accounts and their relationship to each employee.
4. **Catalog Manager** — branches, departments, positions, and other catalogs.
5. **Generate Custody Documents / Unlink Devices** — Word document from a template per asset type, with amounts spelled out in words (num2words).
6. **Custody Document Lookup** — history with folio, free search, and document reprinting.
7. **Phone Line Control** — plans, costs, and comparison between contract schemes.
8. **Equipment Inventory** — registrations, retirements, and assignments by asset type.
9. **Reporting and Metrics** — hardware fleet indicators, Plotly charts, Excel export, and publishing the email distribution list to Google Sheets (gspread).

### Deployment

Docker Compose with two services: MariaDB 10.6 and the Streamlit application. The database only listens on localhost, the application binds to internal private-network addresses, and operational access is only over a private VPN, with no internet exposure. Startup uses a healthcheck and `depends_on: service_healthy` so the application does not start before the database. Data persists in a Docker volume.

## Data model

37 InnoDB tables with 55 foreign keys. Normalized catalogs (branches, departments, positions, statuses, asset types), employees as the central entity, and inventory and custody records separated by asset type: cell phones, CPUs, laptops, monitors, and tablets, plus network devices. Each asset is identified by its unique identifier: IMEI for phones, serial number for equipment, phone number for lines.

One design decision: assets are separated from organizational positions. A device exists and is tracked independently of who holds it or how the internal structure changes; the assignment is a relationship with history, not a field glued to the asset.

The phone lines table also stores the plan comparison between two contract schemes (monthly cost, included data, and difference), so renewals are decided with numbers, not from memory.

## Custody documents and traceability

To generate a custody document, the operator selects an employee and an asset; the application builds the Word document from the asset-type template using data already in the database, with no re-typing.

Traceability rests on three mechanisms:

- **Custody history:** every assignment is recorded with its own folio, delivery date, employee, asset, and status. Reprinting regenerates the document from that historical record combined with current catalogs, so the folio and original assignment are preserved even if the asset changes hands later.
- **Employee history:** assignment movements and background per person.
- **IT comments:** service and follow-up notes consultable from the inventory and from the custody views.

![Custody document history and reprinting](docs/images/historial-responsivas.png)

## Employee synchronization

Hires and departures are not always reported to IT on time. The synchronizer compares the local database against the ERP and lets the operator provisionally register an employee to assign equipment, then reconcile the record when it appears in the source system. NFD normalization prevents duplicates from accents or capitalization in names.

## Technologies

| Technology | Use in the project |
|---|---|
| Python | Main language |
| Streamlit | Web interface |
| MariaDB | Relational database |
| SQLite | First stage of the project |
| Docker / Docker Compose | Deployment and orchestration |
| pandas / openpyxl | ETL and Excel reading |
| SQLAlchemy / MySQL Connector | Data access |
| docxtpl / num2words | Word custody documents and amounts in words |
| Plotly | Metrics and charts |
| Paramiko / sshtunnel | Read-only SSH tunnel to the ERP |
| gspread | Publishing to Google Sheets |

## Security and scope

This is an internal tool for a small IT team, not a public or multi-tenant service. Access only over a private VPN, database with no public exposure, and credentials through environment variables (see `.env.example` in each component). It does not include a complex roles-and-permissions scheme because the current scale does not justify it; coordination between the two operators covers concurrency.

Honest scope: database backup is currently manual and there are no automated tests yet; full backup and recovery automation is not part of what is implemented so far.

## Repository structure

```
Inventario_Core/
├── ETL/                    # Numbered pipeline 0–17 + configuration
│   ├── pipeline.py
│   ├── 1_crear_core.py     # Schema: 37 tables, 55 foreign keys
│   ├── 2_llenar_catalogos.py
│   └── env.example
├── Interfaz/               # Streamlit application (9 modules)
│   ├── app.py
│   ├── inventario.py
│   ├── responsivas.py
│   ├── sincronizador.py
│   ├── Plantillas/         # Word templates per asset type
│   ├── docker-compose.yml
│   └── .env.example
└── docs/images/            # Anonymized screenshots
```

Data in this repository is fictional: branches, employees, and identifiers in the screenshots are anonymized. The real system runs on production data that is not published.

---

Data model design, ETL and application development, ERP integration, and deployment: one person, in production, solving the problem in front of him.
