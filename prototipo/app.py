"""Ejecutar: python -m streamlit run prototipo/app.py"""
import json
from datetime import datetime,time
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from modelo import *

st.set_page_config(page_title='URGENTIA 360° · Simulación',page_icon='◉',layout='wide')
# Paleta semántica: las combinaciones de texto/fondo superan 4.5:1 (WCAG AA).
COLORES = {
    'critico_fondo': '#FEE4E2', 'critico_texto': '#912018',
    'aviso_fondo': '#FEF0C7', 'aviso_texto': '#7A2E0E',
    'normal_fondo': '#DCFCE7', 'normal_texto': '#166534',
    'info_fondo': '#E0F2FE', 'info_texto': '#075985',
    'neutro_fondo': '#F2F4F7', 'neutro_texto': '#344054',
}

st.markdown('''<style>
.stApp {background:#f4f7fb;color:#172d43}
h1,h2,h3 {color:#122c44}
[data-testid="stMetric"] {background:#ffffff;border-radius:12px;padding:18px;border:1px solid #dce6ed}
[data-testid="stMetricValue"] {color:#075985}
.eyebrow {color:#075985;font-weight:700;letter-spacing:1.5px;font-size:13px}
.notice {border-left:5px solid #7A2E0E;padding:12px 18px;background:#FEF0C7;color:#344054;border-radius:6px;margin:12px 0 20px}
.status-badge {display:inline-block;padding:4px 9px;border-radius:6px;font-size:12px;
    font-weight:700;letter-spacing:.25px;border:1px solid currentColor}
.status-critical {background:#FEE4E2;color:#912018}
.status-warning {background:#FEF0C7;color:#7A2E0E}
.status-ok {background:#DCFCE7;color:#166534}
.status-info {background:#E0F2FE;color:#075985}
.status-neutral {background:#F2F4F7;color:#344054}
.stTabs [data-baseweb="tab"] {font-weight:600}
.stTabs [data-baseweb="tab"]:focus-visible, button:focus-visible, input:focus-visible {
    outline:3px solid #075985 !important; outline-offset:2px !important;
}
footer {visibility:hidden}
</style>''',unsafe_allow_html=True)

def agregar_senales_cercanas(e, o, corte, turno, medico, resultado, revision):
    """Crea avisos visuales al acercarse al umbral; no modifica los cálculos del modelo."""
    filas = []

    def agregar(eid, objeto, motivo, minutos, umbral, tipo='Advertencia visual'):
        filas.append({
            'episodio_id': eid, 'objeto': objeto, 'motivo': motivo,
            'minutos': round(float(minutos), 1), 'referencia': str(umbral), 'tipo': tipo
        })

    def cercano(valor, umbral):
        return umbral > 0 and 0.8 * umbral <= valor <= umbral

    for _, r in e.iterrows():
        if pd.notna(r.egreso):
            continue
        if pd.isna(r.triage_inicio):
            transcurrido = (corte - r.fecha_turno).total_seconds() / 60
            if cercano(transcurrido, turno):
                agregar(r.episodio_id, r.episodio_id, 'Espera de triage próxima al umbral', transcurrido, turno)
        elif pd.notna(r.triage_fin) and pd.isna(r.primera_valoracion):
            if r.categoria_triage == 'I':
                continue  # La referencia es inmediata; no aplica una banda de proximidad.
            umbral = 30 if r.categoria_triage == 'II' else medico
            transcurrido = (corte - r.triage_fin).total_seconds() / 60
            if cercano(transcurrido, umbral):
                agregar(r.episodio_id, r.episodio_id, 'Espera de valoración próxima al umbral',
                        transcurrido, umbral, 'Advertencia visual')

    for _, r in o.iterrows():
        if bool(r.episodio_cerrado):
            continue  # No presentar elementos de episodios cerrados como avisos operativos.
        if pd.isna(r.fecha_resultado_disponible):
            transcurrido = float(r.edad_pendiente_min)
            if cercano(transcurrido, resultado):
                agregar(r.episodio_id, r.orden_id, 'Orden sin resultado próxima al umbral',
                        transcurrido, resultado)
        elif pd.isna(r.fecha_resultado_revisado):
            transcurrido = float(r.espera_revision_min)
            if cercano(transcurrido, revision):
                agregar(r.episodio_id, r.orden_id, 'Resultado sin revisión próximo al umbral',
                        transcurrido, revision)

    return pd.DataFrame(filas, columns=['episodio_id', 'objeto', 'motivo', 'minutos', 'referencia', 'tipo'])


