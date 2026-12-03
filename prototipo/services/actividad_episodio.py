"""Cálculos de actividad y seguimiento para episodios asistenciales.

Este módulo prepara datos; no contiene componentes de Streamlit.
"""

import pandas as pd


def ultima_actividad(episodio_id, eventos, ordenes, valoraciones, corte):
    """Devuelve (fecha, actividad, detalle) del hito más reciente al corte."""
    items = []

    eventos_ep = eventos[
        eventos.episodio_id.eq(episodio_id)
        & eventos.fecha_hora_evento.le(corte)
    ]

    for _, evento in eventos_ep.iterrows():
        items.append((
            evento.fecha_hora_evento,
            str(evento.tipo_evento),
            str(evento.fase),
        ))

    for _, valoracion in valoraciones.iterrows():
        duplicada = (
            eventos_ep.tipo_evento.eq('Primera valoración')
            & eventos_ep.fecha_hora_evento.eq(
                valoracion.fecha_hora_valoracion
            )
        ).any()
        if not duplicada:
            items.append((
                valoracion.fecha_hora_valoracion,
                str(valoracion.tipo_valoracion),
                'Valoración médica',
            ))

    hitos_orden = [
        ('fecha_solicitud', 'Orden solicitada', 'Solicitud'),
        ('fecha_toma_o_inicio', 'Toma / inicio de orden', 'Proceso'),
        ('fecha_resultado_disponible', 'Resultado disponible', 'Resultado'),
        ('fecha_resultado_revisado', 'Resultado revisado', 'Revisión'),
    ]

    for _, orden in ordenes.iterrows():
        for campo, etiqueta, fase in hitos_orden:
            fecha = orden[campo]
            if pd.notna(fecha) and fecha <= corte:
                items.append((
                    fecha,
                    etiqueta,
                    f'{orden.tipo_orden} · {orden.orden_id} · {fase}',
                ))

    if not items:
        return (
            None,
            'Sin actividad registrada',
            'No hay eventos disponibles para este episodio',
        )

    items.sort(key=lambda item: item[0])
    return items[-1]


def resumen_pendientes(ordenes):
    """Clasifica órdenes sin resultado y resultados sin revisión registrada."""
    sin_resultado = ordenes[ordenes.fecha_resultado_disponible.isna()]
    sin_revision = ordenes[
        ordenes.fecha_resultado_disponible.notna()
        & ordenes.fecha_resultado_revisado.isna()
    ]

    return {
        'sin_resultado': sin_resultado,
        'sin_revision': sin_revision,
        'total': len(sin_resultado) + len(sin_revision),
    }
