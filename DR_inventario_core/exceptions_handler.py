def format_error(kind, err, stage="general"): #Recibe el tipo de excepción, el error generado e incializa el stage para saber en qué punto del flujo truena
    if kind == "subprocess": #Si es un Runtime no necesita extraer nada, sí lo es extrae los atributos
        cmd = getattr(err, "cmd", "sin_comando")
        rc = getattr(err, "returncode", "sin_rc")
        stdout = (getattr(err, "stdout", "") or "").strip()
        stderr = (getattr(err, "stderr", "") or "").strip()

        lines = [f"Falló la ejecución en la etapa \"{stage}]\" por error en comando externo, cmd={cmd} | (rc={rc})"]
        if stderr:
            lines.append(f"STDERR:\n{stderr}")
        if stdout:
            lines.append(f"STDOUT:\n{stdout}")
        return "\n".join(lines)

    detail = str(err).strip() or "Error de validacion sin detalle"
    return f"[{stage}] {detail}"