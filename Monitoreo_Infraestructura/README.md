# Infrastructure Monitoring

[Versión en español](README.es.md)

Network infrastructure monitoring system developed in Python and integrated with Prometheus, Blackbox Exporter and Grafana.

The project was born from an operational need: to eliminate the manual, repetitive review of the WAN links of different branches. Before implementing this solution, validation depended on logging into each MikroTik router individually through Winbox to check link status and verify that the backup mechanisms were working.

I developed a centralized monitoring service that periodically queries the routers, interprets the state of their routes, identifies connectivity changes and generates notifications via Telegram.

The solution also incorporates ICMP supervision for other infrastructure devices, centralizing connectivity and availability visibility in a single environment.

The system is deployed on a VPS outside the monitored infrastructure. This decision keeps an independent perspective: if a branch loses connectivity, the monitoring service keeps running from outside it.

## Objectives

- Continuously supervise the WAN links of multiple branches.
- Detect outages, recoveries and changes between primary and backup links.
- Tell an individual link outage apart from a complete loss of communication with a branch.
- Supervise the availability of infrastructure devices via ICMP.
- Generate Telegram notifications with information about detected events.
- Expose metrics for collection and visualization via Prometheus and Grafana.
- Keep a persistent record of the operating state to compare changes between monitoring cycles.
- Reduce manual reviews and make incidents easier to identify.

## Architecture

The solution integrates two complementary supervision mechanisms.

### 1. WAN link monitoring

A service developed in Python queries the MikroTik routers through their REST API.

The information obtained is processed to identify the state of the default routes and determine whether there are changes relative to the previous cycle.

The service manages the detected states, keeps operating information between cycles, generates notifications and exposes metrics for Prometheus.

![WAN link dashboard: active and down state per branch](docs/images/dashboard-enlaces-wan.png)

### 2. Infrastructure device monitoring

Blackbox Exporter runs ICMP probes against the devices defined in the Prometheus target files.

The configuration is organized by category to make the supervised devices easier to manage.

The categories included are:

| File | Supervised devices |
|---|---|
| `access_points.json` | Wireless access points |
| `antenas_p2p.json` | Point-to-point link antennas |
| `camaras.json` | IP cameras and NVR |
| `checadores.json` | Attendance-control devices |
| `switches.json` | Network switches |
| `telefonos_ip.json` | IP phones |

This separation makes it possible to identify devices by name, branch, manufacturer and device type.

## Components

| Component | Responsibility |
|---|---|
| Python / MikroTik Exporter | Queries the routers, processes routes, manages states and generates alerts. |
| RouterOS REST API | Provides structured information about the routers' routes. |
| Blackbox Exporter | Runs ICMP probes against the supervised devices. |
| Prometheus | Collects and stores the exporters' metrics. |
| Grafana | Lets you query and visualize the collected metrics. |
| Telegram Bot API | Notification channel for operating events. |
| Docker Compose | Defines and coordinates the services of the solution. |

## Monitoring flow

### WAN links

1. The Python service loads the topology and the configuration of the expected links.
2. It queries the MikroTik routers via REST API.
3. It processes the JSON responses and interprets the state of each route.
4. It compares the results with the persisted state from the previous cycle.
5. It identifies transitions and relevant events.
6. It updates the operating state and the metrics.
7. It sends Telegram notifications when appropriate.
8. Prometheus collects the metrics exposed by the service.

### Infrastructure devices

1. Prometheus loads the devices defined in the JSON target files.
2. The `file_sd_configs` mechanism lets devices be discovered without modifying the job definition for each addition.
3. Prometheus asks Blackbox Exporter for an ICMP probe for each device.
4. Blackbox runs the connectivity test and returns the corresponding metrics.
5. Prometheus stores the results for querying and visualization in Grafana.

## Engineering decisions

### REST API instead of SSH

The first implementation used SSH connections to query the routers. During testing I observed that repeatedly establishing sessions meant longer response times and more processing load on the devices.

I later migrated the query mechanism to the RouterOS REST API.

This alternative made it possible to work directly with JSON responses, simplifying the processing of the information and reducing the need to establish SSH sessions for each monitoring cycle.

Queries are made against the routes with destination `0.0.0.0/0`, the default routes used to identify the WAN links.

### Interpreting the routing table instead of relying on ping alone

A successful ping does not necessarily identify which link the router is using, nor whether the failover mechanism is active.

For that reason, the monitor queries the routing table and uses the status indicators provided by RouterOS.

In the implemented configuration the following states are interpreted:

| Indicator | Interpretation |
|---|---|
| `As` | Active static route. |
| `s` | Static route on standby. |
| `Is` | Inactive static route. |
| `X` | Administratively disabled route. |

This interpretation was validated against the route configuration of the infrastructure where the system was implemented.

It is not presented as a universal interpretation for any RouterOS topology. The documented behavior corresponds to the route and failover scheme used during the implementation.

The router already checks the gateway with `check-gateway`, so reading the table is reading the router's own verdict instead of duplicating the check from outside. Even ping with a source interface is not reliable: the backup link shows no internet output because its route is not active until the primary fails, so ping cannot tell a dead link apart from one on standby. Each route's distance marks the failover priority.

### Topology as the central reference

The `topology.json` file defines the routers and the expected links at each branch.

This information works as the central reference for interpreting query results and recognizing the links that must be supervised.

The `Estado_Actual.json` file serves a different purpose: it keeps the operating state detected during execution.

Separating the topology definition from the observed state keeps a stable reference and records how events evolve.

It is the same desired-state vs. actual-state model Ansible uses: I define which links each branch should have and the script reports the actual state; the difference between the two is the monitoring.

