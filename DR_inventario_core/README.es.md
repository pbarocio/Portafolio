# DR_inventario_core

## Pipeline automatizado de respaldo y recuperación de MariaDB

Sistema de respaldo automatizado para la base de datos de Inventario Core, desarrollado en Python. Genera respaldos desde una instancia MariaDB contenerizada, comprueba que puedan restaurarse en un entorno aislado y posteriormente los transfiere a un servidor de almacenamiento local.

Un respaldo que no se ha restaurado es solo un archivo. Este sistema no considera válido un respaldo únicamente porque se generó: debe poder restaurarse y superar las comprobaciones definidas antes de distribuirse. Si algo falla, avisa por Telegram en qué etapa falló y el detalle queda en el log.

## Números

- **37 tablas** como umbral mínimo esperado; se ejecuta `CHECK TABLE` sobre todas las tablas recuperadas.
- **02:00** — corrida diaria desatendida con systemd, sin intervención manual.
- **7 días** de retención en el VPS, **30 días** en el servidor local.
- **1 smoke query** sobre la tabla crítica del negocio: total de registros, identificadores únicos y vacíos.

## Arquitectura

El proyecto está dividido en módulos independientes, coordinados por un orquestador central. Cada módulo ejecuta una tarea específica; el orquestador conserva el control del flujo, las etapas y el tratamiento general de los errores.

| Módulo | Responsabilidad |
|---|---|
| `pipeline.py` | Coordina las etapas, registra la ejecución y centraliza el manejo de errores y notificaciones. |
| `config.py` | Carga y valida las variables de configuración desde `.config.env`. |
| `get_dump.py` | Genera el respaldo mediante `mariadb-dump` y lo comprime con gzip. |
| `dr_runner.py` | Restaura el respaldo en un contenedor MariaDB de prueba y ejecuta las validaciones. |
| `ship_to_local.py` | Transfiere el respaldo validado al almacenamiento local mediante rsync. |
| `prune_backups.py` | Aplica políticas de retención y administra archivos en cuarentena. |
| `notifier.py` | Envía notificaciones de ejecución y fallos mediante Telegram. |
| `exceptions_handler.py` | Centraliza el formato de los errores para facilitar su diagnóstico. |

## Flujo de ejecución

### 1. Generación del respaldo

- Ejecuta `mariadb-dump` desde el contenedor de producción, con `--single-transaction`, `--routines` y `--triggers`.
- Comprime la salida mediante gzip, utilizando una tubería entre procesos.
- Genera inicialmente un archivo temporal con extensión `.part`.
- Publica el archivo definitivo únicamente cuando la generación y compresión terminan correctamente.

El uso del archivo temporal evita presentar una generación incompleta como un respaldo válido.

### 2. Restauración y validación

Antes de transferir el respaldo, se comprueba su capacidad de recuperación en un entorno MariaDB aislado:

- Levantar el contenedor de pruebas.
- Esperar a que MariaDB acepte conexiones.
- Crear la base de datos de prueba.
- Restaurar el respaldo mediante un pipeline de descompresión e importación, sin generar un archivo SQL intermedio.
- Comprobar el número de tablas, utilizando 37 como umbral mínimo esperado.
- Ejecutar `CHECK TABLE` sobre las tablas recuperadas.
- Ejecutar una consulta de validación funcional sobre `responsivas_celulares`, comprobando registros, identificadores IMEI únicos y valores vacíos.

Al finalizar, el entorno de pruebas se desmonta, tanto si la validación termina correctamente como si ocurre un error. La validación detecta problemas de restauración e inconsistencias estructurales y funcionales; no pretende sustituir una auditoría exhaustiva de todas las reglas de negocio.

### 3. Transferencia al almacenamiento local

Solamente después de superar la validación se transfiere el respaldo al servidor local, mediante rsync.

El destino es un recurso compartido CIFS/SMB con automount: el montaje se activa al utilizarse, así que el pipeline toca el directorio para despertarlo antes de comprobar el punto de montaje. Si el servidor local no responde o la transferencia falla, el pipeline registra el error y detiene las etapas posteriores. En particular, no se purga nada.

### 4. Retención y cuarentena

Una vez completada la transferencia, se ejecuta la depuración de respaldos en ambos destinos, con retención independiente: 7 días en el VPS y 30 días en el servidor local.

- Identificación de archivos mediante un patrón de nombres y marcas de tiempo.
- Eliminación de respaldos que exceden el periodo de retención.
- Separación de archivos con nombres o fechas inválidas en una carpeta de cuarentena, para su revisión, en lugar de eliminarlos automáticamente. Un archivo con hora extraña, por ejemplo por fallo del reloj del sistema, va a cuarentena, no se descarta.

Si la transferencia no se completa, la depuración no se ejecuta.

### 5. Notificaciones y registro

- **Logging:** registra eventos, etapas, advertencias y detalle de errores mediante un manejador rotativo de archivos (200 MB por archivo, 3 históricos).
- **Telegram:** envía notificaciones breves de éxito o fallo, identificando la etapa correspondiente. El detalle técnico vive en el log, no en el chat, para no generar fatiga de alertas.

Las notificaciones son de tipo *best-effort*: un problema de comunicación con Telegram no interrumpe el proceso principal de respaldo.

## Decisiones de diseño

**La integridad es compuerta, no reporte.** La generación de un archivo no garantiza su capacidad de recuperación. Por eso el respaldo debe restaurarse y superar las comprobaciones antes de considerarse apto para su distribución. Copiar basura a dos lugares no es respaldo, es basura duplicada.

