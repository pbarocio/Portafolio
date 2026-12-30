import logging
from logging.handlers import RotatingFileHandler
from config import get_config
from dr_runner import check_backup
from get_dump import get_dump
from ship_to_local import ship_dump
from prune_backups import prune_backups
from notifier import send_notification
import sys

config = get_config()
path_logs = config["log_dir"]
path_logs.mkdir(parents=True, exist_ok=True)
log_file = path_logs / "backup_inventario_core_bdd.log"

handler = RotatingFileHandler(
    log_file, 
    maxBytes=200 * 1024 * 1024,  # Máximo 200 MB por archivo
    backupCount=3              # Conserva hasta 3 archivos (.log.1, .log.2, etc.)
)

logging.basicConfig(
    handlers=[handler],
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s - %(filename)s",
    datefmt="%Y-%m-%d_%H:%M:%S"
)

def start():
    dump = True
    config = get_config()
    backup_dir = config["backup_dir"]
    retention_days = config["retention_days"]
    remote_backup_dir = config["remote_backup_dir"]
    remote_retention_days = config["remote_retention_days"]
    db_name = config["db_name"]
    telegram_token = config["telegram_token"]
    telegram_chat_id = config["telegram_chat_id"]
    container_engine = "docker"
    
    stage = "init"
    
    logging.info("\n" + "*" * 110 + "\n\t\t\t\t             🚀 INICIANDO RESPALDO DE BASE DE DATOS DE INVENTARIO_CORE...\n" + "*" * 110)
    logging.info("CREANDO RESPALDO......\n" + "*" * 110)
    
    try:
        stage = "Generar dump"
        logging.info("*" * 81 + "\n\t\t\t\t             CREANDO RESPALDO...\n" + "*" * 110)
        dump, dump_file, dump_path = get_dump(container_engine)
        
        if not dump:
            raise RuntimeError(f"Error en la etapa \n{stage}\n ... Puedes ver los detalles en el log")
        
        stage = "Verificar Integridad"
        logging.info("*" * 81 + "\n\t\t\t\t             VERIFICANDO INTEGRIDAD...\n" + "*" * 110)
        check_backup(container_engine, dump_path)
        
        stage = "Realizar copia local"
        logging.info("*" * 81 + "\n\t\t\t\t             REALIZANDO COPIA LOCAL...\n" + "*" * 110)
        
        success_ship = ship_dump(dump_file, dump_path)
        
        if success_ship:
            stage = "Purgar Respaldos"
            logging.info("*" * 81 + "\n\t\t\t\t             DEPURANDO RESPALDOS...\n" + "*" * 110)
            prune_backups(backup_dir, retention_days,db_name, dump_file)
            prune_backups(remote_backup_dir, remote_retention_days, db_name, dump_file)
            send_notification(telegram_token, telegram_chat_id, f"💾 RESPALDO DE {db_name.upper()} GENERADO CORRECTAMENTE ✅ ...")
            
    except Exception as exc:
        msg = f"💾 NO SE PUDO GENERAR EL RESPALDO DE {db_name.upper()} ❌ ... \nFALLÓ EN LA ETAPA \"{stage.upper()}\"\nPUEDES VER LOS DETALLES EN EL LOG"
        logging.error(msg, exc_info=True)
        send_notification(telegram_token, telegram_chat_id, msg)
        sys.exit(1)

if __name__ == "__main__":
    start()