### Telling a link outage apart from a branch outage

A branch can lose one of its WAN links and keep operating through another available link.

For that reason, the system distinguishes between:

- **Link outage:** the router keeps responding, but a WAN route is inactive.
- **Branch outage:** the router stops responding to the monitor's queries.

This separation avoids automatically interpreting the loss of a link as a complete interruption of the branch.

### Monitoring from an external VPS

The service is deployed outside the monitored infrastructure.

This lets the supervision point keep connectivity independent of the branches. If a site loses communication, the external service can detect the lack of response and generate the corresponding notification.

## State management and notifications

The Python service runs continuous monitoring cycles, pausing 15 seconds between cycles.

The state of each link is compared with its previous record to identify events such as:

- A link going down.
- A link recovering.
- A change from the primary link to the backup.
- A return from the backup to the primary link.
- Administrative disabling.
- Enabling of a link.

### Notification threshold

Not every outage immediately generates a link-down alert.

The system keeps the timestamp of the first detection and calculates the elapsed time over the following cycles.

When an outage reaches 20 minutes, a sustained-incident notification is generated, provided that alert has not already been sent for that event.

Recoveries also generate notifications, even when the interruption was brief. This keeps visibility over intermittency without generating a sustained-outage alert for every transient event.

### State persistence

The `Estado_Actual.json` file keeps operating information such as:

- Current state of each link.
- Timestamp associated with an outage.
- Last observation record.
- Notification state.
- Availability of the branches.

This persistence makes it possible to compare execution cycles and keep the context of events between iterations.

## Metrics

The Python service exposes metrics via `prometheus_client`.

Its own metrics include:

| Metric | Description |
|---|---|
| `mikrotik_link_status` | State of each WAN link: up or down. |
| `monitoreo_ejecuciones_total` | Number of monitoring cycles completed. |

The `mikrotik_link_status` metric uses the `branch`, `link` and `gateway` labels to identify the corresponding link.

Blackbox Exporter provides the metrics from the ICMP probes, including the availability result of each device.

## Project structure

```text
Monitoreo_Infraestructura/
├── docker-compose.yml
├── docs/
│   └── images/
│       └── dashboard-enlaces-wan.png
├── blackbox/
│   └── blackbox.yml
├── grafana/
│   └── dashboards/
├── prometheus/
│   ├── prometheus.yml
│   └── targets/
│       └── examples/
│           ├── access_points.example.json
│           ├── antenas_p2p.example.json
│           ├── camaras.example.json
│           ├── checadores.example.json
│           ├── switches.example.json
│           └── telefonos_ip.example.json
└── mikrotik_exporter/
    ├── .env.example
    ├── Dockerfile
    ├── requirements.txt
    ├── main.py
    ├── config.py
    ├── api_client.py
    ├── parser.py
    ├── topology.py
    ├── state_manager.py
    ├── file_utils.py
    ├── logger.py
    ├── alert_manager.py
    ├── exporter.py
    └── topology.example.json
```

The example files contain fictitious values and serve as a reference for adapting the configuration to another environment.

## Deployment

### Requirements

- Docker Engine.
- Docker Compose.
- MikroTik routers with RouterOS and REST API enabled.
- A query user with the necessary permissions.
- Network access from the monitoring server to the routers and supervised devices.
- Credentials for a Telegram bot for notifications.

### Configuration

1. Clone the repository.
2. Create the environment-variables file from `.env.example`.
3. Configure the credentials for access to the routers and Telegram.
4. Define the topology using `topology.example.json`, saving it as `topology.json`.
5. Configure the supervised devices using the example files in `prometheus/targets/examples/`.
6. Place the active JSON configuration files directly in `prometheus/targets/`.
7. Adapt the Docker Compose and Blackbox Exporter network parameters to the deployment environment.

### Environment variables

| Variable | Description |
|---|---|
| `API_PORT` | Port of the MikroTik routers' REST API. |
| `API_USER` | RouterOS query user. |
| `API_PASSWORD` | Password of the query user. |
| `TOPOLOGY_FILE` | Path of the topology file. |
| `LOG_DIR` | Directory for the service logs. |
| `TELEGRAM_TOKEN` | Token of the Telegram bot. |
| `TELEGRAM_CHAT_ID` | Identifier of the notification chat. |

### Starting the services

```bash
docker compose up -d --build
```

### Services and ports

| Service | Port |
|---|---|
| MikroTik Exporter | 8000 |
| Blackbox Exporter | 9115 |
| Prometheus | 9090 |
| Grafana | 3000 |

The ports correspond to the reference deployment configuration and can be adapted to the conditions of each environment.

## Scope and considerations

- The interpretation of route states is validated for the failover configuration used in the implementation environment.
- Behavior under load-balancing schemes is not part of the validated scope.
- The system supervises and reports events; it does not modify router configuration or run corrective actions on them.
- The availability of the metrics depends on connectivity between the monitoring server and the supervised devices.
- The execution and collection intervals are configurable in the corresponding components.
- Device configuration via ICMP lets you check their network availability, but it is not functional supervision of each device's internal services.

## Technologies used

- Python
- RouterOS REST API
- Docker Compose
- Prometheus
- Blackbox Exporter
- Grafana
- Telegram Bot API
- ICMP
- JSON

## Project context

This system was developed to solve a real operational need for multi-branch infrastructure supervision.

Its design evolved from testing with SSH connections, queries via REST API, validation of route states and adjustments to the detection and notification logic.

The implementation prioritizes operating visibility, identification of relevant events and reduction of repetitive manual reviews.