def preparar_senales_visibles(senales):
    """Añade etiquetas legibles; el color nunca es el único indicador."""
    vista = senales.copy()
    if vista.empty:
        vista['Estado visual'] = pd.Series(dtype='object')
        return vista
    etiquetas = {
        'Umbral demo': 'EXCEDIDO',
        'Referencia normativa': 'REFERENCIA NORMATIVA',
        'Calidad de datos': 'REVISAR DATOS',
        'Advertencia visual': 'PRÓXIMO AL UMBRAL',
    }
    vista['Estado visual'] = vista.tipo.map(etiquetas).fillna('REVISAR')
    # Triage I se comunica como revisión inmediata, no como demora cuantitativa.
    es_inmediata = vista.motivo.str.contains('Triage I', case=False, na=False)
    vista.loc[es_inmediata, 'Estado visual'] = 'REVISIÓN INMEDIATA'
    return vista


def estilo_estado_visual(columna):
    estilos = {
        'EXCEDIDO': 'background-color:#FEE4E2;color:#912018;font-weight:700',
        'REFERENCIA NORMATIVA': 'background-color:#FEE4E2;color:#912018;font-weight:700',
        'REVISIÓN INMEDIATA': 'background-color:#FEE4E2;color:#912018;font-weight:700',
        'PRÓXIMO AL UMBRAL': 'background-color:#FEF0C7;color:#7A2E0E;font-weight:700',
        'REVISAR DATOS': 'background-color:#F2F4F7;color:#344054;font-weight:700',
        'REVISAR': 'background-color:#E0F2FE;color:#075985;font-weight:700',
    }
    return [estilos.get(valor, '') for valor in columna]

@st.cache_data
def datos(): return cargar()
w=datos(); limite=corte_base(w)
st.markdown('<div class="eyebrow">EQUIPO GLOW · DEMOSTRADOR ACADÉMICO</div>',unsafe_allow_html=True)
st.title('URGENTIA 360°')
st.markdown('Seguimiento operativo desde el turno hasta el egreso')
st.markdown('<div class="notice"><b>SIMULACIÓN · 100% DATOS FICTICIOS</b> — Sin conexión institucional. Las cifras no representan pacientes, capacidad ni desempeño de Keralty o Clínica Colsanitas.</div>',unsafe_allow_html=True)

with st.sidebar:
    st.header('Vista de trabajo')
    rol=st.selectbox('Perfil demostrativo',['Coordinación','Asistencial','Directivos','Acompañantes (concepto)'])
    st.caption('Selección de contenido. No existe autenticación ni control de acceso real.')
    replay=st.checkbox('Reproducir un corte histórico',value=False)
    if replay:
        dia=st.date_input('Fecha simulada',value=pd.Timestamp('2026-10-04').date(),min_value=pd.Timestamp('2026-10-01').date(),max_value=limite.date())
        hora=st.time_input('Hora simulada',value=time(15,0),step=60)
        corte=min(pd.Timestamp(datetime.combine(dia,hora)),limite)
    else: corte=limite
    st.caption(f'Corte: {corte:%d/%m/%Y %H:%M} · hora local simulada (Bogotá).')
    st.divider()
    st.subheader('Umbrales de demostración')
    ut=st.number_input('Tiempo entre turno y triage · min',min_value=1,value=30,step=5)
    um=st.number_input('Espera médica triage III–V · min',min_value=1,value=120,step=5)
    ur=st.number_input('Orden sin resultado · min',min_value=1,value=120,step=5)
    uv=st.number_input('Resultado sin revisión · min',min_value=1,value=30,step=5)
    st.caption('Son parámetros ilustrativos. Triage I: atención inmediata. II: referencia de 30 min desde clasificación, fija y separada del turno.')

