# pipeline.py
import subprocess
import sys
import time

def run_script(script_name):
    print(f"\n🚀 Ejecutando {script_name}...")
    # Ejecuta el script con el mismo Python que está corriendo esto
    result = subprocess.run(
        [sys.executable, script_name], 
        capture_output=True, 
        text=True)
    
    if result.stdout: # ✅ Mostrar TODO lo que salió en consola
        print(result.stdout)
    
    if result.stderr:
        print(f"⚠️  Stderr:\n{result.stderr}")
        
    if result.returncode == 0:
        print(f"✅ {script_name} completado con éxito")
        return True
    else:
        print(f"❌ ERROR en {script_name}")
        print(f"Error: {result.stderr}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("🏁 INICIANDO PIPELINE DE EMPRESA_CORE")
    print("=" * 50)
    
    # Lista de tus scripts en el ORDEN exacto
    scripts = [
        "0_crear_bdd.py",      # Crea la BDD si no existe
        "1_crear_core.py",     # Crea las tablas
        "2_llenar_catalogos.py", 
        "3_llenar_asignaciones_empleados.py",
        "4_llenar_lineas_telefonicas.py",
        "5_llenar_correos.py",
        "6_llenar_inventario_celulares.py",
        "7_llenar_inventario_cpu.py",
        "8_llenar_inventario_laptops.py",
        "9_llenar_inventario_monitores.py",
        "10_llenar_inventario_tablets.py",
        "11_llenar_responsivas.py",
        "12_generar_responsivas_celular.py",
        "13_generar_responsivas_cpu.py",
        "14_generar_responsivas_laptops.py",
        "15_generar_responsivas_monitores.py",
        "16_generar_responsivas_tablets.py",
        "17_llenar_dispositivos_red.py",
    ]
    
    start_time = time.time()
    
    for script in scripts:
        if not run_script(script):
            print("🚨 Pipeline detenido por error.")
            sys.exit(1)
    
    end_time = time.time()
    print("\n" + "=" * 50)
    print(f"🎉 PIPELINE COMPLETADO en {round(end_time - start_time, 2)} segundos")
    print("=" * 50)