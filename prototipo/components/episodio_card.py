"""Tarjeta visual de seguimiento de un episodio asistencial."""

import html

import pandas as pd
import streamlit as st


def _render_detalle(ordenes, valoraciones):
    st.markdown('**Órdenes diagnósticas**')
    if ordenes.empty:
        st.caption('Este episodio no tiene órdenes registradas al corte.')
    else:
        tabla = ordenes.sort_values('fecha_solicitud', ascending=False).copy()

        def fecha_compacta(valor, pendiente=False):
            if pd.isna(valor):
                return 'Pendiente' if pendiente else '—'
            return valor.strftime('%d/%m %H:%M')

        tabla = tabla[[
            'orden_id', 'tipo_orden', 'fecha_solicitud',
            'fecha_toma_o_inicio', 'fecha_resultado_disponible',
            'fecha_resultado_revisado', 'estado_corte'
        ]].rename(columns={
            'orden_id': 'ID',
            'tipo_orden': 'Orden',
            'fecha_solicitud': 'Solicitud',
            'fecha_toma_o_inicio': 'Toma / inicio',
            'fecha_resultado_disponible': 'Resultado',
            'fecha_resultado_revisado': 'Revisión',
            'estado_corte': 'Estado',
        })
        tabla['Solicitud'] = tabla['Solicitud'].map(lambda x: fecha_compacta(x))
        tabla['Toma / inicio'] = tabla['Toma / inicio'].map(lambda x: fecha_compacta(x))
        tabla['Resultado'] = tabla['Resultado'].map(lambda x: fecha_compacta(x, pendiente=True))
        tabla['Revisión'] = tabla['Revisión'].map(lambda x: fecha_compacta(x, pendiente=True))
        st.dataframe(tabla, hide_index=True, width='stretch')
        st.caption('Solicitud → toma / inicio → resultado disponible → revisión. “Pendiente” indica que no hay fecha registrada para ese hito al corte.')

    st.markdown('**Valoraciones médicas registradas**')
    if len(valoraciones):
        for _, valoracion in valoraciones.iloc[::-1].iterrows():
            st.markdown(
                f"- **{valoracion.fecha_hora_valoracion:%d/%m/%Y %H:%M}** "
                f'· {valoracion.tipo_valoracion}'
            )
    else:
        st.caption('No hay valoraciones médicas registradas hasta este corte.')


def render_episodio_card(
    episodio_id,
    episodio,
    ordenes,
    valoraciones,
    fecha_actividad,
    actividad,
    detalle_actividad,
    resumen,
):
    """Tarjeta de consulta de un episodio; no asigna prioridad clínica."""
    cerrado = episodio.estado_corte == 'Cerrado'
    sin_resultado = resumen['sin_resultado']
    sin_revision = resumen['sin_revision']
    ultima_valoracion = (
        valoraciones.sort_values('fecha_hora_valoracion').iloc[-1]
        if not valoraciones.empty else None
    )

    triage = str(episodio.categoria_triage)
    triage_colores = {
        'I': '#c62828', '1': '#c62828',
        'II': '#ef6c00', '2': '#ef6c00',
        'III': '#f9a825', '3': '#f9a825',
        'IV': '#2e7d32', '4': '#2e7d32',
        'V': '#757575', '5': '#757575',
    }
    color_triage = triage_colores.get(triage.upper(), '#64748b')
    color_estado = '#64748b' if cerrado else '#2563a6'
    etiqueta_estado = 'Cerrado' if cerrado else str(episodio.estado_corte)

    # No se asigna una key explícita al contenedor: Streamlit genera una
    # identidad interna y así evitamos colisiones entre tarjetas o reruns.
    with st.container(border=True):
        st.markdown(
            f"**{html.escape(str(episodio_id))}** "
            f"<span style='background:{color_triage};color:white;padding:3px 8px;"
            f"border-radius:12px;font-size:0.8em;font-weight:600;'>"
            f"Triaje {html.escape(triage)}</span> "
            f"<span style='background:{color_estado};color:white;padding:3px 8px;"
            f"border-radius:12px;font-size:0.8em;font-weight:600;'>"
            f"{html.escape(etiqueta_estado)}</span>",
            unsafe_allow_html=True,
        )
        if cerrado:
            st.caption('Episodio cerrado · consulta histórica')

        minutos_turno = episodio.transcurrido_min
        if pd.notna(minutos_turno):
            minutos_turno = max(0, int(minutos_turno))
            horas, minutos = divmod(minutos_turno, 60)
            tiempo_turno = f'{horas} h {minutos} min' if horas else f'{minutos} min'
        else:
            tiempo_turno = '—'
        st.caption(f'Tiempo desde el turno: **{tiempo_turno}**')

        st.markdown('**Elementos de seguimiento**')
        p1, p2 = st.columns(2)
        p1.metric('Órdenes sin resultado', len(sin_resultado))
        p2.metric('Resultados sin revisar', len(sin_revision))

        v_col, a_col = st.columns(2, gap="medium")

        with v_col:
            with st.container(border=True):
                st.markdown('**Última valoración médica**')
                if ultima_valoracion is not None:
                    st.caption('Registrada el')
                    st.markdown(
                        f"**{ultima_valoracion.fecha_hora_valoracion:%d/%m/%Y · %H:%M}**"
                    )
                    st.write(str(ultima_valoracion.tipo_valoracion))
                else:
                    st.caption('Sin valoración médica registrada al corte.')

        with a_col:
            with st.container(border=True):
                st.markdown('**Actividad reciente**')
                actividad_resumida = {
                    'Toma / inicio de orden': 'Inicio de una orden',
                    'Resultado disponible': 'Resultado disponible',
                    'Revisión de resultado': 'Resultado revisado',
                }.get(str(actividad), str(actividad))
                if fecha_actividad is not None:
                    st.write(actividad_resumida)
                    st.markdown(f"**{fecha_actividad:%d/%m/%Y · %H:%M}**")
                    if detalle_actividad and str(detalle_actividad) != str(actividad):
                        st.caption(str(detalle_actividad))
                else:
                    st.write(actividad_resumida or detalle_actividad or 'Sin actividad registrada al corte.')

        if resumen['total'] == 0:
            st.caption('No se identifican órdenes pendientes de resultado o revisión.')

        if cerrado and resumen['total']:
            st.warning(
                'Este episodio está cerrado, pero hay hitos de órdenes sin completar. '
                'Se muestran como posible revisión de calidad de datos, no como tareas '
                'asistenciales activas.'
            )

        with st.expander('Ver órdenes y valoraciones', expanded=False):
            _render_detalle(ordenes, valoraciones)
