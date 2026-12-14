# Inventario Core — Sistema de gestión de activos de TI

[English version](README.md)

Aplicación interna que construí y opero en producción para administrar el inventario tecnológico de una empresa de cinco sucursales: colaboradores, activos, asignaciones, líneas telefónicas, cuentas de correo y generación de responsivas. Python y Streamlit en la interfaz, MariaDB como base de datos relacional y Docker Compose para el despliegue.

Números de la operación actual: **357 activos** administrados, **265 asignados**, **259 documentos de responsiva** generados y reimprimibles por folio, modelo de datos de **37 tablas con 55 llaves foráneas**, pipeline ETL de 18 etapas numeradas y ~9,900 líneas de Python entre ambos componentes (3,970 del ETL y 5,925 de la interfaz). Lo usan a diario dos personas del área de TI.

![Módulo de reportería y métricas](docs/images/dashboard-reporteria.png)

## El problema

El inventario vivía en archivos Excel usados como base de datos rudimentaria. Cada alta o baja de personal obligaba a actualizar varias hojas, cuidar fórmulas y mantener la misma información repetida en documentos distintos. Generar una responsiva implicaba trasladar datos entre hojas, usar macros para convertir cantidades a letra y combinar correspondencia en Word.

Además del tiempo, el proceso era frágil: errores de captura, fórmulas modificadas sin querer y archivos que dejaban de coincidir entre sí.

## Origen y evolución

La primera versión fue una herramienta local en Python con SQLite, pensada como automatización personal. Al ver que resolvía un problema real de operación, evolucionó por necesidad, no por moda:

- Interfaz web con Streamlit para operar desde cualquier sucursal.
- Modelo relacional formal en lugar de hojas sueltas.
- Migración de SQLite a MariaDB para acceso concurrente de más de un usuario.
- Docker Compose para desplegar aplicación y base de datos de forma repetible.
- ETL numerado para reconstruir la base y cargar la información inicial.
- Sincronización con el ERP de la empresa y generación automatizada de responsivas.

## Arquitectura

Dos componentes sobre la misma base de datos, con responsabilidades separadas.

### ETL (`ETL/`)

Pipeline de scripts numerados del 0 al 17, coordinados por `pipeline.py`, que se detiene al primer error para no continuar con una carga incompleta. Los scripts 0–2 crean la base, las 37 tablas y los catálogos; del 3 en adelante cargan colaboradores, líneas, correos, inventario por tipo de activo, asignaciones, responsivas históricas y dispositivos de red, desde el Excel original con pandas y openpyxl.

La información de colaboradores se contrasta contra el ERP por un túnel SSH en **solo lectura**: el sistema consulta, nunca modifica el ERP.

### Aplicación web (`Interfaz/`)

Nueve módulos en Streamlit:

1. **Inicio** — panorama y acceso a los módulos.
2. **Sincronizador VPS** — compara colaboradores contra el ERP con normalización Unicode (NFD) para homologar nombres con acentos y mayúsculas; desvincula equipos de personal dado de baja: la responsiva pasa a estatus inactivo, el activo se libera con su nuevo estatus y el motivo queda anotado en el historial del equipo, sin borrar registros.
3. **Correos y Empleados** — cuentas de correo y su relación con cada colaborador.
4. **Gestor de Catálogos** — sucursales, departamentos, puestos y demás catálogos.
5. **Generar Responsivas / Desvincular Dispositivos** — documento Word desde plantilla por tipo de activo, con cantidades en letra (num2words).
6. **Consultar Responsivas** — historial con folio, búsqueda libre y reimpresión del documento.
7. **Control de Líneas Telefónicas** — planes, costos y comparación entre esquemas de contratación.
8. **Inventario de Equipos** — altas, bajas y asignaciones por tipo de activo.
9. **Reportería y Métricas** — indicadores del parque de hardware, gráficas con Plotly, exportación a Excel y publicación de la lista de distribución de correos a Google Sheets (gspread).

### Despliegue

Docker Compose con dos servicios: MariaDB 10.6 y la aplicación Streamlit. La base de datos solo escucha en localhost, la aplicación se ata a direcciones internas de la red privada y el acceso operativo es solo por VPN privada, sin exposición a internet. El arranque usa healthcheck y `depends_on: service_healthy` para que la aplicación no inicie antes que la base. Los datos persisten en un volumen Docker.

