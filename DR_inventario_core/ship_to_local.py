import logging
import time
import os
import subprocess

from config import get_config
from exceptions_handler import format_error

def ship_dump(dump_file, dump_path):
    try:
        config = get_config()
        backup_dir = config["backup_dir"]
        mount_point = config["mount_point"]
        remote_backup_dir = config["remote_backup_dir"]
        
        stage = f"Probar el montaje de {mount_point}"
        mounted = False
        attempts = 1
        max_attempts = 5
        while(not mounted and attempts <= max_attempts):
            if os.path.ismount(mount_point):
                mounted = True
            else:
                try:
                    os.listdir(mount_point)
                except OSError:
                    pass
                
                time.sleep(6)
                attempts += 1
        
        if mounted == False:
            raise RuntimeError(f"*** Error.... El Directorio {mount_point} no está montado")
        else:
            stage = f"Copiar directorio {dump_path}/ => {remote_backup_dir}"
            remote_backup_dir.mkdir(parents=True, exist_ok=True)
            rsync_command = [
                "rsync",
                "-ahP",
                "--no-perms",
                "--no-owner",
                "--no-group",
                "--include=*.sql.gz", "--exclude=*",
                f"{backup_dir}/", f"{remote_backup_dir}/",
            ]
            
            exec_rsync_command = subprocess.run(
                rsync_command,
                capture_output=True,
                check=False,
                text=True,
            )
            
            logging.info(f"*** Copiando archivos... \n{exec_rsync_command.stdout}")
            
            if exec_rsync_command.returncode == 0:
                logging.info(f"*** {backup_dir} copiado satisfactoriamente a servidor local *** ...")
                return True
            else:
                raise RuntimeError(f"*** Error... Fallo la copia de {dump_file} a servidor local -> {exec_rsync_command.stderr}")
            
    except (RuntimeError) as e:
        error_msg = format_error("runtime", e, stage)
        logging.error(error_msg)
        raise RuntimeError(error_msg) from e