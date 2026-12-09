# Automated MikroTik Router Backup

[Versión en español](README.es.md)

Script developed in Python to automate backups of the routers in a network infrastructure.

This project came from an operational need: stop doing router configuration backups by hand.

## What does it do?

On each run it generates two files per router:

- Configuration as text (".rsc"): contains the exported configuration of the device. It lets you check the current parameters and compare different versions with tools like "diff".
- Binary backup (".backup"): keeps a backup copy to use in restore processes compatible with the device and RouterOS.

The goal is to have up-to-date backups without having to connect manually to each router to do the procedure.

The script generates, downloads and organizes the files. It does not compare configurations or run restores.

## How does it work?

The process runs individually for each router:

1. It opens an SSH connection using public-key authentication.
2. It runs "/export" and saves the configuration to a dated ".rsc" file.
3. It runs "/system backup save" to generate the binary backup directly on the router.
4. It downloads the ".backup" file over SFTP, reusing the existing SSH connection.
5. It deletes the temporary binary backup from the router, only after the download completes correctly.
6. It sends Telegram notifications with the result of the run.

Each router is processed independently. If one has an error, the process continues with the next ones and at the end reports whether all backups completed correctly or whether there were partial failures.

## Why SFTP?

I initially considered different alternatives for transferring the files, but I ended up using Paramiko to open an SFTP channel over the SSH transport that was already established.

That way I use a single connection per router: Netmiko runs the commands and Paramiko transfers the files.

There is no need to open a second SSH session to download the binary backup.

## Execution

The script can run directly with Python or with Docker Compose.

The command that runs the backup is:

```
docker compose run --rm backup
```

That spins up an ephemeral container, runs the process, and deletes the container when it finishes.

Scheduling is a separate thing and is not part of the script: something external has to trigger that command. In my setup a systemd timer fires it every day at 03:00, because there is no operational activity on the network at that time. If you prefer another mechanism, schedule it however you like.

## Measured result

Measurement taken on December 7, 2026, using MikroTik RB3011 routers:

| Indicator | Result |
|---|---|
| Routers backed up | 5 |
| Approximate time per router | 7 seconds |
| Total time | 35 seconds |

These are times from a real run on my infrastructure, not an average or a performance guarantee. The result may vary depending on the equipment and network conditions.

## Requirements

- Python 3.12.
- Netmiko.
- Paramiko.
- pyTelegramBotAPI.
- python-dotenv.
- SSH key with access to the routers.
- Docker and Docker Compose, only if you use the container execution mode.

The Python dependencies are in "requirements.txt".

For notifications you need your own Telegram bot, along with its token and the chat ID.

## How to run it

1. Copy "topology.example.json" as "topology.json" and set your routers' IP addresses.
2. Create your ".env" file with the SSH user, Telegram token, chat ID, and the necessary paths.
3. Set up access with the SSH key.
4. Run the project directly with Python or with Docker Compose.

Do not publish your ".env" file, your private keys, or the real topology of your infrastructure.

## Project structure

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

## Operation notes

- Local retention: I did not implement an automatic backup deletion policy. Retention is managed manually.
- Encryption: binary backups are generated unencrypted ("dont-encrypt=yes"). This is a deliberate decision in my original implementation, considering the transport and storage environment. If you reproduce the project, evaluate whether you need to enable encryption.
- Logs: the log file is truncated on each run. That way I keep only the result of the latest run and can review its status daily.
