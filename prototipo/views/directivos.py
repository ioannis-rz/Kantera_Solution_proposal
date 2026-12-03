"""Vista Directivos: indicadores y distribución agregada de la cohorte."""

import pandas as pd
import plotly.express as px
import streamlit as st

from modelo import PARES, ROOT


def render_agregados(e, k, w, corte, mostrar_tabla):
    """Renderiza los gráficos y métricas agregadas reutilizados por Coordinación."""
    a, b = st.columns(2)
    counts = e.groupby(['categoria_triage', 'estado_corte']).size().reset_index(name='Episodios')
    a.plotly_chart(
        px.bar(
            counts,
            x='categoria_triage',
            y='Episodios',
            color='estado_corte',
            color_discrete_sequence=['#0a8b8b', '#a6bacc'],
            labels={'categoria_triage': 'Categoría de triage', 'estado_corte': 'Estado'},
            title='Distribución de la cohorte sintética',
        ),
        width='stretch',
    )

    active = e[e.egreso.isna()].groupby('etapa').size().reset_index(name='Episodios abiertos')
    b.plotly_chart(
        px.bar(
            active,
            x='Episodios abiertos',
            y='etapa',
            orientation='h',
            color_discrete_sequence=['#0a8b8b'],
            labels={'etapa': 'Etapa derivada'},
            title='Dónde permanecen episodios abiertos',
        ),
        width='stretch',
    )

    labels = {
        'turno_triage': 'Turno → inicio triage',
        'triage_medico': 'Fin triage → médico (pares ≥0)',
        'turno_medico': 'Turno → médico',
        'estancia': 'Turno → egreso (cerrados)',
        'solicitud_resultado': 'Solicitud → resultado',
        'resultado_revision': 'Resultado → revisión',
    }
    metric_rows = [
        {'Intervalo': label, **k[name]}
        for name, label in labels.items()
    ]
    mostrar_tabla(
        pd.DataFrame(metric_rows).rename(
            columns={
                'n': 'Pares válidos n',
                'media': 'Media · min',
                'p50': 'P50 · min',
                'p90': 'P90 · min',
            }
        ),
        hide_index=True,
        width='stretch',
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
        px.bar(
            arrivals,
            x='fecha_turno',
            y='Turnos',
            color_discrete_sequence=['#315c83'],
            labels={'fecha_turno': 'Inicio del bloque simulado'},
        ),
        width='stretch',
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


def render(e, k, w, corte, mostrar_tabla):
    """Punto de entrada de la vista Directivos."""
    render_agregados(e, k, w, corte, mostrar_tabla)
    st.caption(
        'Vista agregada demostrativa. En producción la restricción debe aplicarse '
        'en servidor y requerir identidad institucional.'
    )
