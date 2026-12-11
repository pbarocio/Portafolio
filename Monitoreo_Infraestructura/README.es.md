# Monitoreo de Infraestructura

[English version](README.md)

Sistema de monitoreo de infraestructura de red desarrollado en Python e integrado con Prometheus, Blackbox Exporter y Grafana.

El proyecto nació de una necesidad operativa: eliminar la revisión manual y repetitiva de los enlaces WAN de diferentes sucursales. Antes de implementar esta solución, la validación dependía de ingresar individualmente a cada router MikroTik mediante Winbox para comprobar el estado de los enlaces y verificar que los mecanismos de respaldo estuvieran funcionando.

Desarrollé un servicio de monitoreo centralizado que consulta periódicamente los routers, interpreta el estado de sus rutas, identifica cambios en la conectividad y genera notificaciones mediante Telegram.

La solución también incorpora supervisión ICMP para otros dispositivos de infraestructura, permitiendo centralizar la visibilidad de conectividad y disponibilidad desde un único entorno.

El sistema se encuentra desplegado en un VPS externo a la infraestructura monitoreada. Esta decisión permite mantener una perspectiva independiente: si una sucursal pierde conectividad, el servicio de monitoreo continúa operando desde fuera de ella.

## Objetivos

- Supervisar continuamente los enlaces WAN de múltiples sucursales.
- Detectar caídas, recuperaciones y cambios entre enlaces principales y de respaldo.
- Diferenciar la caída de un enlace individual de la pérdida completa de comunicación con una sucursal.
- Supervisar la disponibilidad de dispositivos de infraestructura mediante ICMP.
- Generar notificaciones mediante Telegram con información sobre los eventos detectados.
- Exponer métricas para su recolección y visualización mediante Prometheus y Grafana.
- Mantener un registro persistente del estado operativo para comparar los cambios entre ciclos de monitoreo.
- Reducir las revisiones manuales y facilitar la identificación de incidencias.

## Arquitectura

La solución integra dos mecanismos complementarios de supervisión.

### 1. Monitoreo de enlaces WAN

Un servicio desarrollado en Python consulta los routers MikroTik mediante su API REST.

La información obtenida se procesa para identificar el estado de las rutas por defecto y determinar si existen cambios respecto al ciclo anterior.

El servicio administra los estados detectados, conserva información operativa entre ciclos, genera notificaciones y expone métricas para Prometheus.

![Dashboard de enlaces WAN: estado activo y caído por sucursal](docs/images/dashboard-enlaces-wan.png)

### 2. Monitoreo de dispositivos de infraestructura

Blackbox Exporter realiza sondas ICMP sobre los dispositivos definidos en los archivos de targets de Prometheus.

La configuración está organizada por categorías para facilitar la administración de los dispositivos supervisados.

Las categorías incluidas son:

| Archivo | Dispositivos supervisados |
|---|---|
| `access_points.json` | Puntos de acceso inalámbricos |
| `antenas_p2p.json` | Antenas de enlaces punto a punto |
| `camaras.json` | Cámaras IP y NVR |
| `checadores.json` | Dispositivos de control de asistencia |
| `switches.json` | Switches de red |
| `telefonos_ip.json` | Teléfonos IP |

Esta separación permite identificar los dispositivos por nombre, sucursal, fabricante y tipo de equipo.

## Componentes

| Componente | Responsabilidad |
|---|---|
| Python / MikroTik Exporter | Consulta los routers, procesa las rutas, administra estados y genera alertas. |
| RouterOS API REST | Proporciona información estructurada sobre las rutas de los routers. |
| Blackbox Exporter | Ejecuta sondas ICMP sobre los dispositivos supervisados. |
| Prometheus | Recolecta y almacena las métricas de los exporters. |
| Grafana | Permite consultar y visualizar las métricas recolectadas. |
| Telegram Bot API | Canal de notificación de eventos operativos. |
| Docker Compose | Define y coordina los servicios de la solución. |

## Flujo de monitoreo

### Enlaces WAN

1. El servicio Python carga la topología y la configuración de los enlaces esperados.
2. Consulta los routers MikroTik mediante API REST.
3. Procesa las respuestas JSON e interpreta el estado de cada ruta.
4. Compara los resultados con el estado persistido del ciclo anterior.
5. Identifica transiciones y eventos relevantes.
6. Actualiza el estado operativo y las métricas.
7. Envía notificaciones a Telegram cuando corresponde.
8. Prometheus recolecta las métricas expuestas por el servicio.

### Dispositivos de infraestructura