e=episodios_al_corte(w,corte)
if rol=='Acompañantes (concepto)':
    st.subheader('Concepto de comunicación limitada')
    st.info('Una implementación futura podría mostrar el turno autorizado y un mensaje general de orientación. Requiere consentimiento/base jurídica, validación de identidad y canal privado.')
    st.markdown('**Mensaje propuesto:** «Su turno está registrado. Consulte al personal autorizado para orientación sobre el proceso».')
    st.caption('No se muestran historias, resultados, categoría de triage, nombres ni tiempos prometidos. Este concepto no consulta episodios.')
    st.stop()

with st.expander('Filtros de la cohorte',expanded=True):
    f1,f2,f3,f4=st.columns([1,1.4,1,1.6])
    tri=f1.multiselect('Triage', ['I','II','III','IV','V','Sin clasificar'])
    etapas=f2.multiselect('Etapa derivada',sorted(e.etapa.unique()))
    estados=f3.multiselect('Estado', ['Abierto','Cerrado'])
    fechas=f4.date_input('Periodo de generación del turno',value=(pd.Timestamp('2026-10-01').date(),limite.date()),min_value=pd.Timestamp('2026-10-01').date(),max_value=limite.date())
    if tri: e=e[e.categoria_triage.isin(tri)]
    if etapas: e=e[e.etapa.isin(etapas)]
    if estados: e=e[e.estado_corte.isin(estados)]
    if isinstance(fechas,(tuple,list)) and len(fechas)==2:
        e=e[e.fecha_turno.ge(pd.Timestamp(fechas[0])) & e.fecha_turno.lt(pd.Timestamp(fechas[1])+pd.Timedelta(days=1))]
o=ordenes_al_corte(w,corte,e.episodio_id); v=valoraciones_al_corte(w,corte,e.episodio_id); k=indicadores(e,o)
if rol!='Asistencial':
    st.caption('Todos los indicadores y órdenes usan la cohorte filtrada por fecha del turno; sólo incluyen hitos ocurridos hasta el corte. Una orden puede quedar pendiente después del egreso y se muestra como revisión de datos.')
    m1,m2,m3,m4,m5=st.columns(5)
    m1.metric('Episodios ficticios',k['episodios']);m2.metric('Abiertos al corte',k['abiertos']);m3.metric('Turno → triage · media',f"{k['turno_triage']['media']:.1f} min" if k['turno_triage']['media'] is not None else 'Sin pares')
    m4.metric('Órdenes sin resultado',k['sin_resultado']);m5.metric('Disponibles sin revisión',k['sin_revision'])
    st.caption(f"Pares turno–triage: n={k['turno_triage']['n']}. Órdenes: n={len(o)}. Abiertos: sin marca de egreso al corte; no se imputan duraciones finales.")
    st.caption(f"Sin resultado: {int((o.fecha_resultado_disponible.isna() & o.episodio_cerrado).sum())} órdenes en episodios cerrados (revisión de datos) y {int((o.fecha_resultado_disponible.isna() & ~o.episodio_cerrado).sum())} en abiertos.")

