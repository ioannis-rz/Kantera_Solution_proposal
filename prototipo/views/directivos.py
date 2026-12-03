"""Vista Directivos: análisis histórico de demanda y tiempos registrados."""

import pandas as pd
import plotly.express as px
import streamlit as st


def render_agregados(e, k, w, corte, mostrar_tabla):
    """Indicadores técnicos compartidos con la pestaña de Coordinación."""
    a, b = st.columns(2)
    counts = e.groupby(['categoria_triage', 'estado_corte']).size().reset_index(name='Episodios')
    a.plotly_chart(
        px.bar(
            counts, x='categoria_triage', y='Episodios', color='estado_corte',
            color_discrete_sequence=['#0a8b8b', '#a6bacc'],
            labels={'categoria_triage': 'Categoría de triage', 'estado_corte': 'Estado'},
            title='Distribución de la cohorte sintética',
        ), width='stretch',
    )
    active = e[e.egreso.isna()].groupby('etapa').size().reset_index(name='Episodios abiertos')
    b.plotly_chart(
        px.bar(
            active, x='Episodios abiertos', y='etapa', orientation='h',
            color_discrete_sequence=['#0a8b8b'], labels={'etapa': 'Etapa derivada'},
            title='Dónde permanecen episodios abiertos',
        ), width='stretch',
    )
    labels = {
        'turno_triage': 'Turno → inicio triage',
        'triage_medico': 'Fin triage → médico (pares ≥0)',
        'turno_medico': 'Turno → médico',
        'estancia': 'Turno → egreso (cerrados)',
        'solicitud_resultado': 'Solicitud → resultado',
        'resultado_revision': 'Resultado → revisión',
    }
    metric_rows = [{'Intervalo': label, **k[name]} for name, label in labels.items()]
    mostrar_tabla(
        pd.DataFrame(metric_rows).rename(columns={
            'n': 'Pares válidos n', 'media': 'Media · min',
            'p50': 'P50 · min', 'p90': 'P90 · min',
        }), hide_index=True, width='stretch',
    )
    st.caption(
        'Media = suma de intervalos / pares válidos. P90: cuantil lineal 0,90. '
        'Se excluyen marcas ausentes, futuras y diferencias negativas; no se reemplazan '
        'por cero. No sumar intervalos de órdenes paralelas.'
    )
    st.info(
        f"Triage II: {k['II_mayor30']} de {k['II_n']} pares medidos superan 30 min "
        'entre fin de clasificación y primera valoración. Es una comparación descriptiva '
        'de datos ficticios, no certificación de cumplimiento.'
    )
    negativos = w['EPISODIOS'][w['EPISODIOS'].episodio_id.isin(e.episodio_id)]
    negativos = negativos[
        negativos.primera_valoracion.lt(negativos.triage_fin)
        & negativos.triage_fin.le(corte)
    ]
    if len(negativos):
        st.warning(
            f'{len(negativos)} pares tienen valoración antes de terminar triage '
            '(en la base completa, todos son categoría I). Se conservan en la línea '
            'de tiempo y se excluyen del promedio de espera no negativa; pueden '
            'representar atención simultánea y requieren validación del hito.'
        )
    st.subheader('Carga por bloques de cuatro horas')
    arrivals = e.groupby(e.fecha_turno.dt.floor('4h')).size().rename('Turnos').reset_index()
    st.plotly_chart(
        px.bar(arrivals, x='fecha_turno', y='Turnos', color_discrete_sequence=['#315c83'],
               labels={'fecha_turno': 'Inicio del bloque simulado'}), width='stretch',
    )
    with st.expander('Capacidad inventada: sólo contexto exploratorio'):
        cap = w['CAPACIDAD_SIMULADA']
        cap = cap[cap.fecha_hora_bloque.le(corte)]
        mostrar_tabla(cap, hide_index=True, width='stretch')
        st.caption(
            '84 bloques hipotéticos de cuatro horas. No permiten estimar ocupación, '
            'productividad ni suficiencia de personal: faltan asignaciones y '
            'entradas/salidas de observación.'
        )


