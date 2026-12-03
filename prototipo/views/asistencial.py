"""Vista Asistencial: lista de trabajo por episodio y detalle bajo demanda."""

import pandas as pd
import streamlit as st

from modelo import episodios_al_corte, ordenes_al_corte, valoraciones_al_corte
from services.actividad_episodio import ultima_actividad, resumen_pendientes
from components.episodio_card import render_episodio_card


EPISODIOS_INICIALES = ['DEM-URG-00085', 'DEM-URG-00289', 'DEM-URG-00223']


def render(w, corte):
    """Punto de entrada de la vista Asistencial."""
    st.subheader('Episodios en seguimiento')
    st.caption(
        'Selección de sesión, no es una asignación. Los episodios fijados se conservan '
        'sólo durante esta sesión y se reinician al actualizar la página.'
    )

    episodios = episodios_al_corte(w, corte)
    ordenes = ordenes_al_corte(w, corte, episodios.episodio_id)
    valoraciones = valoraciones_al_corte(w, corte, episodios.episodio_id)
    ids_existentes = set(episodios.episodio_id)
    ids_abiertos = set(episodios.loc[episodios.estado_corte.eq('Abierto'), 'episodio_id'])

    if 'pins_guardados' not in st.session_state:
        st.session_state['pins_guardados'] = EPISODIOS_INICIALES.copy()

    pins_ausentes = [
        episodio_id for episodio_id in st.session_state['pins_guardados']
        if episodio_id not in ids_existentes
    ]
    opciones = sorted(
        ids_abiertos
        | (set(st.session_state['pins_guardados']) & ids_existentes)
    )

    # Sólo sincronizar el widget al cambiar el corte; no pisar la selección del usuario.
    if st.session_state.get('_pins_corte') != corte:
        st.session_state['pins_widget'] = [
            episodio_id for episodio_id in st.session_state['pins_guardados']
            if episodio_id in opciones
        ]
        st.session_state['_pins_corte'] = corte

    pins_visibles = st.multiselect(
        'Fijar episodios abiertos',
        options=opciones,
        key='pins_widget',
        help='Busca por identificador. Los episodios fijados que luego se cierren permanecen visibles.',
    )
    st.session_state['pins_guardados'] = list(dict.fromkeys(pins_visibles + pins_ausentes))

    if pins_ausentes:
        st.info(
            f'{len(pins_ausentes)} episodio(s) fijado(s) aún no existe(n) en este corte. '
            'Se oculta(n) temporalmente; la selección se conserva para cortes posteriores.'
        )

    seleccion = [episodio_id for episodio_id in pins_visibles if episodio_id in ids_existentes]
    if not seleccion:
        st.info(
            'No hay episodios fijados visibles en este corte. Selecciona uno o más '
            'episodios abiertos para construir la lista de trabajo.'
        )
        return

    st.markdown('### Episodios fijados')
    st.caption(
        'Resumen orientado a la revisión: categoría de triage, tiempo desde el turno, '
        'elementos pendientes y última actividad registrada. Los tiempos describen '
        'registros ficticios; no establecen prioridad clínica.'
    )

    eventos = w['EVENTOS'].copy()
    for eid in seleccion:
        episodio = episodios[episodios.episodio_id.eq(eid)].iloc[0]
        ordenes_ep = ordenes[ordenes.episodio_id.eq(eid)].copy()
        valoraciones_ep = valoraciones[
            valoraciones.episodio_id.eq(eid)
        ].sort_values('fecha_hora_valoracion')

        fecha, actividad, detalle = ultima_actividad(
            eid, eventos, ordenes_ep, valoraciones_ep, corte
        )
        resumen = resumen_pendientes(ordenes_ep)
        render_episodio_card(
            episodio_id=eid,
            episodio=episodio,
            ordenes=ordenes_ep,
            valoraciones=valoraciones_ep,
            fecha_actividad=fecha,
            actividad=actividad,
            detalle_actividad=detalle,
            resumen=resumen,
        )

    st.caption(
        'La información refleja únicamente hitos observables en los datos ficticios. '
        'No representa asignación institucional, priorización clínica ni sustitución '
        'de los sistemas autorizados.'
    )
