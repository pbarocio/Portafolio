# Pablo Barocio | Portafolio de ingeniería

[English version](README.md)

Infraestructura, automatización y sistemas internos en producción. Los cuatro proyectos de este repositorio nacieron de problemas reales de operación en una empresa de cinco sucursales, los construí yo y siguen corriendo a diario. No son ejercicios: son herramientas con usuarios, métricas y consecuencias si fallan.

## Proyectos

### 1. [Inventario Core](Inventario_Core/) — Sistema de gestión de activos de TI

**Python · Streamlit · MariaDB · Docker Compose**

Aplicación interna que sustituyó el inventario en Excel: colaboradores, 357 activos, asignaciones, líneas telefónicas, correos y generación de responsivas con folio e historial. Modelo relacional de 37 tablas y 55 llaves foráneas, pipeline ETL de 18 etapas, sincronización de solo lectura con el ERP y ~9,900 líneas de Python. 259 responsivas generadas en producción.

![Módulo de reportería y métricas de Inventario Core](Inventario_Core/docs/images/dashboard-reporteria.png)

[README en español](Inventario_Core/README.es.md) · [English](Inventario_Core/README.md)

### 2. [Monitoreo de Infraestructura](Monitoreo_Infraestructura/) — Supervisión de enlaces WAN y dispositivos

**Python · MikroTik RouterOS REST API · Prometheus · Grafana · Blackbox Exporter · Docker Compose**

Exporters propios que leen la tabla de rutas de 5 routers cada 15 segundos y distinguen enlace activo, en espera y caído, algo que un ping no puede ver. Máquina de estados que detecta el cambio de estado en segundos y alerta el enlace solo tras 20 minutos sostenidos de caída, para no fatigar con intermitencias; detección inmediata de sitio caído y notificaciones por Telegram. Corre en un VPS externo a la infraestructura que supervisa.

![Dashboard de enlaces WAN: estado activo y caído por sucursal](Monitoreo_Infraestructura/docs/images/dashboard-enlaces-wan.png)

[README en español](Monitoreo_Infraestructura/README.es.md) · [English](Monitoreo_Infraestructura/README.md)

### 3. [Respaldo de Routers](Respaldo_Routers_Python/) — Respaldos automatizados MikroTik

**Python · Netmiko · Paramiko · SSH · SFTP · Docker Compose · systemd**

Respalda 5 routers en 35 segundos de punta a punta, diario a las 3:00 a. m.: exportación legible `.rsc` y respaldo binario `.backup` para restauración, descargados por SFTP sobre la misma conexión SSH, con alertas por Telegram y contenedor efímero.

[README en español](Respaldo_Routers_Python/README.es.md) · [English](Respaldo_Routers_Python/README.md)

### 4. [DR Inventario Core](DR_inventario_core/) — Respaldo de base de datos con validación de integridad

**Python · MariaDB · Docker Compose · systemd · rsync · Telegram**

Un respaldo que no se ha restaurado es solo un archivo. Pipeline diario a las 02:00 que genera el dump, lo restaura en un contenedor MariaDB efímero, verifica las 37 tablas con `CHECK TABLE` y una smoke query sobre la tabla crítica, y solo entonces lo copia al servidor local. Si la copia local falla, no purga nada; lo que no parece respaldo válido va a cuarentena. Retención de 7 días en el VPS y 30 en el servidor local, alertas cortas por Telegram y detalle en log rotativo.

[README en español](DR_inventario_core/README.md) · [English](DR_inventario_core/README.en.md)

**Operación y seguridad:** [Respuesta a incidentes: vulnerabilidad crítica en routers MikroTik](respuesta-incidentes-es.md) — verificación de exposición, búsqueda de indicadores en 6 equipos, actualización de la flota y vigilancia diaria.

## Áreas de trabajo

| Área | Tecnologías y herramientas |
|---|---|
| Automatización | Python, systemd, Telegram |
| Infraestructura | Linux, Docker, Docker Compose |
| Redes y seguridad | MikroTik RouterOS, VLAN, ZeroTier, SSH/SFTP, gestión de vulnerabilidades |
| Monitoreo | Prometheus, Grafana, Blackbox Exporter |
| Aplicaciones y datos | Streamlit, MariaDB, SQLite, SQL, ETL con pandas |
| Integración | APIs REST, ERP de solo lectura, Google Sheets |

## Cómo trabajo

- **Primero el problema, después la herramienta.** Cada sistema existe porque algo dolía en la operación.
- **Entender antes de automatizar.** Si no puedo explicar cómo funciona, no lo pongo en producción.
- **Diseñar para la gente real.** Alertas que no fatigan, registros que responden quién tenía qué y desde cuándo.
- **Trazabilidad.** Estados, historiales y folios para reconstruir lo que pasó.
- **Alcance honesto.** La documentación dice también lo que cada sistema no hace todavía.

## Sobre este repositorio

Los datos publicados son ficticios: sucursales, colaboradores e identificadores están anonimizados y la información sensible de los entornos reales no forma parte de las publicaciones. Lo que sí es real es el código, la arquitectura y las métricas de operación.

---

**Pablo Barocio** — Ingeniero en Computación
[GitHub](https://github.com/pbarocio) · [LinkedIn](https://www.linkedin.com/in/pablo-alberto-barocio-909400327)
