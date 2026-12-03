"""Aplicación principal de URGENTIA 360°.

Ejecutar desde la carpeta del proyecto:
    streamlit run app.py
"""

from datetime import datetime, time
import html

import pandas as pd
import streamlit as st

from modelo import (
    cargar,
    corte_base,
    episodios_al_corte,
    ordenes_al_corte,
    valoraciones_al_corte,
    indicadores,
)
from views import asistencial, coordinacion, directivos


# -----------------------------------------------------------------------------
# Configuración y estilos compartidos
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="URGENTIA 360° · Simulación",
    page_icon="◉",
    layout="wide",
)

st.markdown(
    """<style>
    .stApp {background:#f4f7fb;color:#172d43}
    h1,h2,h3 {color:#122c44}
    h2 {padding-bottom:8px;border-bottom:2px solid #dce8f0}
    h3 {margin-top:1.1rem}
    [data-testid="stMetric"] {background:#fff;border-radius:12px;padding:18px;border:1px solid #dce6ed}
    [data-testid="stMetricValue"] {color:#075985}
    .kpi-card {min-height:104px;padding:14px 17px 13px;border:1px solid #e5ebf0;
        border-radius:10px;background:#fff;box-shadow:0 1px 3px rgba(18,44,68,.045)}
    .kpi-top {display:flex;align-items:center;justify-content:space-between;gap:8px}
    .kpi-label {font-size:13px;font-weight:500;color:#667789;line-height:1.35}
    .kpi-indicator {width:9px;height:9px;border-radius:50%;background:#6b879b;flex:0 0 9px}
    .kpi-info .kpi-indicator {background:#3987b5}
    .kpi-warning .kpi-indicator {background:#d69a35}
    .kpi-critical .kpi-indicator {background:#c94b45}
    .kpi-neutral .kpi-indicator {background:#8795a1}
    .kpi-value {font-size:29px;font-weight:600;line-height:1.25;color:#263746;
        margin-top:9px;font-variant-numeric:tabular-nums}
    .kpi-foot {font-size:11px;color:#81909d;margin-top:3px;line-height:1.3}
    div[data-testid="stDataFrame"] {border:1px solid #d5e1e9;border-radius:10px;
        overflow:hidden;box-shadow:0 1px 4px rgba(18,44,68,.035);background:#fff}
    div[data-testid="stDataFrame"] [role="columnheader"] {background:#e8f0f5 !important;
        color:#183b55 !important;font-weight:700 !important}
    .eyebrow {color:#075985;font-weight:700;letter-spacing:1.5px;font-size:13px}
    .notice {border-left:5px solid #7A2E0E;padding:12px 18px;background:#FEF0C7;
        color:#344054;border-radius:6px;margin:12px 0 20px}
    .status-badge {display:inline-block;padding:4px 9px;border-radius:6px;font-size:12px;
        font-weight:700;letter-spacing:.25px;border:1px solid currentColor}
    .status-critical {background:#FEE4E2;color:#912018}
    .status-warning {background:#FEF0C7;color:#7A2E0E}
    .status-ok {background:#DCFCE7;color:#166534}
    .status-info {background:#E0F2FE;color:#075985}
    .status-neutral {background:#F2F4F7;color:#344054}
    .stTabs [data-baseweb="tab-list"] {gap:8px;border-bottom:1px solid #d7e2ea;padding:5px 5px 0}
    .stTabs [data-baseweb="tab"] {font-weight:600;color:#40586b !important;background:#eaf0f4;
        border:1px solid #d7e2ea;border-bottom:0;border-radius:8px 8px 0 0;
        padding:9px 15px;min-height:42px}
    .stTabs [data-baseweb="tab"][aria-selected="true"] {color:#123b59 !important;
        background:#fff !important;border-color:#b9cbd8;box-shadow:inset 0 3px 0 #2878a5}
    .stTabs [data-baseweb="tab"]:hover {background:#f7fafc;color:#123b59 !important}
    .stTabs [data-baseweb="tab"]:focus-visible,button:focus-visible,input:focus-visible {
        outline:3px solid #075985 !important;outline-offset:2px !important}
    footer {visibility:hidden}
    </style>""",
    unsafe_allow_html=True,
)


def render_kpi(container, label, value, detail="", tone="info"):
    """Renderiza una tarjeta KPI compartida por las vistas."""
    tone_class = tone if tone in {"neutral", "info", "warning", "critical"} else "info"
    safe_label = html.escape(str(label))
    safe_value = html.escape(str(value))
    safe_detail = html.escape(str(detail))
    container.markdown(
        f'<div class="kpi-card kpi-{tone_class}">'
        f'<div class="kpi-top"><div class="kpi-label">{safe_label}</div>'
        '<span class="kpi-indicator" aria-hidden="true"></span></div>'
        f'<div class="kpi-value">{safe_value}</div>'
        f'<div class="kpi-foot">{safe_detail or "&nbsp;"}</div>'
        '</div>',
        unsafe_allow_html=True,
    )