**Separación de responsabilidades.** Cada módulo ejecuta una tarea específica. El orquestador conserva el control del flujo, las etapas y el tratamiento general de los errores. Los brazos ejecutan, el cerebro decide.

**Archivos temporales durante la generación.** El respaldo no recibe su nombre definitivo hasta que la generación y compresión concluyen correctamente.

**No purgar ante una transferencia fallida.** Si no se confirma la copia al almacenamiento local, se conserva el conjunto de respaldos existente y al día siguiente se copia todo de nuevo. Nunca se borra un respaldo sin copia local confirmada.

**Cuarentena antes que eliminación.** Los archivos que no cumplen el patrón esperado se apartan para revisión, evitando decisiones destructivas ante información inconsistente.

**Configuración externa.** Las rutas, credenciales y periodos de retención se administran mediante variables de entorno. La configuración se valida al inicio: si falta una variable obligatoria, el proceso no arranca a medias.

**Errores por etapa.** Cada fallo dice dónde ocurrió; los warnings se acumulan en el log sin abortar la corrida.

## Configuración

El proyecto utiliza un archivo `.config.env` ubicado junto a los módulos de configuración.

Variables obligatorias:

| Variable | Descripción |
|---|---|
| `CONTAINER_NAME` | Contenedor MariaDB de producción. |
| `DB_USER` | Usuario de la base de datos. |
| `DB_PASSWORD` | Contraseña del usuario de la base de datos. |
| `MARIADB_ROOT_PASSWORD` | Contraseña de administración de MariaDB. |
| `DB_NAME` | Nombre de la base de datos. |
| `BACKUP_DIR` | Directorio local de generación de respaldos. |
| `RETENTION_DAYS` | Días de retención en el VPS. |
| `MOUNT_POINT` | Punto de montaje del almacenamiento local. |
| `LOG_DIR` | Directorio de registros. |
| `REMOTE_BACKUP_DIR` | Directorio de respaldos en el servidor local. |
| `REMOTE_RETENTION_DAYS` | Días de retención en el servidor local. |

Variables opcionales:

- `TELEGRAM_TOKEN`
- `TELEGRAM_CHAT_ID`

Las credenciales y tokens no deben incluirse en el repositorio.

## Requisitos técnicos

- Linux.
- Python 3.
- Docker y Docker Compose.
- MariaDB y `mariadb-dump`.
- gzip.
- rsync.
- python-dotenv.
- pyTelegramBotAPI, para las notificaciones.
- Un destino de almacenamiento accesible desde el servidor donde se ejecuta el pipeline.

## Estructura del repositorio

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

El archivo `.config.env` contiene la configuración real del entorno y no se incluye en el repositorio; `.config.env.example` sirve como referencia para preparar una instalación. No es duplicado: `.config.env.example` es la configuración del pipeline Python y `.env.example` es la del contenedor MariaDB de prueba que levanta Docker Compose. Verificar los permisos de `.config.env` para restringir el acceso a las credenciales.

## Ejecución

Para ejecutar manualmente, desde el entorno virtual configurado:

```bash
python pipeline.py
```

El proceso devuelve un código de salida distinto de cero cuando alguna etapa principal falla, permitiendo que systemd registre correctamente el resultado de la ejecución y no como éxito silencioso.

## Automatización con systemd

La ejecución programada se administra mediante dos unidades, incluidas en el repositorio en la carpeta `systemd/` con valores de ejemplo (`TU_USUARIO`, `TU_DIRECTORIO`, `TU_RUTA_DE_VENV`) que cada instalación ajusta a su entorno:

- **`inventario-core-dr.service`:** define usuario, directorio de trabajo e intérprete de Python del entorno virtual que inicia `pipeline.py`. Es `Type=oneshot`: el servicio termina cuando finaliza el pipeline.
- **`inventario-core-dr.timer`:** programa la ejecución diaria a las 02:00 (`OnCalendar=*-*-* 02:00:00`), con `Persistent=true` para recuperar una ejecución omitida si el servidor estuvo apagado a esa hora.

Instalación:

```bash
sudo cp systemd/inventario-core-dr.service /etc/systemd/system/
sudo cp systemd/inventario-core-dr.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now inventario-core-dr.timer
```

Verificación:

```bash
systemctl list-timers inventario-core-dr.timer   # próxima ejecución
systemctl status inventario-core-dr.service       # estado del servicio
sudo systemctl start inventario-core-dr.service   # corrida manual vía systemd
journalctl -u inventario-core-dr.service -n 100   # últimos registros
```

El temporizador se encarga de la programación; el servicio ejecuta el pipeline. Ambos archivos forman parte del repositorio para conservar la configuración de despliegue junto con el código.

## Alcance y consideraciones

Este proyecto fue desarrollado para respaldar una base de datos específica de Inventario Core. Las comprobaciones funcionales responden a las reglas y estructura conocidas de ese sistema.

No pretende ser una herramienta genérica de respaldo para cualquier instancia MariaDB.

Su objetivo es automatizar un proceso de recuperación verificable, reducir la intervención manual y conservar evidencia de los resultados de cada ejecución.

## Estado del proyecto

Pipeline modular implementado y operativo.

La ejecución automatizada mediante systemd está configurada y probada. El flujo contempla generación del respaldo, restauración en un entorno aislado, validaciones, transferencia al almacenamiento local, aplicación de políticas de retención y notificación del resultado.