def agregados():
    a,b=st.columns(2)
    counts=e.groupby(['categoria_triage','estado_corte']).size().reset_index(name='Episodios')
    a.plotly_chart(px.bar(counts,x='categoria_triage',y='Episodios',color='estado_corte',color_discrete_sequence=['#0a8b8b','#a6bacc'],labels={'categoria_triage':'Categoría de triage','estado_corte':'Estado'},title='Distribución de la cohorte sintética'),width='stretch')
    active=e[e.egreso.isna()].groupby('etapa').size().reset_index(name='Episodios abiertos')
    b.plotly_chart(px.bar(active,x='Episodios abiertos',y='etapa',orientation='h',color_discrete_sequence=['#0a8b8b'],labels={'etapa':'Etapa derivada'},title='Dónde permanecen episodios abiertos'),width='stretch')
    metric_rows=[]
    labels={'turno_triage':'Turno → inicio triage','triage_medico':'Fin triage → médico (pares ≥0)','turno_medico':'Turno → médico','estancia':'Turno → egreso (cerrados)','solicitud_resultado':'Solicitud → resultado','resultado_revision':'Resultado → revisión'}
    for name,label in labels.items():metric_rows.append({'Intervalo':label,**k[name]})
    st.dataframe(pd.DataFrame(metric_rows).rename(columns={'n':'Pares válidos n','media':'Media · min','p50':'P50 · min','p90':'P90 · min'}),hide_index=True,width='stretch')
    st.caption('Media = suma de intervalos / pares válidos. P90: cuantil lineal 0,90. Se excluyen marcas ausentes, futuras y diferencias negativas; no se reemplazan por cero. No sumar intervalos de órdenes paralelas.')
    st.info(f"Triage II: {k['II_mayor30']} de {k['II_n']} pares medidos superan 30 min entre fin de clasificación y primera valoración. Es una comparación descriptiva de datos ficticios, no certificación de cumplimiento.")
    negativos=w['EPISODIOS'][w['EPISODIOS'].episodio_id.isin(e.episodio_id)]
    negativos=negativos[negativos.primera_valoracion.lt(negativos.triage_fin) & negativos.triage_fin.le(corte)]
    if len(negativos): st.warning(f'{len(negativos)} pares tienen valoración antes de terminar triage (en la base completa, todos son categoría I). Se conservan en la línea de tiempo y se excluyen del promedio de espera no negativa; pueden representar atención simultánea y requieren validación del hito.')
    st.subheader('Carga por bloques de cuatro horas')
    arrivals=e.groupby(e.fecha_turno.dt.floor('4h')).size().rename('Turnos').reset_index()
    st.plotly_chart(px.bar(arrivals,x='fecha_turno',y='Turnos',color_discrete_sequence=['#315c83'],labels={'fecha_turno':'Inicio del bloque simulado'}),width='stretch')
    with st.expander('Capacidad inventada: sólo contexto exploratorio'):
        cap=w['CAPACIDAD_SIMULADA']; cap=cap[cap.fecha_hora_bloque.le(corte)]
        st.dataframe(cap,hide_index=True,width='stretch')
        st.caption('84 bloques hipotéticos de cuatro horas. No permiten estimar ocupación, productividad ni suficiencia de personal: faltan asignaciones y entradas/salidas de observación.')

if rol=='Directivos':
    agregados();st.caption('Vista agregada demostrativa. En producción la restricción debe aplicarse en servidor y requerir identidad institucional.');st.stop()