def mostrar_tabla(data, **kwargs):
    """Aplica formato común a las tablas sin alterar sus datos."""
    if isinstance(data, pd.DataFrame):
        data = data.style.set_table_styles(
            [
                {"selector": "th", "props": [
                    ("background-color", "#e8f0f5"), ("color", "#183b55"),
                    ("font-weight", "700"), ("border-bottom", "2px solid #c6d7e2"),
                    ("padding", "9px 10px"),
                ]},
                {"selector": "td", "props": [
                    ("padding", "8px 10px"), ("border-bottom", "1px solid #e8eef2"),
                ]},
                {"selector": "tbody tr:nth-child(even) td", "props": [
                    ("background-color", "#f5f8fa"),
                ]},
            ],
            overwrite=False,
        )
    st.dataframe(data, **kwargs)


def agregar_senales_cercanas(e, o, corte, turno, medico, resultado, revision):
    """Genera señales visuales al aproximarse a umbrales configurados."""
    filas = []

    def agregar(eid, objeto, motivo, minutos, umbral, tipo="Advertencia visual"):
        filas.append({
            "episodio_id": eid,
            "objeto": objeto,
            "motivo": motivo,
            "minutos": round(float(minutos), 1),
            "referencia": str(umbral),
            "tipo": tipo,
        })

    def cercano(valor, umbral):
        return umbral > 0 and 0.8 * umbral <= valor <= umbral

    for _, r in e.iterrows():
        if pd.notna(r.egreso):
            continue
        if pd.isna(r.triage_inicio):
            transcurrido = (corte - r.fecha_turno).total_seconds() / 60
            if cercano(transcurrido, turno):
                agregar(r.episodio_id, r.episodio_id,
                        "Espera de triage próxima al umbral", transcurrido, turno)
        elif pd.notna(r.triage_fin) and pd.isna(r.primera_valoracion):
            if r.categoria_triage == "I":
                continue
            umbral = 30 if r.categoria_triage == "II" else medico
            transcurrido = (corte - r.triage_fin).total_seconds() / 60
            if cercano(transcurrido, umbral):
                agregar(r.episodio_id, r.episodio_id,
                        "Espera de valoración próxima al umbral", transcurrido, umbral)

    for _, r in o.iterrows():
        if bool(r.episodio_cerrado):
            continue
        if pd.isna(r.fecha_resultado_disponible):
            transcurrido = float(r.edad_pendiente_min)
            if cercano(transcurrido, resultado):
                agregar(r.episodio_id, r.orden_id,
                        "Orden sin resultado próxima al umbral", transcurrido, resultado)
        elif pd.isna(r.fecha_resultado_revisado):
            transcurrido = float(r.espera_revision_min)
            if cercano(transcurrido, revision):
                agregar(r.episodio_id, r.orden_id,
                        "Resultado sin revisión próximo al umbral", transcurrido, revision)

    return pd.DataFrame(
        filas,
        columns=["episodio_id", "objeto", "motivo", "minutos", "referencia", "tipo"],
    )


def preparar_senales_visibles(senales):
    """Convierte los tipos internos en etiquetas legibles."""
    vista = senales.copy()
    if vista.empty:
        vista["Estado visual"] = pd.Series(dtype="object")
        return vista
    etiquetas = {
        "Umbral demo": "EXCEDIDO",
        "Referencia normativa": "REFERENCIA NORMATIVA",
        "Calidad de datos": "REVISAR DATOS",
        "Advertencia visual": "PRÓXIMO AL UMBRAL",
    }
    vista["Estado visual"] = vista.tipo.map(etiquetas).fillna("REVISAR")
    es_inmediata = vista.motivo.str.contains("Triage I", case=False, na=False)
    vista.loc[es_inmediata, "Estado visual"] = "REVISIÓN INMEDIATA"
    return vista


def estilo_estado_visual(columna):
    estilos = {
        "EXCEDIDO": "background-color:#FEE4E2;color:#912018;font-weight:700",
        "REFERENCIA NORMATIVA": "background-color:#FEE4E2;color:#912018;font-weight:700",
        "REVISIÓN INMEDIATA": "background-color:#FEE4E2;color:#912018;font-weight:700",
        "PRÓXIMO AL UMBRAL": "background-color:#FEF0C7;color:#7A2E0E;font-weight:700",
        "REVISAR DATOS": "background-color:#F2F4F7;color:#344054;font-weight:700",
        "REVISAR": "background-color:#E0F2FE;color:#075985;font-weight:700",
    }
    return [estilos.get(valor, "") for valor in columna]


# -----------------------------------------------------------------------------
# Datos y controles globales
# -----------------------------------------------------------------------------
@st.cache_data
def datos():
    return cargar()


w = datos()
limite = corte_base(w)

