import logging
from pathlib import Path
from config import get_config
import bkcps_handler as bckps

config = get_config()
log_dir = config["log_dir"]
log_dir.mkdir(parents=True, exist_ok=True)
log_file = log_dir / "backup_routers.log"

# mode="w" TRUNCA/BORRA el archivo anterior al iniciar cada ejecución
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s - %(filename)s",
    datefmt="%Y-%m-%d_%H:%M:%S",
    handlers=[
        logging.FileHandler(log_file, mode="w", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

def create_dirs():
    try:
        config = get_config()
        bckps_dir = config["backups_dir"]
        bckps_log = config["log_dir"]
        bckps_log.mkdir(parents=True, exist_ok=True)
        bckps_dir.mkdir(parents=True, exist_ok=True)
        return config, bckps_dir
    except Exception as error:
        logging.critical(f"❌ ERROR CREANDO DIRECTORIOS EN RESPALDO_ROUTERS\n{error}", exc_info=True)
        raise

def start():
    config, bckps_dir = create_dirs()
    bckps.orchestration(config, bckps_dir)

start()