def render(w, mostrar_tabla):
    """Analiza la demanda histórica dentro del período elegido en esta vista."""
    historico = w['EPISODIOS'].copy()
    historico = historico[historico.fecha_turno.notna()].copy()
    if historico.empty:
        st.info('No hay episodios históricos con fecha de turno disponible.')
        return

    fecha_min = historico.fecha_turno.min().date()
    fecha_max = historico.fecha_turno.max().date()

    st.subheader('Análisis histórico de demanda')
    st.caption(
        'El período se define por la fecha del turno. Los agregados usan todos los '
        'episodios registrados dentro del rango, sin aplicar el corte operativo.'
    )
    rango = st.date_input(
        'Período de análisis',
        value=(fecha_min, fecha_max),
        min_value=fecha_min,
        max_value=fecha_max,
        key='directivos_periodo_analisis',
    )
    if isinstance(rango, (tuple, list)):
        if len(rango) == 2:
            fecha_inicio, fecha_fin = rango
        elif len(rango) == 1:
            fecha_inicio = fecha_fin = rango[0]
        else:
            fecha_inicio, fecha_fin = fecha_min, fecha_max
    else:
        fecha_inicio = fecha_fin = rango

    inicio_dt = pd.Timestamp(fecha_inicio)
    fin_exclusivo = pd.Timestamp(fecha_fin) + pd.Timedelta(days=1)
    historico = historico[
        historico.fecha_turno.ge(inicio_dt)
        & historico.fecha_turno.lt(fin_exclusivo)
    ].copy()

    st.caption(
        f"Período seleccionado: {fecha_inicio:%d/%m/%Y} – {fecha_fin:%d/%m/%Y} · "
        f"{len(historico)} episodios con fecha de turno. Datos simulados."
    )
    if historico.empty:
        st.info('No hay episodios registrados dentro del período seleccionado.')
        return

    historico['dia'] = historico.fecha_turno.dt.normalize()
    historico['hora'] = historico.fecha_turno.dt.hour
    historico['dia_semana'] = historico.fecha_turno.dt.dayofweek
    nombres_dias = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']
    historico['nombre_dia'] = historico.dia_semana.map(dict(enumerate(nombres_dias)))

    dias_periodo = (fecha_fin - fecha_inicio).days + 1
    dias_con_registros = historico.dia.nunique()
    c1, c2, c3 = st.columns(3)
    c1.metric('Episodios del período', len(historico))
    c2.metric('Días con registros', dias_con_registros)
    c3.metric('Promedio por día del período', round(len(historico) / dias_periodo, 1))

    hora = historico.groupby('hora').size().reindex(range(24), fill_value=0).rename('Llegadas').reset_index()
    semana = historico.groupby('dia_semana').size().reindex(range(7), fill_value=0).rename('Llegadas').reset_index()
    semana['Día'] = semana.dia_semana.map(dict(enumerate(nombres_dias)))
    a, b = st.columns(2)
    a.plotly_chart(
        px.bar(hora, x='hora', y='Llegadas', text_auto=True,
               labels={'hora': 'Hora del día', 'Llegadas': 'Episodios'},
               title='Llegadas acumuladas por hora (0–23)'),
        width='stretch',
    )
    b.plotly_chart(
        px.bar(semana, x='Día', y='Llegadas', text_auto=True,
               category_orders={'Día': nombres_dias},
               labels={'Llegadas': 'Episodios'},
               title='Llegadas acumuladas por día de la semana'),
        width='stretch',
    )
    st.caption(
        'Las distribuciones por hora y día de semana muestran totales acumulados del '
        'período; no están ajustadas por la cantidad de veces que aparece cada día.'
    )

    diario = historico.groupby('dia').size().rename('Episodios').reset_index()
    st.plotly_chart(
        px.line(diario, x='dia', y='Episodios', markers=True,
                labels={'dia': 'Fecha', 'Episodios': 'Llegadas'},
                title='Volumen diario de episodios'),
        width='stretch',
    )

    st.subheader('Tiempos históricos registrados')
    pares = {
        'Turno → inicio de triage': ('fecha_turno', 'triage_inicio'),
        'Turno → primera valoración': ('fecha_turno', 'primera_valoracion'),
        'Turno → egreso (episodios cerrados)': ('fecha_turno', 'egreso'),
    }
    tiempo = historico[['fecha_turno', 'dia']].copy()
    for etiqueta, (origen, destino) in pares.items():
        minutos = (historico[destino] - historico[origen]).dt.total_seconds() / 60
        tiempo[etiqueta] = minutos.where(minutos.ge(0))

    filas = []
    for etiqueta in pares:
        serie = tiempo[etiqueta].dropna()
        filas.append({
            'Intervalo': etiqueta,
            'Pares válidos': int(serie.count()),
            'Mediana · min': round(float(serie.median()), 1) if not serie.empty else None,
            'P90 · min': round(float(serie.quantile(.9)), 1) if not serie.empty else None,
        })
    mostrar_tabla(pd.DataFrame(filas), hide_index=True, width='stretch')

    tiempo['semana'] = tiempo.dia.dt.to_period('W').dt.start_time
    semanales = tiempo.groupby('semana')[[*pares.keys()]].median().reset_index()
    if not semanales.empty:
        st.plotly_chart(
            px.line(semanales, x='semana', y=list(pares.keys()), markers=True,
                    labels={'semana': 'Semana de inicio', 'value': 'Mediana · minutos',
                            'variable': 'Intervalo'},
                    title='Evolución semanal de la mediana de los tiempos registrados'),
            width='stretch',
        )

    triage_col = 'categoria_triage'
    if triage_col in historico.columns:
        triage = historico[triage_col].fillna('Sin clasificar').value_counts().rename_axis('Categoría').reset_index(name='Episodios')
        st.plotly_chart(
            px.bar(triage, x='Categoría', y='Episodios', text_auto=True,
                   category_orders={'Categoría': ['I', 'II', 'III', 'IV', 'V', 'Sin clasificar']},
                   title='Distribución histórica por categoría de triage'),
            width='stretch',
        )

    with st.expander('Interpretación y alcance'):
        st.markdown(
            '- La demanda por hora y día de semana suma los registros del período; no equivale a una tasa ajustada por día observado ni a una predicción.\n'
            '- El promedio diario divide los episodios entre todos los días calendario seleccionados, incluidos los días sin registros.\n'
            '- La evolución diaria puede reflejar variaciones del conjunto simulado, no una tendencia institucional.\n'
            '- Cada tiempo usa sus pares válidos; los datos ausentes, futuros o negativos se excluyen.\n'
            '- La mediana semanal puede ser inestable cuando hay pocos pares disponibles.\n'
            '- La ausencia de un evento registrado no demuestra que la atención no haya ocurrido.'
        )
        st.caption('Vista ejecutiva exploratoria basada en datos ficticios. No representa indicadores validados de una institución real.')
