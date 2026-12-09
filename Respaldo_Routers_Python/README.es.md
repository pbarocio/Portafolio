# Respaldo automatizado de routers MikroTik

[English version](README.md)

Script desarrollado en Python para automatizar los respaldos de los routers de una infraestructura de red.

Este proyecto nació de una necesidad operativa: dejar de realizar manualmente los respaldos de configuración de los equipos.

## ¿Qué hace?

En cada ejecución genera dos archivos por router:

- Configuración en texto (".rsc"): contiene la configuración exportada del equipo. Permite consultar los parámetros actuales y comparar diferentes versiones mediante herramientas como "diff".
- Respaldo binario (".backup"): conserva una copia de respaldo para utilizarla en procesos de restauración compatibles con el dispositivo y RouterOS.

El objetivo es tener respaldos actualizados sin necesidad de conectarme manualmente a cada router para realizar el procedimiento.

El script genera, descarga y organiza los archivos. No realiza comparaciones de configuración ni ejecuta restauraciones.

## ¿Cómo funciona?

El proceso se ejecuta individualmente para cada router:

1. Establece una conexión SSH utilizando autenticación mediante llave pública.
2. Ejecuta "/export" y guarda la configuración en un archivo ".rsc" con fecha y hora.
3. Ejecuta "/system backup save" para generar el respaldo binario directamente en el router.
4. Descarga el archivo ".backup" mediante SFTP, reutilizando la conexión SSH existente.
5. Elimina el respaldo binario temporal del router, únicamente después de completar correctamente la descarga.
6. Envía notificaciones mediante Telegram con el resultado de la ejecución.

Cada router se procesa de manera independiente. Si alguno presenta un error, el proceso continúa con los siguientes equipos y al finalizar informa si todos los respaldos se completaron correctamente o si hubo fallos parciales.

## ¿Por qué SFTP?

Inicialmente consideré diferentes alternativas para transferir los archivos, pero finalmente opté por utilizar Paramiko para abrir un canal SFTP sobre el transporte SSH que ya estaba establecido.

De esta manera utilizo una sola conexión por router: Netmiko se encarga de ejecutar los comandos y Paramiko realiza la transferencia de archivos.

No es necesario abrir una segunda sesión SSH para descargar el respaldo binario.

## Ejecución

El script puede ejecutarse directamente con Python o mediante Docker Compose.

El comando que ejecuta el respaldo es:

```
docker compose run --rm backup
```

Eso levanta un contenedor efímero, corre el proceso y se elimina al terminar.

La programación es otra cosa y no es parte del script: algo externo tiene que disparar ese comando. En mi implementación lo dispara un temporizador de systemd todos los días a las 03:00 horas, porque a esa hora no hay actividad operativa en la red. Si prefieres otro mecanismo, puedes programarlo como quieras.

## Resultado medido

Medición realizada el 7 de diciembre de 2026, utilizando routers MikroTik RB3011:

| Indicador | Resultado |
|---|---|
| Routers respaldados | 5 |
| Tiempo aproximado por router | 7 segundos |
| Tiempo total | 35 segundos |

Son tiempos de una ejecución real en mi infraestructura, no un promedio ni una garantía de rendimiento. El resultado puede variar dependiendo del equipo y las condiciones de red.

## Requisitos

- Python 3.12.
- Netmiko.
- Paramiko.
- pyTelegramBotAPI.
- python-dotenv.
- Llave SSH con acceso a los routers.
- Docker y Docker Compose, únicamente si se utiliza la ejecución en contenedor.

Las dependencias de Python se encuentran en "requirements.txt".

Para las notificaciones se necesita un bot de Telegram propio, junto con su token y el identificador del chat.

## ¿Cómo ejecutarlo?

1. Copia "topology.example.json" como "topology.json" y configura las direcciones IP de tus routers.
2. Crea tu archivo ".env" con el usuario SSH, token de Telegram, chat ID y las rutas necesarias.
3. Configura el acceso mediante llave SSH.
4. Ejecuta el proyecto directamente con Python o mediante Docker Compose.

No publiques tu archivo ".env", tus llaves privadas ni la topología real de tu infraestructura.

## Estructura del proyecto

```
main.py
config.py
topology.py
ssh_manager.py
bkcps_handler.py
alert_manager.py
requirements.txt
Dockerfile
docker-compose.yml
topology.example.json
.env.example
.gitignore
```

## Notas de operación

- Retención local: no implementé una política automática de eliminación de respaldos. La administración de la retención se realiza manualmente.
- Cifrado: los respaldos binarios se generan sin cifrar ("dont-encrypt=yes"). Es una decisión deliberada de mi implementación original, considerando el entorno de transporte y almacenamiento. Si reproduces el proyecto, evalúa si necesitas habilitar el cifrado.
- Logs: el archivo de registro se trunca en cada ejecución. De esta manera conservo únicamente el resultado de la última corrida y puedo revisar diariamente su estado.
