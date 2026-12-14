import mysql.connector
import os
from pathlib import Path
from dotenv import load_dotenv
import pandas as pd
import streamlit as st

# Cargar .env local si existe (en Docker Compose las variables del archivo docker-compose mandan)
env_path = Path(__file__).parent.parent / ".env" if (Path(__file__).parent.parent / ".env").exists() else Path(__file__).parent / ".env"
load_dotenv(env_path)

def obtener_conexion():
    """
    Punto ÚNICO de conexión a la BDD Core (core_db).
    En Docker se conecta directamente al contenedor 'empresa_mariadb'.
    """
    try:
        host = os.getenv("LOCAL_HOST", "empresa_mariadb")
        user = os.getenv("LOCAL_DB_USER")
        password = os.getenv("LOCAL_DB_PASSWORD")
        database_name = os.getenv("LOCAL_DATABASE")
        port = int(os.getenv("LOCAL_PORT", 3306))

        return mysql.connector.connect(
            host=host,
            user=user,
            password=password,
            database=database_name,
            port=port
        )
    except Exception as e:
        st.error(f"⚠️ Error al conectar a la BDD Local/Core [{os.getenv('LOCAL_DATABASE', 'core_db')}]: {e}")
        return None

# Alias de compatibilidad
obtener_conexion_local = obtener_conexion

def obtener_empleados_vps_df():
    """
    Conecta DIRECTO al MariaDB nativo del VPS (donde vive el ERP empresa)
    sin pasar por túneles SSH, usando la IP del Gateway Docker o la VPN privada.
    """
    try:
        # 172.17.0.1 es la IP por defecto del host VPS desde adentro de un contenedor Docker
        host = os.getenv("VPS_DB_HOST")
        port = int(os.getenv("VPS_DB_PORT"))
        user = os.getenv("VPS_DB_USER")
        password = os.getenv("VPS_DB_PASS")
        database_name = os.getenv("VPS_DB")

        conexion = mysql.connector.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database_name
        )

        query = "SELECT codigo, nombre, apellido_paterno, apellido_materno FROM empleados WHERE estatus = 'ACTIVO'"
        df = pd.read_sql(query, conexion)
        conexion.close()

        # Limpieza y formato de strings
        df["nombre"] = df["nombre"].fillna("").astype(str).str.strip().str.title()
        df["apellido_paterno"] = df["apellido_paterno"].fillna("").astype(str).str.strip().str.title()
        df["apellido_materno"] = df["apellido_materno"].fillna("").astype(str).str.strip().str.title()
        df["nombre_completo"] = (
            (df["nombre"] + " " + df["apellido_paterno"] + " " + df["apellido_materno"])
            .str.replace(r'\s+', ' ', regex=True)
        )
        return df

    except Exception as e:
        st.error(f"⚠️ Error al consultar la BDD del ERP en el VPS: {e}")
        return None