if rol=='Asistencial':
    st.subheader('Mis pendientes')
    st.caption('Selección de sesión, no es una asignación. Los episodios fijados se conservan sólo durante esta sesión y se reinician al actualizar la página.')

    e_sesion=episodios_al_corte(w,corte)
    o_sesion=ordenes_al_corte(w,corte,e_sesion.episodio_id)
    v_sesion=valoraciones_al_corte(w,corte,e_sesion.episodio_id)
    ids_existentes=set(e_sesion.episodio_id)
    ids_abiertos=set(e_sesion.loc[e_sesion.estado_corte.eq('Abierto'),'episodio_id'])
    iniciales=['DEM-URG-00085','DEM-URG-00289','DEM-URG-00223']
    if 'pins_guardados' not in st.session_state:
        st.session_state['pins_guardados']=[x for x in iniciales]
    pins_ausentes=[x for x in st.session_state['pins_guardados'] if x not in ids_existentes]
    opciones_pins=sorted(ids_abiertos | (set(st.session_state['pins_guardados']) & ids_existentes))
    # Sincronizar el valor del widget sólo cuando cambia el corte. Si se fuerza
    # en cada rerun, se sobrescribe la selección recién enviada por el usuario.
    if st.session_state.get('_pins_corte') != corte:
        st.session_state['pins_widget']=[x for x in st.session_state['pins_guardados'] if x in opciones_pins]
        st.session_state['_pins_corte']=corte
    pins_visibles=st.multiselect('Fijar episodios abiertos',options=opciones_pins,key='pins_widget',
        help='Busca por identificador. Los episodios fijados que luego se cierren permanecen visibles.')
    st.session_state['pins_guardados']=list(dict.fromkeys(pins_visibles+pins_ausentes))
    if pins_ausentes:
        st.info(f"{len(pins_ausentes)} episodio(s) fijado(s) aún no existe(n) en este corte. Se oculta(n) temporalmente; la selección se conserva para cortes posteriores.")

    seleccion=[x for x in pins_visibles if x in ids_existentes]
    if seleccion:
        resumen_fijados=e_sesion[e_sesion.episodio_id.isin(seleccion)][['episodio_id','estado_corte']].copy()
        resumen_fijados=resumen_fijados.rename(columns={'episodio_id':'Episodio','estado_corte':'Estado'})
        st.dataframe(resumen_fijados,hide_index=True,width='stretch')
    if not seleccion:
        st.info('No hay episodios fijados visibles en este corte. Selecciona uno o más episodios abiertos para construir la lista de trabajo.')
        st.stop()

    filas=[]
    for eid in seleccion:
        ep=e_sesion[e_sesion.episodio_id.eq(eid)].iloc[0]
        cerr=ep.estado_corte=='Cerrado'
        if v_sesion[v_sesion.episodio_id.eq(eid)].empty:
            inicio=ep.triage_fin if pd.notna(ep.triage_fin) else ep.fecha_turno
            filas.append({'episodio_id':eid,'pendiente':'Sin valoración médica registrada','objeto':eid,
                'desde':inicio,'edad_min':max(0,(corte-inicio).total_seconds()/60),'cerrado':cerr})
        oo_ep=o_sesion[o_sesion.episodio_id.eq(eid)]
        for _,ordr in oo_ep.iterrows():
            if pd.isna(ordr.fecha_resultado_disponible):
                inicio=ordr.fecha_solicitud
                filas.append({'episodio_id':eid,'pendiente':'Orden sin resultado','objeto':ordr.orden_id,
                    'desde':inicio,'edad_min':max(0,(corte-inicio).total_seconds()/60),'cerrado':cerr})
            elif pd.isna(ordr.fecha_resultado_revisado):
                inicio=ordr.fecha_resultado_disponible
                filas.append({'episodio_id':eid,'pendiente':'Resultado sin revisión','objeto':ordr.orden_id,
                    'desde':inicio,'edad_min':max(0,(corte-inicio).total_seconds()/60),'cerrado':cerr})

    pendientes=pd.DataFrame(filas,columns=['episodio_id','pendiente','objeto','desde','edad_min','cerrado'])
    accionables=pendientes[~pendientes.cerrado].sort_values('edad_min',ascending=False) if len(pendientes) else pendientes
    calidad=pendientes[pendientes.cerrado].sort_values('edad_min',ascending=False) if len(pendientes) else pendientes
    st.caption('Orden por antigüedad, no prioridad clínica.')
    if len(accionables):
        vista=accionables[['episodio_id','pendiente','objeto','desde','edad_min']].copy()
        vista['edad_min']=vista.edad_min.round(0).astype(int)
        st.dataframe(vista.rename(columns={'desde':'Pendiente desde','edad_min':'Antigüedad · min'}),hide_index=True,width='stretch')
    else:
        st.success('No hay pendientes accionables en los episodios fijados visibles.')

    if len(calidad):
        with st.expander(f'Revisión de datos en episodios cerrados · {calidad.episodio_id.nunique()} episodio(s)'):
            vista=calidad[['episodio_id','pendiente','objeto','desde','edad_min']].copy()
            vista['edad_min']=vista.edad_min.round(0).astype(int)
            st.dataframe(vista.rename(columns={'desde':'Pendiente desde','edad_min':'Antigüedad · min'}),hide_index=True,width='stretch')
            st.caption('Estos elementos se presentan como revisión de calidad de datos; no son tareas asistenciales activas.')

    st.subheader('Cadena de órdenes por episodio')
    for eid in seleccion:
        ep=e_sesion[e_sesion.episodio_id.eq(eid)].iloc[0]
        oo_ep=o_sesion[o_sesion.episodio_id.eq(eid)].copy()
        estado='Cerrado' if ep.estado_corte=='Cerrado' else 'Abierto'
        with st.expander(f"{eid} · {estado} · {len(oo_ep)} orden(es)",expanded=False):
            v_ep=v_sesion[v_sesion.episodio_id.eq(eid)].sort_values('fecha_hora_valoracion')
            if len(v_ep):
                ultima=v_ep.iloc[-1]
                st.markdown(f"**Última valoración:** {ultima.fecha_hora_valoracion:%d/%m/%Y %H:%M} · {ultima.tipo_valoracion}")
                st.dataframe(v_ep[['fecha_hora_valoracion','tipo_valoracion']].rename(columns={'fecha_hora_valoracion':'Fecha y hora','tipo_valoracion':'Tipo de valoración'}),hide_index=True,width='stretch')
            else:
                st.info('No hay valoraciones médicas registradas hasta este corte.')
            st.caption('La valoración más reciente se destaca para la consulta asistencial; el historial conserva todos los registros disponibles.')
            st.caption('Solicitud → toma/inicio → resultado disponible → resultado revisado. Los hitos se muestran por orden; no se infiere una relación con eventos que no contienen orden_id.')
            if len(oo_ep):
                columnas=['orden_id','tipo_orden','fecha_solicitud','fecha_toma_o_inicio','fecha_resultado_disponible','fecha_resultado_revisado','estado_corte']
                st.dataframe(oo_ep[columnas].rename(columns={'orden_id':'Orden','tipo_orden':'Tipo','fecha_solicitud':'Solicitud','fecha_toma_o_inicio':'Toma / inicio','fecha_resultado_disponible':'Resultado disponible','fecha_resultado_revisado':'Resultado revisado','estado_corte':'Estado'}),hide_index=True,width='stretch')
            else:
                st.caption('Este episodio no tiene órdenes registradas al corte.')

    st.caption('La lista usa hitos observables al corte simulado. No representa asignación institucional, priorización clínica ni sustitución de los sistemas autorizados.')
    st.stop()

