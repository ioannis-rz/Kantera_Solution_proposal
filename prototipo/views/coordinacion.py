"""Vista Coordinación: seguimiento operativo, recorrido, órdenes y calidad."""

import json
import pandas as pd
import plotly.express as px
import streamlit as st

from modelo import PARES, ROOT, alertas
from views.directivos import render_agregados


def render(
    e, o, v, w, corte, k,
    umbral_turno, umbral_medico, umbral_resultado, umbral_revision,
    mostrar_tabla, render_kpi,
    agregar_senales_cercanas, preparar_senales_visibles, estilo_estado_visual,
):
    """Punto de entrada de Coordinación. Recibe datos y utilidades desde app.py."""
    tabs = st.tabs([
        'Operación',
        'Recorrido de un episodio',
        'Órdenes diagnósticas',
        'Indicadores y carga',
        'Calidad y alcance',
    ])

    with tabs[0]:
        st.subheader('Cola y episodios al corte')
        m1, m2, m3, m4, m5 = st.columns(5)
        render_kpi(m1, "Episodios ficticios", k["episodios"], "Cohorte filtrada", "neutral")
        render_kpi(m2, "Abiertos al corte", k["abiertos"], "Sin marca de egreso", "info")
        media = k["turno_triage"]["media"]
        render_kpi(
            m3,
            "Turno → triage · media",
            f"{media:.1f} min" if media is not None else "Sin pares",
            f"{k['turno_triage']['n']} pares válidos",
            "info",
        )
        render_kpi(
            m4, "Órdenes sin resultado", k["sin_resultado"],
            "Pendientes de disponibilidad", "warning" if k["sin_resultado"] else "neutral",
        )
        render_kpi(
            m5, "Disponibles sin revisión", k["sin_revision"],
            "Pendientes de revisión", "warning" if k["sin_revision"] else "neutral",
        )
        st.caption(
            f"Pares turno–triage: n={k['turno_triage']['n']}. Órdenes: n={len(o)}. "
            "Abiertos: sin marca de egreso al corte; no se imputan duraciones finales."
        )
        st.caption(
            f"Sin resultado: {int((o.fecha_resultado_disponible.isna() & o.episodio_cerrado).sum())} "
            "órdenes en episodios cerrados (revisión de datos) y "
            f"{int((o.fecha_resultado_disponible.isna() & ~o.episodio_cerrado).sum())} en abiertos."
        )
        mostrar_tabla(
            e[[
                'episodio_id', 'categoria_triage', 'estado_corte', 'etapa',
                'area_reportada', 'fecha_turno', 'transcurrido_min',
            ]],
            hide_index=True,
            width='stretch',
        )
        st.caption(
            'Etapa derivada: resume hitos y órdenes; no es ubicación física. Área reportada: '
            'fotografía original disponible sólo el 15/10 a las 00:00. Las valoraciones se '
            'consultan en su historial; los resultados revisados se mantienen como eventos '
            'diagnósticos independientes.'
        )
        st.subheader('Señales para revisión humana')
        alertas_base = alertas(
            e, o, corte,
            umbral_turno,
            umbral_medico,
            umbral_resultado,
            umbral_revision,
        )
        cercanas = agregar_senales_cercanas(
            e, o, corte,
            umbral_turno,
            umbral_medico,
            umbral_resultado,
            umbral_revision,
        )
        senales = pd.concat([alertas_base, cercanas], ignore_index=True)
        vista_senales = preparar_senales_visibles(senales)
        operativas = int(senales.tipo.ne('Calidad de datos').sum())
        calidad = int(senales.tipo.eq('Calidad de datos').sum())
        a1, a2 = st.columns(2)
        render_kpi(
            a1, 'Señales operativas', operativas,
            'Revisión humana requerida', 'critical' if operativas else 'neutral',
        )
        render_kpi(
            a2, 'Señales de calidad de datos', calidad,
            'Validar consistencia de registros', 'warning' if calidad else 'neutral',
        )
        st.markdown(
            '<span class="status-badge status-critical">EXCEDIDO</span> '
            '<span class="status-badge status-warning">PRÓXIMO AL UMBRAL</span> '
            '<span class="status-badge status-neutral">REVISAR DATOS</span>',
            unsafe_allow_html=True,
        )
        st.caption(
            '“Próximo” significa entre el 80% y el 100% del umbral configurado. '
            'Es una regla visual ilustrativa, no un umbral clínico.'
        )
        if vista_senales.empty:
            st.success('No hay señales que mostrar para esta cohorte y este corte.')
        else:
            mostrar_tabla(
                vista_senales.style.apply(estilo_estado_visual, subset=['Estado visual']),
                hide_index=True,
                width='stretch',
            )
        st.caption(
            'Cada fila es una señal por episodio o por orden; no equivale a pacientes únicos. '
            'No ordena prioridad clínica. Revisar fuente, confirmar con el equipo y registrar '
            'la gestión en el sistema autorizado.'
        )
        with st.expander('Demoras históricas de triage II'):
            mostrar_tabla(
                e[
                    e.categoria_triage.eq('II') & e.triage_medico.gt(30)
                ][[
                    'episodio_id', 'triage_fin', 'primera_valoracion',
                    'triage_medico', 'estado_corte',
                ]],
                hide_index=True,
                width='stretch',
            )

    with tabs[1]:
        st.subheader('Del turno al último hito registrado')
        cases = {
            'Selección libre': None,
            '1 · Demora: DEM-URG-00313': 'DEM-URG-00313',
            '2 · Imagen pendiente: DEM-URG-00085': 'DEM-URG-00085',
            '3 · Abierto: DEM-URG-00289': 'DEM-URG-00289',
            '4 · Revisión pendiente: DEM-URG-00223': 'DEM-URG-00223',
        }
        caso = st.selectbox('Casos de presentación', list(cases))
        busqueda = st.text_input(
            'Buscar episodio ficticio', placeholder='DEM-URG-00289'
        ).strip().upper()
        opciones = e.episodio_id.tolist()
        if cases[caso]:
            opciones = [x for x in opciones if x == cases[caso]]
        if busqueda:
            opciones = [x for x in opciones if busqueda in x]

        if not opciones:
            st.info('No hay episodios que coincidan con la búsqueda, el caso, los filtros y el corte.')
        else:
            eid = st.selectbox('Episodio', opciones)
            episodio = e[e.episodio_id.eq(eid)].iloc[0]
            st.markdown(
                f"**{eid}** · Triage {episodio.categoria_triage} · "
                f'**{episodio.estado_corte}** · {episodio.etapa}'
            )
            st.caption(
                f'Área reportada al corte original: {episodio.area_reportada}. '
                f'Tiempo desde turno hasta egreso/corte: {episodio.transcurrido_min:.0f} min.'
            )
            valoraciones_ep = v[v.episodio_id.eq(eid)].sort_values('fecha_hora_valoracion')
            st.subheader('Valoraciones médicas')
            if len(valoraciones_ep):
                ultima = valoraciones_ep.iloc[-1]
                render_kpi(
                    st,
                    'Última valoración registrada',
                    ultima.fecha_hora_valoracion.strftime('%d/%m/%Y %H:%M'),
                    str(ultima.tipo_valoracion),
                    'info',
                )
                mostrar_tabla(
                    valoraciones_ep[['fecha_hora_valoracion', 'tipo_valoracion']].rename(
                        columns={
                            'fecha_hora_valoracion': 'Fecha y hora',
                            'tipo_valoracion': 'Tipo de valoración',
                        }
                    ),
                    hide_index=True,
                    width='stretch',
                )
            else:
                st.info('No hay valoraciones médicas registradas hasta este corte.')

            eventos = w['EVENTOS']
            eventos = eventos[
                eventos.episodio_id.eq(eid)
                & eventos.fecha_hora_evento.le(corte)
            ].sort_values(['fecha_hora_evento', 'evento_id']).copy()
            fechas_primera = set(
                eventos.loc[
                    eventos.tipo_evento.eq('Primera valoración'),
                    'fecha_hora_evento',
                ]
            )
            valoraciones_extra = valoraciones_ep[
                ~valoraciones_ep.fecha_hora_valoracion.isin(fechas_primera)
            ].copy()
            if len(valoraciones_extra):
                valoraciones_extra['fecha_hora_evento'] = valoraciones_extra.fecha_hora_valoracion
                valoraciones_extra['tipo_evento'] = valoraciones_extra.tipo_valoracion
                valoraciones_extra['fase'] = 'Valoración médica'
                valoraciones_extra['evento_id'] = valoraciones_extra.valoracion_id
                valoraciones_extra['sistema_referencial'] = 'VALORACIONES_MEDICAS'
                eventos = pd.concat(
                    [
                        eventos,
                        valoraciones_extra[[
                            'fecha_hora_evento', 'tipo_evento', 'fase',
                            'evento_id', 'sistema_referencial',
                        ]],
                    ],
                    ignore_index=True,
                )
            eventos = eventos.sort_values(
                ['fecha_hora_evento', 'evento_id']
            ).reset_index(drop=True)
            fig = px.scatter(
                eventos,
                x='fecha_hora_evento',
                y='fase',
                color='fase',
                hover_name='tipo_evento',
                hover_data=['evento_id'],
                labels={'fecha_hora_evento': 'Hora simulada', 'fase': 'Etapa'},
                color_discrete_sequence=px.colors.qualitative.Safe,
            )
            fig.update_traces(marker_size=13)
            fig.update_layout(showlegend=False, height=340)
            st.plotly_chart(fig, width='stretch')
            eventos['min_desde_evento_anterior'] = (
                eventos.fecha_hora_evento.diff().dt.total_seconds() / 60
            )
            mostrar_tabla(
                eventos[[
                    'fecha_hora_evento', 'tipo_evento', 'fase',
                    'min_desde_evento_anterior', 'sistema_referencial',
                ]],
                hide_index=True,
                width='stretch',
            )
            st.caption(
                'Separación temporal entre registros consecutivos, no duración clínica de una '
                'actividad. Puede haber eventos paralelos. Los eventos «Resultado revisado» '
                'representan revisión de resultados diagnósticos y no se interpretan como una '
                'nueva valoración médica. EVENTOS no contiene orden_id; no se asignan sus '
                'hitos a una orden específica.'
            )
            spans = []
            for nombre, (inicio, fin) in list(PARES.items())[:4]:
                if pd.notna(episodio[inicio]) and pd.notna(episodio[fin]):
                    spans.append({
                        'Intervalo': nombre,
                        'Inicio': episodio[inicio],
                        'Fin': episodio[fin],
                        'Minutos observados': (
                            episodio[fin] - episodio[inicio]
                        ).total_seconds() / 60,
                    })
            mostrar_tabla(pd.DataFrame(spans), hide_index=True, width='stretch')
            ordenes_ep = o[o.episodio_id.eq(eid)]
            mostrar_tabla(
                ordenes_ep[[
                    'orden_id', 'tipo_orden', 'fecha_solicitud',
                    'fecha_resultado_disponible', 'fecha_resultado_revisado',
                    'estado_corte',
                ]],
                hide_index=True,
                width='stretch',
            )
            if episodio.estado_corte == 'Cerrado' and (
                ordenes_ep.fecha_resultado_disponible.isna().any()
                or ordenes_ep.revision_tras_egreso.any()
            ):
                st.warning(
                    'Hay pendientes o revisiones posteriores al egreso. Validar consistencia '
                    'y política de cierre; no inferir necesidad clínica ni mantener abierto '
                    'el episodio por esta regla.'
                )

    with tabs[2]:
        st.subheader('Solicitud, resultado y revisión son hitos distintos')
        tipos = st.multiselect('Tipo de orden', sorted(o.tipo_orden.unique()))
        estados = st.multiselect('Estado de la orden al corte', sorted(o.estado_corte.unique()))
        solo_abiertos = st.checkbox('Mostrar sólo órdenes de episodios abiertos', value=False)
        ordenes_filtradas = o.copy()
        if tipos:
            ordenes_filtradas = ordenes_filtradas[ordenes_filtradas.tipo_orden.isin(tipos)]
        if estados:
            ordenes_filtradas = ordenes_filtradas[ordenes_filtradas.estado_corte.isin(estados)]
        if solo_abiertos:
            ordenes_filtradas = ordenes_filtradas[~ordenes_filtradas.episodio_cerrado]
        mostrar_tabla(
            ordenes_filtradas[[
                'orden_id', 'episodio_id', 'tipo_orden', 'fecha_solicitud',
                'fecha_toma_o_inicio', 'fecha_resultado_disponible',
                'fecha_resultado_revisado', 'estado_corte', 'episodio_cerrado',
                'revision_tras_egreso',
            ]],
            hide_index=True,
            width='stretch',
        )
        st.caption(
            'Pendiente sin resultado: no tiene marca de disponibilidad al corte. '
            'Disponible sin revisión: tiene resultado, sin marca de revisión. '
            'Ninguno describe el contenido clínico del resultado.'
        )

    with tabs[3]:
        render_agregados(e, k, w, corte, mostrar_tabla)

    with tabs[4]:
        st.subheader('Qué está verificado y qué falta validar')
        ruta_auditoria = ROOT / 'analisis' / 'auditoria.json'
        audit = (
            json.loads(ruta_auditoria.read_text(encoding='utf-8'))
            if ruta_auditoria.exists() else None
        )
        st.markdown(
            '**Disponible:** lectura del Excel original, filtros, reproducción por corte, '
            'episodios, órdenes, indicadores, alertas y perfiles de contenido.\n\n'
            '**Futuro:** integración autorizada, identidad y permisos, auditoría de consultas, '
            'gestión persistente de alertas y preparación validada de reportes.\n\n'
            '**Pendiente:** alcance del tablero institucional existente, semántica de hitos, '
            'ANS, metas III–V, responsables y métodos de acceso a las fuentes.'
        )
        if audit:
            mostrar_tabla(pd.DataFrame(audit['contraste']), hide_index=True, width='stretch')
            st.warning(
                'El Excel promedia 360 diferencias fin triage–médico, incluidas 12 negativas '
                'de triage I: 91,89 min. Esta propuesta usa 348 pares no negativos: 95,16 min. '
                'La diferencia está documentada, sin corregir el archivo original.'
            )
            st.json(audit['controles'])
        st.markdown(
            '**Marco normativo al 10/11/2026:** Resolución 5596/2015 y Resolución 373/2026 '
            'como normas vigentes consultadas. Proyecto de modificación de la 373 en consulta '
            'del 6 al 13 de noviembre: propuesta, aún no norma aplicable. El demostrador no '
            'genera ni transmite un reporte PISIS y no certifica cumplimiento.'
        )
        st.caption(
            'Documentos completos, fórmulas, fuentes y brechas: '
            'documentacion/informe_tecnico.pdf. La selección de perfil no protege información; '
            'usar únicamente con la base ficticia autorizada.'
        )
