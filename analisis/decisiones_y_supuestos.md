# Fase 1 — decisiones y supuestos

Fecha de referencia: 10/11/2026. Evidencia: PDF orientador completo, nueve hojas del libro y fuentes oficiales. Los originales se conservaron sin cambios.

| Decisión | Justificación | Clasificación |
|---|---|---|
| Tablero local Python/Streamlit | Navegación demostrable sin infraestructura; lectura del Excel original | Propuesta implementada |
| Reglas explícitas, sin IA | El reto se demuestra con eventos, intervalos y filtros | Propuesta implementada |
| Revisión del tablero existente antes de integrar | El PDF informa que existe y su cobertura no se ha documentado | Hecho reportado y tarea pendiente |
| Turno como Punto Cero; fin triage separado | Definición funcional del PDF y campos del diccionario | Confirmado en fuentes primarias |
| Umbrales demo 30/120/120/30 min | Valores elegidos sólo para mostrar configuración; no están en contratos ni aprobados | Supuesto de demostración |
| Triage I inmediato; II referencia fija de 30 min | Marco nacional; homologación técnica de hitos pendiente | Referencia normativa |
| Fechas sin zona interpretadas como hora local Bogotá | El libro no tiene zona horaria explícita | Supuesto técnico |
| Excluir diferencias negativas del promedio de espera | 12 valores de I anteriores al fin triage; no deben compensar esperas positivas | Decisión analítica, sin alterar fuente |
| Reproducir también el promedio bruto del Excel | Permite verificar la lectura y explicar 91,8861 frente a 95,1638 min | Control de consistencia |
| Separar 108 pendientes en cerrados de 9 en abiertos | No convertir un pendiente de datos en cola asistencial vigente | Regla de presentación |
| Conservar 47 revisiones posteriores al egreso | No puede inferirse automáticamente error, daño o reapertura | Tratamiento de calidad |
| Área reportada sólo al corte original | No existen eventos específicos de ubicación/observación para reconstruirla | Restricción de los datos |
| No unir evento a orden por conjetura | EVENTOS carece de orden_id; cotejo por multiconjuntos no prueba enlace individual | Restricción de los datos |
| Perfiles como selección de contenido | La base ficticia permite demostrar vistas sin simular autorización real | Alcance implementado |
| Sin publicar ni subir datos | Instrucción explícita y restricciones de LEEME | Restricción de uso |

No son hechos confirmados: procesos específicos de CUC, disponibilidad de APIs, herramientas aprobadas, permisos, ANS o metas III–V, presupuesto y reducción esperada de tiempos. La primera validación debe contrastar la brecha del tablero existente, la semántica de hitos y las fuentes autorizables.

La Resolución 373/2026 y su anexo original se separan del proyecto modificatorio en consulta 06–13/11/2026. El anexo electrónico enlazado por el proyecto se guarda para contraste sin declarar su exigibilidad. La demo no genera ni transmite el reporte oficial.