st.markdown(
    '<div class="eyebrow">EQUIPO GLOW · DEMOSTRADOR ACADÉMICO</div>',
    unsafe_allow_html=True,
)
st.title("URGENTIA 360°")
st.markdown("Seguimiento operativo desde el turno hasta el egreso")
st.markdown(
    '<div class="notice"><b>SIMULACIÓN · 100% DATOS FICTICIOS</b> — '
    'Sin conexión institucional. Las cifras no representan pacientes, capacidad '
    'ni desempeño de Keralty o Clínica Colsanitas.</div>',
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Vista de trabajo")
    rol = st.selectbox(
        "Perfil demostrativo",
        ["Coordinación", "Asistencial", "Directivos", "Acompañantes (concepto)"],
    )
    st.caption("Selección de contenido. No existe autenticación ni control de acceso real.")

    replay = st.checkbox("Reproducir un corte histórico", value=False)
    if replay:
        dia = st.date_input(
            "Fecha simulada",
            value=pd.Timestamp("2026-10-04").date(),
            min_value=pd.Timestamp("2026-10-01").date(),
            max_value=limite.date(),
        )
        hora = st.time_input("Hora simulada", value=time(15, 0), step=60)
        corte = min(pd.Timestamp(datetime.combine(dia, hora)), limite)
    else:
        corte = limite
    st.caption(f"Corte: {corte:%d/%m/%Y %H:%M} · hora local simulada (Bogotá).")

    st.divider()
    st.subheader("Umbrales de demostración")
    ut = st.number_input("Tiempo entre turno y triage · min", min_value=1, value=30, step=5)
    um = st.number_input("Espera médica triage III–V · min", min_value=1, value=120, step=5)
    ur = st.number_input("Orden sin resultado · min", min_value=1, value=120, step=5)
    uv = st.number_input("Resultado sin revisión · min", min_value=1, value=30, step=5)
    st.caption(
        "Son parámetros ilustrativos. Triage I: atención inmediata. "
        "II: referencia de 30 min desde clasificación, fija y separada del turno."
    )

# La vista de acompañantes es conceptual y no consulta episodios.
if rol == "Acompañantes (concepto)":
    st.subheader("Concepto de comunicación limitada")
    st.info(
        "Una implementación futura podría mostrar el turno autorizado y un mensaje "
        "general de orientación. Requiere consentimiento/base jurídica, validación "
        "de identidad y canal privado."
    )
    st.markdown(
        '**Mensaje propuesto:** «Su turno está registrado. Consulte al personal '
        'autorizado para orientación sobre el proceso». '
    )
    st.caption(
        "No se muestran historias, resultados, categoría de triage, nombres ni tiempos "
        "prometidos. Este concepto no consulta episodios."
    )
    st.stop()

# Filtros de cohorte compartidos por Coordinación y Directivos.
e_base = episodios_al_corte(w, corte)
with st.expander("Filtros de la cohorte", expanded=True):
    f1, f2, f3, f4 = st.columns([1, 1.4, 1, 1.6])
    tri = f1.multiselect("Triage", ["I", "II", "III", "IV", "V", "Sin clasificar"])
    etapas = f2.multiselect("Etapa derivada", sorted(e_base.etapa.unique()))
    estados = f3.multiselect("Estado", ["Abierto", "Cerrado"])
    fechas = f4.date_input(
        "Periodo de generación del turno",
        value=(pd.Timestamp("2026-10-01").date(), limite.date()),
        min_value=pd.Timestamp("2026-10-01").date(),
        max_value=limite.date(),
    )

    e = e_base.copy()
    if tri:
        e = e[e.categoria_triage.isin(tri)]
    if etapas:
        e = e[e.etapa.isin(etapas)]
    if estados:
        e = e[e.estado_corte.isin(estados)]
    if isinstance(fechas, (tuple, list)) and len(fechas) == 2:
        e = e[
            e.fecha_turno.ge(pd.Timestamp(fechas[0]))
            & e.fecha_turno.lt(pd.Timestamp(fechas[1]) + pd.Timedelta(days=1))
        ]

o = ordenes_al_corte(w, corte, e.episodio_id)
v = valoraciones_al_corte(w, corte, e.episodio_id)
k = indicadores(e, o)

# La vista Asistencial conserva su propia selección de episodios fijados y no
# hereda los filtros agregados, igual que en la versión previa del prototipo.
if rol == "Asistencial":
    asistencial.render(w, corte)
elif rol == "Directivos":
    st.caption(
        "Todos los indicadores y órdenes usan la cohorte filtrada por fecha del turno; "
        "sólo incluyen hitos ocurridos hasta el corte. Una orden puede quedar pendiente "
        "después del egreso y se muestra como revisión de datos."
    )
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
    directivos.render(e, k, w, corte, mostrar_tabla)
else:
    coordinacion.render(
        e, o, v, w, corte, k,
        ut, um, ur, uv,
        mostrar_tabla, render_kpi,
        agregar_senales_cercanas,
        preparar_senales_visibles,
        estilo_estado_visual,
    )
