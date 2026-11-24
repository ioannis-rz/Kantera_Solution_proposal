# URGENTIA 360° — Equipo GLOW

Propuesta académica y tablero operativo local con **datos 100% sintéticos**. Fecha de documentación: **10 de noviembre de 2026**. No representa pacientes, procesos, indicadores ni capacidad real de Keralty, Clínica Colsanitas o CUC. No hay integración, permisos institucionales ni ANS aprobados.

## Entregables

| Material | Archivo final | Fuente editable |
|---|---|---|
| A · Resumen ejecutivo, 2 páginas | [PDF](documentacion/resumen_ejecutivo.pdf) | [LaTeX](documentacion/resumen_ejecutivo.tex) |
| B · Presentación, 8 diapositivas | [PowerPoint](presentacion/presentacion_urgentia.pptx) · [PDF](presentacion/presentacion_urgentia.pdf) | PPTX editable; [generador](scripts/generar_presentacion.py) |
| Guion, aproximadamente 5 minutos | [Guion](presentacion/guion_5_minutos.md) | Markdown y notas del PowerPoint |
| C · Informe técnico, 14 páginas | [PDF](documentacion/informe_tecnico.pdf) | [LaTeX](documentacion/informe_tecnico.tex), [estilo](documentacion/estilo.tex) |
| Prototipo | [Aplicación](prototipo/app.py) | [Motor de cálculo](prototipo/modelo.py) |
| Evidencia | [Auditoría](analisis/auditoria.json), [contraste](analisis/contraste_tablero.csv) | [Auditoría reproducible](scripts/auditar.py) |

Los dos archivos originales suministrados permanecen en la raíz y no fueron modificados. No se deben publicar, sincronizar con repositorios públicos ni subir a servicios externos sin autorización del equipo académico. Las extracciones de `analisis/` también deben permanecer en el entorno autorizado.

## Ejecución rápida en este equipo (Windows / PowerShell)

Desde esta carpeta:

```powershell
.\.venv\Scripts\python -m streamlit run prototipo/app.py
```

Abrir **http://127.0.0.1:8501**. Detener con `Ctrl+C`. La configuración escucha sólo en el equipo local y desactiva telemetría. No requiere Office, LaTeX ni Internet para consultar la base una vez instaladas las dependencias.

Para otro equipo con Python 3.10 o superior:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python scripts/auditar.py
.\.venv\Scripts\python -m streamlit run prototipo/app.py
```

En macOS/Linux sustituir `.\.venv\Scripts\python` por `.venv/bin/python`. Conservar en la raíz el Excel original, cuyo nombre comienza por `URGENTIA`. La aplicación busca ese archivo, no lee una copia reconstruida. `analisis/auditoria.json` alimenta la pestaña de calidad; el script anterior lo regenera si falta.

## Demostración breve

1. Dejar perfil **Coordinación**, filtros vacíos y reproducción desactivada. Corte original **15/10/2026 00:00**, hora local simulada Bogotá. Hay 360 episodios, 10 abiertos y 495 órdenes.
2. En **Recorrido**, elegir **DEM-URG-00313**: 45 min fin triage II–valoración. Activar reproducción **04/10/2026 15:00**: 41 min de espera activa; la valoración de 15:04 aún no aparece. A las 15:04 desaparece la señal activa. Volver al corte original.
3. Elegir **DEM-URG-00085**: imagen **ORD-FICT-000125** sin resultado, 87 min desde solicitud. No supera el umbral ilustrativo de 120 min. Reducirlo a 60 para mostrar su configuración y luego restaurarlo.
4. Elegir **DEM-URG-00289**: abierto, 134 min turno–corte; dos órdenes solicitadas. No tiene estancia final.
5. Opcional: **DEM-URG-00223**, orden **ORD-FICT-000310** disponible sin revisión desde 23:31; 29 min al corte, sin superar el umbral de 30. Reducir a 20 para mostrar la señal.

Las vistas **Asistencial**, **Coordinación**, **Directivos** y el concepto **Acompañantes** cambian contenido. **No existe autenticación ni autorización por rol**. Asistencial no filtra asignaciones reales. No usar con datos reales.

## Interpretación de las cifras

- Cohorte por fecha de **generación del turno**, no por fecha de egreso. Los demás filtros se intersectan. Órdenes y eventos se restringen a esos episodios y al corte.
- El turno es el Punto Cero operativo. La comparación de triage II usa **fin de clasificación → primera valoración**, separada del turno. El hito requiere homologación institucional.
- Triage I requiere atención inmediata. Las metas III–V y los ANS institucionales están pendientes. Los cuatro umbrales laterales son sólo parámetros demo, guardados en la sesión.
- Sin resultado: **117 órdenes**, de las cuales **108 están en episodios cerrados** y **9 en abiertos**. Disponible sin revisión: **2**. No equivale a 117 pacientes esperando atención.
- Hay **12 valoraciones de triage I anteriores al fin del triage**, posible simultaneidad que debe validarse. El Excel promedia las 360 diferencias, incluidas negativas: **91,8861 min**. La medida de espera no negativa de la propuesta usa 348 pares: **95,1638 min**. No se modifica ni se rellena el original.
- Hay **47 revisiones posteriores al egreso**, preservadas y señaladas. No provocan reapertura automática. Los promedios de órdenes incluyen sus pares válidos y no equivalen a resolución clínica dentro de urgencias.
- Observación sólo tiene un área representativa al corte; faltan entradas/salidas para medir ocupación o duración. EVENTOS no contiene `orden_id`: no se inventa una correspondencia de evento individual con orden.
- Abiertos y pendientes no reciben una duración final. Los intervalos válidos requieren ambos hitos, visibles y diferencia ≥0. Cada tabla muestra su denominador. P90 usa interpolación lineal.

## Reproducir análisis y pruebas

```powershell
.\.venv\Scripts\python scripts/inspeccionar.py
.\.venv\Scripts\python scripts/auditar.py
.\.venv\Scripts\python -m unittest discover -s pruebas -v
.\.venv\Scripts\python scripts/verificar_interfaz.py
```

`inspeccionar.py` extrae íntegramente las tres páginas del PDF primario y las nueve hojas a archivos locales. La auditoría recorre todas las filas, verifica llaves, referencias, faltantes, estados, secuencias e intervalos, y contrasta `TABLERO_DEMO`. Los valores originales se reproducen y el promedio ajustado se identifica por separado. `hallazgos_detalle.json` contiene el detalle de las situaciones por revisar. Las ocho pruebas del motor y las seis verificaciones de AppTest pasaron; la evidencia final está en `analisis/verificacion_final.json`.

Para recrear las capturas reales, instalar también `requirements-entregables.txt`, iniciar el servidor y ejecutar `scripts/capturar.py`. Usa Chrome en la ruta Windows del script; ajustar sólo esa ruta en otros equipos. Las capturas de la entrega son del servidor local, no maquetas.

## Regenerar documentos y presentación

Instalar las herramientas adicionales:

```powershell
.\.venv\Scripts\python -m pip install -r requirements-entregables.txt
.\.venv\Scripts\python scripts/generar_presentacion.py
```

El generador produce diagramas vectoriales PDF, imágenes de diagramas, un PPTX con texto y formas editables, un PDF equivalente de respaldo y el guion con notas del presentador. Requiere las capturas existentes y Arial (ruta `C:/Windows/Fonts` configurable en el script). El PDF de respaldo no requiere Office. **El PDF final de esta entrega fue exportado por PowerPoint**, que también abrió las ocho diapositivas y verificó que no hubiera desbordamientos de texto. Con Office instalado se puede repetir esa exportación:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/exportar_powerpoint.ps1
```

