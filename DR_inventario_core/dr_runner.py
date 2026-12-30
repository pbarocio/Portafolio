import logging
import sys
import subprocess
from pathlib import Path
import time
from config import get_config
from exceptions_handler import format_error

def _parse_int_cell(val: str) -> int:
        cleaned = val.strip()
        if cleaned == "" or cleaned.lower() == "null":
            return 0
        return int(cleaned)

def check_backup(container_engine: str, dump_path: str):
    try:
        config = get_config()
        pass_mariadb = config["pass_mariadb"]
        db_name = config["db_name"]
        container_name = "test_backup_inventario_core"
        warnings = []
        error = ""
#=================================================================================================================
# CREACIÓN DE CONTENEDOR
#=================================================================================================================
            
        #Crear contenedor NO EFÍMERO, para poder realizar las operaciones externas al contenedor
        stage="Levantar contenedor"
        container_command = [
        container_engine,
        "compose",
        "up", "-d",
        ]
        
        container_status = subprocess.run(
            container_command,
            capture_output=True,
            text=True,
            check=True
        )
        logging.info(f"*** Contenedor levantado correctamente *** ... ")

#=================================================================================================================
# BLOQUE DE PRUEBA PARA PROBAR EL SERVICIO OPERANDO DE MYSQL
#=================================================================================================================
        #docker exec -i test_backup_inventario_core mariadb -u root -p"$MARIADB_ROOT_PASSWORD" -e "SELECT 1;"
        stage = "Probar el Servicio de MariaDB"
        test_db_command = [
            container_engine,
            "exec",
            container_name,
            "mariadb", "-u", "root",
            f"-p{pass_mariadb}", "-e",
            "SELECT 1;",
        ]
        logging.info("*** Test de conexión a MariaDB *** ...")
        time.sleep(7)
        attempts = 1
        max_attempts = 5
        connected = False
        #El check está deshabilitado a propósito para no disparar la excepción en el bucle y poder atrapar la salida para validar la conexión
        while (attempts <= max_attempts and not connected):
            test_up = subprocess.run(
                    test_db_command,
                    capture_output=True,
                    text=True,
                    check=False
            )
            
            if test_up.returncode == 0:
                logging.info(f"... ¡Conexión exitosa!...")
                connected = True
            else:
                logging.info(f"... Intento {attempts} de {max_attempts}... {test_up.stderr}")
                attempts = attempts + 1
                time.sleep(5)
        
        
        if not connected:
            logging.error("*** Abortando proceso... La Base de datos no se pudo levantar *** ...")
            raise RuntimeError("*** Abortando proceso... La Base de datos no se pudo levantar *** ...")

#=================================================================================================================
# CREAR BDD {db_name} dentro de MariaDB
#=================================================================================================================

        stage = f"Creando la BDD {db_name}..."
        create_db_command = [
            container_engine,
            "exec", container_name,
            "mariadb", "-u", "root", f"-p{pass_mariadb}",
            "-e", f"CREATE DATABASE IF NOT EXISTS {db_name}",
        ]
        
        subprocess.run(
            create_db_command,
            capture_output=True,
            text=True,
            check=True,
        )