tabs=st.tabs(['Operación','Recorrido de un episodio','Órdenes diagnósticas','Indicadores y carga','Calidad y alcance'])
with tabs[0]:
    st.subheader('Cola y episodios al corte')
    st.dataframe(e[['episodio_id','categoria_triage','estado_corte','etapa','area_reportada','fecha_turno','transcurrido_min']],hide_index=True,width='stretch')
    st.caption('Etapa derivada: resume hitos y órdenes; no es ubicación física. Área reportada: fotografía original disponible sólo el 15/10 a las 00:00. Las valoraciones se consultan en su historial; los resultados revisados se mantienen como eventos diagnósticos independientes.')
    st.subheader('Señales para revisión humana')
    al=alertas(e,o,corte,ut,um,ur,uv)
    cercanas=agregar_senales_cercanas(e,o,corte,ut,um,ur,uv)
    senales=pd.concat([al,cercanas],ignore_index=True)
    vista_senales=preparar_senales_visibles(senales)
    operativas=int((senales.tipo.ne('Calidad de datos')).sum())
    calidad=int(senales.tipo.eq('Calidad de datos').sum())
    a1,a2=st.columns(2)
    a1.metric('Señales operativas',operativas)
    a2.metric('Señales de calidad de datos',calidad)
    st.markdown(
        '<span class="status-badge status-critical">EXCEDIDO</span> '
        '<span class="status-badge status-warning">PRÓXIMO AL UMBRAL</span> '
        '<span class="status-badge status-neutral">REVISAR DATOS</span>',
        unsafe_allow_html=True
    )
    st.caption('“Próximo” significa entre el 80% y el 100% del umbral configurado. Es una regla visual ilustrativa, no un umbral clínico.')
    if vista_senales.empty:
        st.success('No hay señales que mostrar para esta cohorte y este corte.')
    else:
        st.dataframe(
            vista_senales.style.apply(estilo_estado_visual, subset=['Estado visual']),
            hide_index=True, width='stretch'
        )
    st.caption('Cada fila es una señal por episodio o por orden; no equivale a pacientes únicos. No ordena prioridad clínica. Revisar fuente, confirmar con el equipo y registrar la gestión en el sistema autorizado.')
    with st.expander('Demoras históricas de triage II'):
        st.dataframe(e[e.categoria_triage.eq('II') & e.triage_medico.gt(30)][['episodio_id','triage_fin','primera_valoracion','triage_medico','estado_corte']],hide_index=True,width='stretch')