## Modelo de datos

37 tablas InnoDB con 55 llaves foráneas. Catálogos normalizados (sucursales, departamentos, puestos, estados, tipos de activo), colaboradores como entidad central e inventario y responsivas separados por tipo de activo: celulares, CPU, laptops, monitores y tablets, más dispositivos de red. Cada activo se identifica por su identificador único: IMEI en celulares, número de serie en equipos, número telefónico en líneas.

Una decisión de diseño: los activos están separados de los puestos organizacionales. Un equipo existe y se rastrea independientemente de quién lo tenga o de cómo cambie la estructura interna; la asignación es una relación con historial, no un campo pegado al activo.

La tabla de líneas telefónicas guarda además la comparación de planes entre dos esquemas de contratación (costo mensual, datos incluidos y diferencia), para decidir renovaciones con números, no de memoria.

## Responsivas y trazabilidad

Al generar una responsiva se selecciona colaborador y activo; la aplicación arma el documento Word desde la plantilla del tipo de activo con los datos que ya existen en la base, sin recapturar nada.

La trazabilidad se sostiene en tres mecanismos:

- **Histórico de responsivas:** cada asignación queda registrada con folio propio, fecha de entrega, colaborador, activo y estatus. La reimpresión regenera el documento desde ese registro histórico combinado con los catálogos vigentes, así el folio y la asignación original se conservan aunque el activo cambie de manos después.
- **Histórico del colaborador:** movimientos y antecedentes de asignaciones por persona.
- **Comentarios para TI:** observaciones de atención y seguimiento consultables desde el inventario y desde las responsivas.

![Historial y reimpresión de responsivas](docs/images/historial-responsivas.png)

## Sincronización de colaboradores

Las altas y bajas de personal no siempre se notifican a tiempo a TI. El sincronizador compara la base local contra el ERP y permite registrar provisionalmente a un colaborador para asignarle equipo, y homologar su información cuando aparece en el sistema de origen. La normalización NFD evita duplicados por acentos o mayúsculas en los nombres.

## Tecnologías

| Tecnología | Uso en el proyecto |
|---|---|
| Python | Lenguaje principal |
| Streamlit | Interfaz web |
| MariaDB | Base de datos relacional |
| SQLite | Primera etapa del proyecto |
| Docker / Docker Compose | Despliegue y orquestación |
| pandas / openpyxl | ETL y lectura de Excel |
| SQLAlchemy / MySQL Connector | Acceso a datos |
| docxtpl / num2words | Responsivas Word y cantidades en letra |
| Plotly | Métricas y gráficas |
| Paramiko / sshtunnel | Túnel SSH de solo lectura al ERP |
| gspread | Publicación a Google Sheets |

## Seguridad y alcance

Es una herramienta interna para un grupo reducido de usuarios de TI, no un servicio público ni multiempresa. Acceso solo por red privada VPN, base de datos sin exposición pública y credenciales por variables de entorno (ver `.env.example` en cada componente). No incorpora un esquema complejo de roles y permisos porque la escala actual no lo justifica; la coordinación entre los dos operadores cubre la concurrencia.

Alcance honesto: el respaldo de la base de datos hoy es manual y no hay pruebas automatizadas todavía; la automatización integral de respaldos y recuperación no forma parte de lo implementado aún.

## Estructura del repositorio

```
Inventario_Core/
├── ETL/                    # Pipeline numerado 0–17 + configuración
│   ├── pipeline.py
│   ├── 1_crear_core.py     # Esquema: 37 tablas, 55 llaves foráneas
│   ├── 2_llenar_catalogos.py
│   └── env.example
├── Interfaz/               # Aplicación Streamlit (9 módulos)
│   ├── app.py
│   ├── inventario.py
│   ├── responsivas.py
│   ├── sincronizador.py
│   ├── Plantillas/         # Plantillas Word por tipo de activo
│   ├── docker-compose.yml
│   └── .env.example
└── docs/images/            # Capturas anonimizadas
```

Los datos de este repositorio son ficticios: sucursales, colaboradores e identificadores de las capturas están anonimizados. El sistema real opera con datos de producción que no se publican.

---

Diseño del modelo de datos, desarrollo del ETL y de la aplicación, integración con el ERP y despliegue: una sola persona, en producción, resolviendo el problema que tenía enfrente.
