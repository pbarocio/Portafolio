"""
Archivo:get_dump.py
Autor: Pablo Alberto Barocio
Fecha: 2026-12-25
Descripción: Generar respaldo MariaDB contenerizado en formato .sql.gz.
"""

import datetime
import logging
import os
import subprocess
from pathlib import Path

from config import get_config

def get_dump(container_engine):
    config = get_config()
    container_name = config["container_name"]
    db_name = config["db_name"]
    db_user = config["db_user"]
    db_password = config["db_password"]
    backup_dir = config["backup_dir"]
    backup_dir.mkdir(parents=True, exist_ok=True)

    now = datetime.datetime.now() #Extraer datos de fecha actual y hora
    timestamp = now.strftime("%Y-%m-%d_%H-%M-%S") #Dar formato a la fehca y hora
    dump_file = f"{db_name}_{timestamp}.sql.gz"
    dump_file_path = backup_dir / dump_file
    tmp_file_path = backup_dir / f"{dump_file}.part"
    success = True

#=================================================================================================================
# EJECUTAR RESPALDO
#=================================================================================================================
    try:
        stage = "Realizar dump y comprimir"
        logging.info("*** Ejecutando dump *** ...")
        
        dump_command = [
            container_engine,
            "exec",
            container_name,
            "mariadb-dump", 
            f"-u{db_user}",
            f"-p{db_password}",
            "--single-transaction",
            "--routines",
            "--triggers",
            db_name,
        ]
        
        exec_dump = subprocess.Popen(
            dump_command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        
        compress_command = [
            "gzip", "-9"
        ]
        
        with open(tmp_file_path, "wb") as gz_out:
            exec_compress = subprocess.Popen(
                compress_command,
                stdin=exec_dump.stdout,
                stdout=gz_out,
                stderr=subprocess.PIPE,
        )
        
        if exec_dump.stdout is not None:
                exec_dump.stdout.close()
        
        _, err_compress = exec_compress.communicate()
        _, err_dump = exec_dump.communicate()
        
        rc_dump = exec_dump.returncode
        rc_compress = exec_compress.returncode
        
        txt_err_dump= err_dump.decode("utf-8", errors="replace").strip()
        txt_err_compress = err_compress.decode("utf-8", errors="replace").strip()
        
        if rc_dump != 0 or rc_compress != 0:
            tmp_file_path.unlink(missing_ok=True)
            msg = (
                f"Abortando proceso... No se pudo generar el Dump... "
                f"(rc_dump={rc_dump}, rc_compress={rc_compress}).\n"
                f"Error de dump:\n{txt_err_dump}\n"
                f"Error de compress:\n{txt_err_compress}"
            )
            
            success = False
            
            logging.error(msg)
            raise RuntimeError(msg)
        
        os.replace(tmp_file_path, dump_file_path)
        logging.info(f"*** Respaldo generado correctamente *** ... -> {dump_file_path}")
    
    except Exception:
        tmp_file_path.unlink(missing_ok=True)
        raise
    
    return success, dump_file ,dump_file_path