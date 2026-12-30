import logging
import re

from datetime import datetime, timedelta
from pathlib import Path

def prune_backups(prune_dir: str, retention_days: int, db_name: str, dump_file: str) -> None:
    now = datetime.now()
    date = str(now.date())
    base = Path(prune_dir)
    quarantine_dir = base / "quarantine" / date
    quarantine_dir.mkdir(parents=True, exist_ok=True)
    quarantine_items = []
    matches = []
    keep = []
    warnings = []
    unlinks = []
    
    pattern_text =  rf"{re.escape(db_name)}_(?P<date>\d{{4}}-\d{{2}}-\d{{2}})_(?P<hour>\d{{2}}-\d{{2}}-\d{{2}})\.sql\.gz"
    pattern = re.compile(pattern_text)
    
    for item in base.iterdir():
        if not item.is_file(): #Ignoramos los subdirectorios... (Lo qué no es un archivo)... Por eso ignora quarantine
            continue

        coincidence = pattern.fullmatch(item.name)
        if coincidence is not None:
            
            if item.name == dump_file:
                logging.info(f"Ignorando respaldo en curso {dump_file}")
            else:
                matches.append({
                    "path": item,
                    "file_name": item.name,
                    "date": coincidence.group("date"),
                    "hour": coincidence.group("hour"),
                })
        else:
            destiny = quarantine_dir / item.name
            item.rename(destiny)
            quarantine_items.append(item.name)
            
    matches.sort(key=lambda r: (r["date"], r["hour"]), reverse=True)

    for backup in matches:
        try:
            date_time = f"{backup['date']}_{backup['hour']}"
            date_time_obj = datetime.strptime(date_time, "%Y-%m-%d_%H-%M-%S")
            diference = now - date_time_obj
                    
            if diference > timedelta(days=retention_days):
                unlinks.append(backup['path'])
            else:
                keep.append(backup['file_name'])
        
        except ValueError as e:
            destiny = quarantine_dir / backup['file_name']
            backup['path'].rename(destiny)
            warnings.append(backup['file_name'])
    
    if not warnings:
        logging.info("*" * 81 + "\n\t\t\t\t             No se encontraron Warnings...\n" + "*" * 110)
    else:
        logging.info("*" * 81 + "\n\t\t\t\t             Warnings...\n" + "*" * 110)
        for backup in warnings:
            logging.info(f"{backup}")
        
    if not quarantine_items:
        logging.info("*" * 81 + "\n\t\t\t\t             No se encontraron candidatos a Quarantine...\n" + "*" * 110)
    else:
        logging.info("*" * 81 + "\n\t\t\t\t             Quarantine...\n" + "*" * 110)
        for backup in quarantine_items:
            logging.info(f"{backup}")
    
    if not keep:
        logging.info("*" * 81 + f"\n\t\t\t\t             NO se encontraron Keeps menores a {retention_days} días...\n" + "*" * 110)
    else:
        logging.info("*" * 81 + f"\n\t\t\t\t             Keeps menores a {retention_days} días...\n" + "*" * 110)
        for backup in keep:
            logging.info(f"{backup}")
    
    if not unlinks:
        logging.info("*" * 81 + f"\n\t\t\t\t             No se encontraron candidatos a eliminar con más de {retention_days} días...\n" + "*" * 110)
    else:
        logging.info("*" * 81 + f"\n\t\t\t\t             Respaldos Eliminados con más de {retention_days} días...\n" + "*" * 110)
        for backup in unlinks:
            logging.info(f"{backup}")
            backup.unlink()