with tabs[1]:
    st.subheader('Del turno al último hito registrado')
    cases={'Selección libre':None,'1 · Demora: DEM-URG-00313':'DEM-URG-00313','2 · Imagen pendiente: DEM-URG-00085':'DEM-URG-00085','3 · Abierto: DEM-URG-00289':'DEM-URG-00289','4 · Revisión pendiente: DEM-URG-00223':'DEM-URG-00223'}
    caso=st.selectbox('Casos de presentación',list(cases))
    search=st.text_input('Buscar episodio ficticio',placeholder='DEM-URG-00289').strip().upper()
    options=e.episodio_id.tolist()
    if cases[caso]: options=[x for x in options if x==cases[caso]]
    if search: options=[x for x in options if search in x]
    if not options: st.info('No hay episodios que coincidan con la búsqueda, el caso, los filtros y el corte.')
    else:
        eid=st.selectbox('Episodio',options); r=e[e.episodio_id.eq(eid)].iloc[0]
        st.markdown(f"**{eid}** · Triage {r.categoria_triage} · **{r.estado_corte}** · {r.etapa}")
        st.caption(f"Área reportada al corte original: {r.area_reportada}. Tiempo desde turno hasta egreso/corte: {r.transcurrido_min:.0f} min.")
        v_ep=v[v.episodio_id.eq(eid)].sort_values('fecha_hora_valoracion')
        st.subheader('Valoraciones médicas')
        if len(v_ep):
            ultima=v_ep.iloc[-1]
            st.metric('Última valoración registrada',ultima.fecha_hora_valoracion.strftime('%d/%m/%Y %H:%M'))
            st.dataframe(v_ep[['fecha_hora_valoracion','tipo_valoracion']].rename(columns={'fecha_hora_valoracion':'Fecha y hora','tipo_valoracion':'Tipo de valoración'}),hide_index=True,width='stretch')
        else:
            st.info('No hay valoraciones médicas registradas hasta este corte.')
        ev=w['EVENTOS']; ev=ev[ev.episodio_id.eq(eid) & ev.fecha_hora_evento.le(corte)].sort_values(['fecha_hora_evento','evento_id']).copy()
        # Incorpora al recorrido las valoraciones adicionales de la hoja dedicada.
        # La primera valoración derivada de EPISODIOS ya suele estar en EVENTOS;
        # se evita duplicarla cuando coincide exactamente en fecha y hora.
        fechas_primera=set(ev.loc[ev.tipo_evento.eq('Primera valoración'),'fecha_hora_evento'])
        v_extra=v_ep[~v_ep.fecha_hora_valoracion.isin(fechas_primera)].copy()
        if len(v_extra):
            v_extra['fecha_hora_evento']=v_extra.fecha_hora_valoracion
            v_extra['tipo_evento']=v_extra.tipo_valoracion
            v_extra['fase']='Valoración médica'
            v_extra['evento_id']=v_extra.valoracion_id
            v_extra['sistema_referencial']='VALORACIONES_MEDICAS'
            ev=pd.concat([ev,v_extra[['fecha_hora_evento','tipo_evento','fase','evento_id','sistema_referencial']]],ignore_index=True)
        ev=ev.sort_values(['fecha_hora_evento','evento_id']).reset_index(drop=True)
        fig=px.scatter(ev,x='fecha_hora_evento',y='fase',color='fase',hover_name='tipo_evento',hover_data=['evento_id'],labels={'fecha_hora_evento':'Hora simulada','fase':'Etapa'},color_discrete_sequence=px.colors.qualitative.Safe)
        fig.update_traces(marker_size=13);fig.update_layout(showlegend=False,height=340)
        st.plotly_chart(fig,width='stretch')
        ev=ev.copy();ev['min_desde_evento_anterior']=ev.fecha_hora_evento.diff().dt.total_seconds()/60
        st.dataframe(ev[['fecha_hora_evento','tipo_evento','fase','min_desde_evento_anterior','sistema_referencial']],hide_index=True,width='stretch')
        st.caption('Separación temporal entre registros consecutivos, no duración clínica de una actividad. Puede haber eventos paralelos. Los eventos «Resultado revisado» representan revisión de resultados diagnósticos y no se interpretan como una nueva valoración médica. EVENTOS no contiene orden_id; no se asignan sus hitos a una orden específica.')
        spans=[]
        for name,(a,b) in list(PARES.items())[:4]:
            if pd.notna(r[a]) and pd.notna(r[b]):spans.append({'Intervalo':name,'Inicio':r[a],'Fin':r[b],'Minutos observados':(r[b]-r[a]).total_seconds()/60})
        st.dataframe(pd.DataFrame(spans),hide_index=True,width='stretch')
        oo=o[o.episodio_id.eq(eid)]
        st.dataframe(oo[['orden_id','tipo_orden','fecha_solicitud','fecha_resultado_disponible','fecha_resultado_revisado','estado_corte']],hide_index=True,width='stretch')
        if r.estado_corte=='Cerrado' and (oo.fecha_resultado_disponible.isna().any() or oo.revision_tras_egreso.any()):st.warning('Hay pendientes o revisiones posteriores al egreso. Validar consistencia y política de cierre; no inferir necesidad clínica ni mantener abierto el episodio por esta regla.')