1. Prometheus carga los dispositivos definidos en los archivos JSON de targets.
2. El mecanismo `file_sd_configs` permite descubrir los dispositivos sin modificar la definición del job por cada incorporación.
3. Prometheus solicita a Blackbox Exporter una sonda ICMP para cada dispositivo.
4. Blackbox ejecuta la prueba de conectividad y devuelve las métricas correspondientes.
5. Prometheus almacena los resultados para su consulta y visualización en Grafana.

## Decisiones de ingeniería

### API REST en lugar de SSH

La primera implementación utilizaba conexiones SSH para consultar los routers. Durante las pruebas observé que establecer sesiones repetidamente implicaba mayor tiempo de respuesta y carga de procesamiento en los equipos.

Posteriormente migré el mecanismo de consulta a la API REST de RouterOS.

Esta alternativa permitió trabajar directamente con respuestas JSON, simplificando el procesamiento de la información y reduciendo la necesidad de establecer sesiones SSH para cada ciclo de monitoreo.

Las consultas se realizan sobre las rutas con destino `0.0.0.0/0`, correspondientes a las rutas por defecto utilizadas para identificar los enlaces WAN.

### Interpretación de la tabla de rutas en lugar de utilizar únicamente Ping

Un resultado positivo de Ping no necesariamente permite identificar qué enlace está siendo utilizado por el router ni si el mecanismo de failover se encuentra activo.

Por esta razón, el monitor consulta la tabla de rutas y utiliza los indicadores de estado proporcionados por RouterOS.

En la configuración implementada se interpretan los siguientes estados:

| Indicador | Interpretación |
|---|---|
| `As` | Ruta estática activa. |
| `s` | Ruta estática en espera. |
| `Is` | Ruta estática inactiva. |
| `X` | Ruta deshabilitada administrativamente. |

Esta interpretación fue validada con la configuración de rutas de la infraestructura donde se implementó el sistema.

No se considera una interpretación universal para cualquier topología de RouterOS. El comportamiento documentado corresponde al esquema de rutas y failover utilizado durante la implementación.

El router ya verifica el gateway con `check-gateway`, así que consultar la tabla es leer el veredicto del propio router en lugar de duplicar el chequeo desde fuera. Ni el ping con interfaz de origen es fiable: el enlace de respaldo no muestra salida a internet porque su ruta no está activa hasta que falla el principal, así que el ping no distingue un enlace muerto de uno en standby. La distancia de cada ruta marca la prioridad del failover.

### Topología como referencia central

El archivo `topology.json` define los routers y los enlaces esperados en cada sucursal.

Esta información funciona como referencia central para interpretar los resultados de las consultas y reconocer los enlaces que deben supervisarse.

El archivo `Estado_Actual.json` cumple una función diferente: conserva el estado operativo detectado durante la ejecución.

Separar la definición de la topología del estado observado permite mantener una referencia estable y registrar la evolución de los eventos.

Es el mismo modelo de estado deseado contra estado actual que usa Ansible: yo defino qué enlaces debe tener cada sucursal y el script reporta el estado real; la diferencia entre ambos es el monitoreo.

### Diferenciación entre caída de enlace y caída de sucursal

Una sucursal puede perder uno de sus enlaces WAN y continuar operando mediante otro enlace disponible.

Por ello, el sistema distingue entre:

- **Caída de enlace:** el router continúa respondiendo, pero una ruta WAN se encuentra inactiva.
- **Caída de sucursal:** el router deja de responder a las consultas del monitor.

Esta separación evita interpretar automáticamente la pérdida de un enlace como una interrupción completa de la sucursal.

### Monitoreo desde un VPS externo

El servicio se encuentra desplegado fuera de la infraestructura monitoreada.

Esto permite que el punto de supervisión conserve conectividad independiente de las sucursales. Si un sitio pierde comunicación, el servicio externo puede detectar la falta de respuesta y generar la notificación correspondiente.

## Gestión de estados y notificaciones

El servicio Python ejecuta ciclos continuos de monitoreo, realizando una pausa de 15 segundos entre ciclos.

El estado de cada enlace se compara con su registro anterior para identificar eventos como:

- Caída de un enlace.
- Recuperación de un enlace.
- Cambio del enlace principal al respaldo.
- Regreso del respaldo al enlace principal.
- Deshabilitación administrativa.
- Habilitación de un enlace.

### Umbral de notificación

No todas las caídas generan inmediatamente una alerta de enlace caído.

El sistema conserva el timestamp de la primera detección y calcula el tiempo transcurrido durante los siguientes ciclos.

Cuando una caída alcanza los 20 minutos, se genera una notificación de incidencia sostenida, siempre que no se haya enviado previamente esa alerta para el evento.