Cambios manuales posteriores al PPTX requieren volver a exportar su PDF. La presentación contiene textos y formas editables; las capturas y diagramas insertados son imágenes y sus fuentes están incluidas.

Compilar con **Tectonic** (compilador portátil ya disponible en `herramientas/tectonic/tectonic.exe` en este equipo):

```powershell
Set-Location documentacion
..\herramientas\tectonic\tectonic.exe resumen_ejecutivo.tex --keep-logs
..\herramientas\tectonic\tectonic.exe informe_tecnico.tex --keep-logs
Set-Location ..
```

También funciona una distribución LaTeX con `pdflatex`, ejecutándolo dos veces por documento dentro de `documentacion/`. Conservar `estilo.tex` y `presentacion/` en las rutas relativas. Tectonic puede necesitar Internet la primera vez para descargar paquetes tipográficos; **la compilación ocurre localmente**, sin subir documentos ni datos.

## Fuentes normativas y limitaciones

Se descargaron de fuentes oficiales la **Resolución 373/2026 con su anexo de 24 páginas**, la **5596/2015**, el proyecto de modificación de la 373 y el anexo electrónico que enlaza. La Ley 1581 y la Resolución 1995 se consultaron en fuentes oficiales. El registro completo está en [fuentes consultadas](documentacion/fuentes/registro_fuentes.md).

Al **10/11/2026**, la página oficial muestra la modificación de la 373 como **proyecto en consulta del 6 al 13 de noviembre**. La propuesta distingue la norma vigente consultada del cambio propuesto. El anexo electrónico guardado no se presenta como automáticamente exigible por estar disponible. Antes de una implementación real debe comprobarse nuevamente el acto definitivo y su versión de anexo.

El prototipo **no genera, firma ni transmite reportes PISIS**, no certifica cumplimiento regulatorio, no diagnostica, no niega atención y no prioriza clínicamente. No se han probado interfaces institucionales ni un piloto con usuarios asistenciales. Los beneficios son esperados, no medidos.

## Organización

```text
prototipo/       Aplicación y motor
documentacion/  Resumen e informe: fuentes LaTeX y PDF
  fuentes/      Normas oficiales, textos y registro de consultas
presentacion/   PPTX, PDF, guion, diagramas y capturas reales
analisis/       Extracciones, auditoría, contraste y evidencia de revisión
pruebas/        Pruebas del motor
scripts/        Análisis, capturas, generación y verificación
herramientas/   Compilador portátil local; no es necesario para ejecutar el tablero
```