#=================================================================================================================
# INYECTAR EL RESPALDO .sql.gz EN EL CONTENEDOR A {db_name}
#=================================================================================================================

    #gzip -dc /home/usuario/backup_path.sql.gz | podman exec -i test_backup_inventario_core mariadb -u root -p"${MARIADB_ROOT_PASSWORD}"

        stage = "Restore de la BDD"
        
        logging.info(f"*** Restaurando BDD *** ... -> {dump_path}")
        p1 = subprocess.Popen(
            ["gzip", "-dc", dump_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        p2 = subprocess.Popen(
            [
                container_engine, "exec", "-i", container_name,
                "mariadb", "-u", "root", f"-p{pass_mariadb}", db_name,
            ],
            stdin=p1.stdout,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        p1.stdout.close()
        
        out2, err2 = p2.communicate()
        out1, err1 = p1.communicate()
        # rc2 = p2.wait()
        # rc1 = p1.wait()
        
        rc1 = p1.returncode
        rc2 =p2.returncode
        
        txt_out2 = out2.decode("utf-8", errors="replace").strip()
        txt_err2 = err2.decode("utf-8", errors="replace").strip()
        txt_out1 = out1.decode("utf-8", errors="replace").strip()
        txt_err1 = err1.decode("utf-8", errors="replace").strip()

        if rc1 != 0 or rc2 != 0:
            msg = f"Abortando proceso... No se pudo restaurar la BDD... Error Pipe1: \n{txt_err1} Error Pipe2: \n{txt_err2}"
            logging.warning(msg)
            raise RuntimeError(msg)

#=================================================================================================================
# EXTRAER EL TOTAL DE TABLAS
#=================================================================================================================

    #docker exec inventario_mariadb mariadb -u root -p"${MARIADB_ROOT_PASSWORD}" -N -B -e "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'inventario_core';"

        stage ="Extraer el total de las tablas"
        count_tables_command = [
            container_engine, "exec",
            container_name, "mariadb",
            "-u","root", f"-p{pass_mariadb}",
            "-N", "-B", "-e",
            f"SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = '{db_name}'"
        ]
        
        exec_count_tables = subprocess.run(
            count_tables_command,
            capture_output=True,
            text=True,
            check=True,
        )    
        
        if exec_count_tables.stdout:
            total_tables = exec_count_tables.stdout.strip()
            if int(total_tables) < 37:
                raise RuntimeError("El respaldo no contiene las tablas esperadas...")
            else:
                logging.info(f"... ¡({total_tables}) Tablas inyectadas correctamente!...") 

#=================================================================================================================
# EXTRAER LA LISTA DE TABLAS DE LA BDD
#=================================================================================================================

    #docker exec inventario_mariadb mariadb -u root -p${MARIADB_ROOT_PASSWORD} -N -B inventario_core -e "SHOW TABLES;"
        stage = "Extraer el nombre de las tablas inyectadas"
        get_tables_list_command = [
            container_engine, "exec",
            container_name, "mariadb",
            "-u", "root", f"-p{pass_mariadb}",
            "-N", "-B", db_name, "-e",
            "SHOW TABLES;",
        ]
        
        exec_get_tables_command = subprocess.run(
            get_tables_list_command,
            capture_output=True,
            text=True,
            check=True
        )
        
        if exec_get_tables_command.stdout:
            tables = exec_get_tables_command.stdout.strip() #Guardamos en una variable el resultado del comando con la lista de tablas
        else:
            raise RuntimeError("Abortando proceso... Falló el comando SHOW TABLES;")
        
#=================================================================================================================
# VERIFICAR INTEGRIDAD DE TABLAS
#=================================================================================================================
        
        stage = "Verificación de la integridad de las tablas inyectadas..."
        check_tables_query = "CHECK TABLE "
        for table in tables.splitlines(): #Desmenuzamos el resultado del comando línea por línea para armar el query
            check_tables_query += table
            check_tables_query += ","
        
        check_tables_query = check_tables_query[:-1]
        check_tables_query += ";"
        
        check_tables_command = [
            container_engine, "exec",
            container_name,
            "mariadb", "-u",
            "root", f"-p{pass_mariadb}",
            "-N", "-B", db_name, "-e",
            check_tables_query,
        ]
        
        exec_check_table = subprocess.run(
            check_tables_command,
            capture_output=True,
            text=True,
            check=True,
        )
        
        if exec_check_table.stderr:
            warnings.append(exec_check_table.stderr.strip())
        
        if not exec_check_table.stdout.strip():
                raise RuntimeError("Abortando Proceso.... No se pudo ejecutar el comando CHECK TABLE...")
        
        for table_check in exec_check_table.stdout.strip().splitlines(): #Desmenizamos la salida del comando los encabezados son Table, Op, Msg_type (status, error, warning y note) y Msg_text
            pieces = table_check.split("\t")
            if len(pieces) < 3: #Sí el registro es anormal lo enviamos a los Warnings
                warnings.append(table_check.strip())
                continue
            
            msg_type = pieces[2].strip().lower() #Identificamos los campos, la columna que pertenece a Msg_Type es la 3 -> [2]
            msg_text = pieces[3].strip() if len(pieces) > 3 else ""
            
            if msg_type == "error":
                raise RuntimeError(f"Error de integridad en {pieces[0]}: {msg_text}")
            if msg_type in ("warning", "note") or msg_text.lower() != "ok":
                warnings.append(table_check.strip())
        
        logging.info(f"\n{exec_check_table.stdout.strip()}")
        logging.info("... ¡Las tablas pasaron el check! ... ")
        
#=================================================================================================================
# SMOKE QUERY
#=================================================================================================================   
        
        # docker exec inventario_mariadb mariadb -u root -p${MARIADB_ROOT_PASSWORD} {db_name} -N -B -e "SELECT COUNT(*) AS total, COUNT(DISTINCT imei) AS unicas, SUM(imei IS NULL OR imei = '') AS vacias FROM responsivas_celulares;"
        stage = "Ejecutar la SmokeQuery"
        smoke_query = "SELECT COUNT(*) AS total, COUNT(DISTINCT imei) AS unicas, SUM(imei IS NULL OR imei = '') AS vacias FROM responsivas_celulares;"
        
        smoke_command = [
            container_engine, "exec",
            container_name,
            "mariadb", "-u",
            "root", f"-p{pass_mariadb}",
            db_name, "-N", "-B", "-e",
            smoke_query,
        ]
        
        exec_smoke_command = subprocess.run(
            smoke_command,
            capture_output=True,
            text=True,
            check=True,
        )
        
        
        if exec_smoke_command.stdout:
            smoke = exec_smoke_command.stdout.strip().split("\t", 2)
            total = _parse_int_cell(smoke[0])
            uniques = _parse_int_cell(smoke[1])
            emptys = _parse_int_cell(smoke[2])
            if (total >= 1 and uniques >= 1 and emptys == 0):
                logging.info(f"... ¡Smoke query correcta! -> {exec_smoke_command.stdout.strip()}")
            else:
                raise RuntimeError("Abortando proceso... Se detectaron registros inconsistentes...")
        else:
            raise RuntimeError("Abortando proceso... La Smokequery no generó salida...")
        
        if exec_smoke_command.stderr:
            warnings.append(exec_smoke_command.stderr.strip())
        
#=================================================================================================================
# MANEJO DE EXCEPCIONES
#=================================================================================================================
    
    except (subprocess.CalledProcessError, RuntimeError, IndexError, ValueError) as e:
        error_kind = "subprocess" if isinstance(e, subprocess.CalledProcessError) else "runtime"
        error_msg = format_error(error_kind, e, stage)  # tu función que valida y arma el texto
        logging.error(error_msg)
        raise RuntimeError(error_msg) from e

#=================================================================================================================
# TEARDOWN
#=================================================================================================================
    finally:
        logging.info("Ejecutar Teardown")
        teardown_command = [container_engine, "compose", "down"]
        teardown_status = subprocess.run(
            teardown_command,
            capture_output=True,
            text=True,
            check=False,
        )
        if teardown_status.returncode != 0:
            err_down = (teardown_status.stderr or teardown_status.stdout or "").strip()
            logging.critical(f"Aviso: teardown falló (rc={teardown_status.returncode}): {err_down}")
            
    if warnings:
        logging.warning(f"Warnings detectados ({len(warnings)}): {warnings}")
    
    logging.info("*** Proceso de validación finalizado *** ...")