Las recuperaciones también generan notificaciones, incluso cuando la interrupción fue breve. Esto permite conservar visibilidad sobre las intermitencias sin generar una alerta de caída sostenida por cada evento transitorio.

### Persistencia del estado

El archivo `Estado_Actual.json` conserva información operativa como:

- Estado actual de cada enlace.
- Timestamp asociado a una caída.
- Último registro de observación.
- Estado de las notificaciones.
- Disponibilidad de las sucursales.

Esta persistencia permite comparar los ciclos de ejecución y conservar el contexto de los eventos entre iteraciones.

## Métricas

El servicio Python expone métricas mediante `prometheus_client`.

Entre las métricas propias se encuentran:

| Métrica | Descripción |
|---|---|
| `mikrotik_link_status` | Estado de cada enlace WAN: activo o inactivo. |
| `monitoreo_ejecuciones_total` | Cantidad de ciclos de monitoreo completados. |

La métrica `mikrotik_link_status` utiliza las etiquetas `branch`, `link` y `gateway` para identificar el enlace correspondiente.

Blackbox Exporter proporciona las métricas de las sondas ICMP, incluyendo el resultado de disponibilidad de cada dispositivo.

## Estructura del proyecto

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

Los archivos de ejemplo contienen valores ficticios y sirven como referencia para adaptar la configuración a otro entorno.

## Despliegue

### Requisitos

- Docker Engine.
- Docker Compose.
- Routers MikroTik con RouterOS y API REST habilitada.
- Usuario de consulta con los permisos necesarios.
- Acceso de red desde el servidor de monitoreo hacia los routers y dispositivos supervisados.
- Credenciales de un bot de Telegram para las notificaciones.

### Configuración

1. Clonar el repositorio.
2. Crear el archivo de variables de entorno a partir de `.env.example`.
3. Configurar las credenciales de acceso a los routers y Telegram.
4. Definir la topología mediante `topology.example.json`, guardándola como `topology.json`.
5. Configurar los dispositivos supervisados utilizando los archivos de ejemplo de `prometheus/targets/examples/`.
6. Colocar los archivos JSON de configuración activos directamente en `prometheus/targets/`.
7. Adaptar los parámetros de red de Docker Compose y Blackbox Exporter al entorno de despliegue.

### Variables de entorno

| Variable | Descripción |
|---|---|
| `API_PORT` | Puerto de la API REST de los routers MikroTik. |
| `API_USER` | Usuario de consulta de RouterOS. |
| `API_PASSWORD` | Contraseña del usuario de consulta. |
| `TOPOLOGY_FILE` | Ruta del archivo de topología. |
| `LOG_DIR` | Directorio de registros del servicio. |
| `TELEGRAM_TOKEN` | Token del bot de Telegram. |
| `TELEGRAM_CHAT_ID` | Identificador del chat de notificaciones. |

### Iniciar los servicios

```bash
docker compose up -d --build
```

### Servicios y puertos

| Servicio | Puerto |
|---|---|
| MikroTik Exporter | 8000 |
| Blackbox Exporter | 9115 |
| Prometheus | 9090 |
| Grafana | 3000 |

Los puertos corresponden a la configuración del despliegue de referencia y pueden adaptarse a las condiciones de cada entorno.

## Alcance y consideraciones

- La interpretación de los estados de rutas está validada para la configuración de failover utilizada en el entorno de implementación.
- El comportamiento bajo esquemas de balanceo de carga no forma parte del alcance validado.
- El sistema supervisa y reporta eventos; no modifica la configuración de los routers ni ejecuta acciones correctivas sobre ellos.
- La disponibilidad de las métricas depende de la conectividad entre el servidor de monitoreo y los dispositivos supervisados.
- Los intervalos de ejecución y recolección son configurables en los componentes correspondientes.
- La configuración de dispositivos mediante ICMP permite comprobar su disponibilidad de red, pero no constituye una supervisión funcional de los servicios internos de cada dispositivo.

## Tecnologías utilizadas

- Python
- RouterOS API REST
- Docker Compose
- Prometheus
- Blackbox Exporter
- Grafana
- Telegram Bot API
- ICMP
- JSON

## Contexto del proyecto

Este sistema fue desarrollado para resolver una necesidad operativa real de supervisión de infraestructura multisucursal.

Su diseño evolucionó a partir de pruebas con conexiones SSH, consultas mediante API REST, validación de estados de rutas y ajustes en la lógica de detección y notificación.

La implementación prioriza la visibilidad operativa, la identificación de eventos relevantes y la reducción de revisiones manuales repetitivas.
