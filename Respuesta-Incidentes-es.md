# Respuesta a incidentes: vulnerabilidad crítica en routers MikroTik

[English version](respuesta-incidentes-en.md)

Nota de operación, no proyecto de código: cómo respondí a la divulgación de una vulnerabilidad crítica de autenticación en RouterOS (conocida como MikroTrick) en la flota que administro: 5 routers de sucursal y 1 de laboratorio, todos con administración solo por red privada, sin servicios expuestos a internet.

## Qué hice

1. **Verificar exposición antes que parchear a ciegas.** Confirmé que ningún router tenía administración expuesta a internet: el acceso es solo por VPN privada y red local. Eso bajó el riesgo inmediato, pero no eliminó la tarea.
2. **Buscar indicadores de compromiso en cada equipo.** Revisé en los 6 routers: usuarios desconocidos o privilegiados no creados por mí, scripts no reconocidos, programadores (schedulers) ajenos, registros de acceso anómalos e historial de cambios. Resultado: sin evidencia de compromiso; los únicos hallazgos fueron accesos fallidos propios y reinicios por cortes de energía.
3. **Actualizar la flota completa a la versión corregida.** Todos los equipos quedaron en RouterOS 7.24.5, verificando después del reinicio que los servicios de red, failover y monitoreo siguieran operando.
4. **Cerrar con vigilancia.** Desde entonces reviso divulgaciones de seguridad de mi stack (RouterOS, Docker, Prometheus, Grafana, Home Assistant, entre otros) de forma diaria y automatizada, con aviso solo ante hallazgos altos o críticos.

## Lo que esto demuestra

- Gestión de vulnerabilidades con criterio: exposición real primero, indicadores después, parche y verificación al final.
- Inventario y control de la flota: saber qué equipos hay, qué versión corren y quién puede entrar.
- Diseño defensivo previo: la segmentación por VLAN y la administración sin exposición pública hicieron que una vulnerabilidad crítica fuera un trámite controlado y no una emergencia.

Datos anonimizados: sin nombres de empresa, sucursales, direcciones ni identificadores de red.