with tabs[2]:
    st.subheader('Solicitud, resultado y revisión son hitos distintos')
    tip=st.multiselect('Tipo de orden',sorted(o.tipo_orden.unique()))
    status=st.multiselect('Estado de la orden al corte',sorted(o.estado_corte.unique()))
    closed=st.checkbox('Mostrar sólo órdenes de episodios abiertos',value=False)
    oo=o.copy()
    if tip:oo=oo[oo.tipo_orden.isin(tip)]
    if status:oo=oo[oo.estado_corte.isin(status)]
    if closed:oo=oo[~oo.episodio_cerrado]
    st.dataframe(oo[['orden_id','episodio_id','tipo_orden','fecha_solicitud','fecha_toma_o_inicio','fecha_resultado_disponible','fecha_resultado_revisado','estado_corte','episodio_cerrado','revision_tras_egreso']],hide_index=True,width='stretch')
    st.caption('Pendiente sin resultado: no tiene marca de disponibilidad al corte. Disponible sin revisión: tiene resultado, sin marca de revisión. Ninguno describe el contenido clínico del resultado.')

with tabs[3]:agregados()
with tabs[4]:
    st.subheader('Qué está verificado y qué falta validar')
    audit=json.loads((ROOT/'analisis/auditoria.json').read_text(encoding='utf-8')) if (ROOT/'analisis/auditoria.json').exists() else None
    st.markdown('**Disponible:** lectura del Excel original, filtros, reproducción por corte, episodios, órdenes, indicadores, alertas y perfiles de contenido.\n\n**Futuro:** integración autorizada, identidad y permisos, auditoría de consultas, gestión persistente de alertas y preparación validada de reportes.\n\n**Pendiente:** alcance del tablero institucional existente, semántica de hitos, ANS, metas III–V, responsables y métodos de acceso a las fuentes.')
    if audit:
        st.dataframe(pd.DataFrame(audit['contraste']),hide_index=True,width='stretch')
        st.warning('El Excel promedia 360 diferencias fin triage–médico, incluidas 12 negativas de triage I: 91,89 min. Esta propuesta usa 348 pares no negativos: 95,16 min. La diferencia está documentada, sin corregir el archivo original.')
        st.json(audit['controles'])
    st.markdown('**Marco normativo al 10/11/2026:** Resolución 5596/2015 y Resolución 373/2026 como normas vigentes consultadas. Proyecto de modificación de la 373 en consulta del 6 al 13 de noviembre: propuesta, aún no norma aplicable. El demostrador no genera ni transmite un reporte PISIS y no certifica cumplimiento.')
    st.caption('Documentos completos, fórmulas, fuentes y brechas: documentacion/informe_tecnico.pdf. La selección de perfil no protege información; usar únicamente con la base ficticia autorizada.')