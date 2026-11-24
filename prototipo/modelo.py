"""Motor local: fechas originales, cálculos reproducibles y vistas sin anticipar hitos."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FECHAS_E = ['fecha_turno','triage_inicio','triage_fin','admision_his','primera_valoracion','definicion_conducta','egreso']
FECHAS_O = ['fecha_solicitud','fecha_toma_o_inicio','fecha_resultado_disponible','fecha_resultado_revisado']
PARES = {'turno_triage':('fecha_turno','triage_inicio'), 'triage_medico':('triage_fin','primera_valoracion'),
         'turno_medico':('fecha_turno','primera_valoracion'), 'estancia':('fecha_turno','egreso'),
         'solicitud_resultado':('fecha_solicitud','fecha_resultado_disponible'),
         'resultado_revision':('fecha_resultado_disponible','fecha_resultado_revisado')}

def cargar(path=None):
    path = Path(path) if path else next(ROOT.glob('URGENTIA*.xlsx'))
    w = pd.read_excel(path, sheet_name=None)
    for sheet, cols in [('EPISODIOS',FECHAS_E),('ORDENES_DIAGNOSTICAS',FECHAS_O),('EVENTOS',['fecha_hora_evento']),('CAPACIDAD_SIMULADA',['fecha_hora_bloque'])]:
        for col in cols:
            w[sheet][col] = pd.to_datetime(w[sheet][col], errors='raise')
    # La hoja es opcional para conservar compatibilidad con la base actual.
    if 'VALORACIONES_MEDICAS' in w:
        requeridas = {'valoracion_id', 'episodio_id', 'fecha_hora_valoracion'}
        faltantes = requeridas.difference(w['VALORACIONES_MEDICAS'].columns)
        if faltantes:
            raise ValueError(f"VALORACIONES_MEDICAS no contiene las columnas requeridas: {sorted(faltantes)}")
        w['VALORACIONES_MEDICAS']['fecha_hora_valoracion'] = pd.to_datetime(
            w['VALORACIONES_MEDICAS']['fecha_hora_valoracion'], errors='raise'
        )
    return w


def valoraciones_al_corte(w, corte, ids=None):
    """Devuelve las valoraciones registradas hasta el corte.

    Si existe VALORACIONES_MEDICAS, usa sus registros 1:N por episodio.
    En la base actual, que no tiene esa hoja, expone únicamente la primera
    valoración disponible en EPISODIOS; no convierte Resultado revisado en
    una revaloración médica.
    """
    columnas = ['valoracion_id', 'episodio_id', 'fecha_hora_valoracion', 'tipo_valoracion']
    if 'VALORACIONES_MEDICAS' in w:
        v = w['VALORACIONES_MEDICAS'].copy()
        if 'tipo_valoracion' not in v.columns:
            v['tipo_valoracion'] = 'No especificado'
        v = v[v.fecha_hora_valoracion.le(corte)].copy()
        v = v[columnas]
    else:
        e = w['EPISODIOS'][['episodio_id', 'primera_valoracion']].copy()
        e = e[e.primera_valoracion.notna() & e.primera_valoracion.le(corte)]
        v = e.rename(columns={'primera_valoracion': 'fecha_hora_valoracion'})
        v['valoracion_id'] = 'VAL-INICIAL-' + v.episodio_id.astype(str)
        v['tipo_valoracion'] = 'Primera valoración (dato de EPISODIOS)'
        v = v[columnas]
    if ids is not None:
        v = v[v.episodio_id.isin(ids)]
    return v.sort_values(['episodio_id', 'fecha_hora_valoracion', 'valoracion_id']).reset_index(drop=True)


def ultima_valoracion(valoraciones, episodio_id):
    """Obtiene la valoración más reciente de un episodio, si existe."""
    v = valoraciones[valoraciones.episodio_id.eq(episodio_id)]
    if v.empty:
        return None
    return v.sort_values(['fecha_hora_valoracion', 'valoracion_id']).iloc[-1]

def corte_base(w):
    p = w['PARAMETROS']
    return pd.Timestamp(p.loc[p.iloc[:,0].eq('Marca de corte simulada')].iloc[0,1])

def minutos(a,b):
    return (b-a).dt.total_seconds()/60

def ordenes_al_corte(w,corte,ids=None):
    o=w['ORDENES_DIAGNOSTICAS'].copy()
    o=o[o.fecha_solicitud.le(corte)]
    if ids is not None: o=o[o.episodio_id.isin(ids)]
    for c in FECHAS_O: o.loc[o[c].gt(corte),c]=pd.NaT
    o['estado_corte']='Solicitada'
    o.loc[o.fecha_toma_o_inicio.notna(),'estado_corte']='En proceso'
    o.loc[o.fecha_resultado_disponible.notna(),'estado_corte']='Disponible sin revisión'
    o.loc[o.fecha_resultado_revisado.notna(),'estado_corte']='Revisada'
    e=w['EPISODIOS'].set_index('episodio_id')
    o['egreso_episodio']=o.episodio_id.map(e.egreso)
    o['episodio_cerrado']=o.egreso_episodio.le(corte)
    o['resultado_tras_egreso']=o.fecha_resultado_disponible.gt(o.egreso_episodio)
    o['revision_tras_egreso']=o.fecha_resultado_revisado.gt(o.egreso_episodio)
    o['edad_pendiente_min']=minutos(o.fecha_solicitud,pd.Series(corte,index=o.index))
    o['espera_revision_min']=minutos(o.fecha_resultado_disponible,pd.Series(corte,index=o.index))
    return o

def episodios_al_corte(w,corte):
    e=w['EPISODIOS'].copy()
    e=e[e.fecha_turno.le(corte)]
    for c in FECHAS_E: e.loc[e[c].gt(corte),c]=pd.NaT
    # La categoría sólo se conoce cuando finaliza su clasificación.
    e.loc[e.triage_fin.isna(),'categoria_triage']='Sin clasificar'
    e['estado_corte']=e.egreso.map(lambda x:'Cerrado' if pd.notna(x) else 'Abierto')
    e['etapa']='Espera de triage'
    e.loc[e.triage_inicio.notna(),'etapa']='En triage'
    e.loc[e.triage_fin.notna(),'etapa']='Espera de admisión / valoración'
    e.loc[e.admision_his.notna(),'etapa']='Espera de valoración'
    e.loc[e.primera_valoracion.notna(),'etapa']='Atención / seguimiento'
    o=ordenes_al_corte(w,corte,e.episodio_id)
    pendientes=o.loc[o.fecha_resultado_disponible.isna(),'episodio_id']
    revision=o.loc[o.fecha_resultado_disponible.notna() & o.fecha_resultado_revisado.isna(),'episodio_id']
    e.loc[e.episodio_id.isin(pendientes),'etapa']='Resultados pendientes'
    e.loc[e.episodio_id.isin(revision),'etapa']='Revisión pendiente'
    e.loc[e.definicion_conducta.notna() & ~e.episodio_id.isin(pendientes) & ~e.episodio_id.isin(revision),'etapa']='Conducta definida / seguimiento'
    e.loc[e.egreso.notna(),'etapa']='Egresado'
    # Únicamente al corte original se dispone del estado representativo del Excel.
    e['area_reportada']=e.area_actual_simulada if corte==corte_base(w) else 'No disponible para este corte'
    for name,(a,b) in list(PARES.items())[:4]: e[name]=minutos(e[a],e[b]).where(e[b].ge(e[a]))
    e['transcurrido_min']=minutos(e.fecha_turno,e.egreso.fillna(corte))
    e['espera_medico_activa_min']=minutos(e.triage_fin,pd.Series(corte,index=e.index)).where(e.primera_valoracion.isna())
    return e

def indicadores(e,o):
    result={'episodios':len(e),'abiertos':int(e.egreso.isna().sum()),'cerrados':int(e.egreso.notna().sum()),'ordenes':len(o),
            'sin_resultado':int(o.fecha_resultado_disponible.isna().sum()),
            'sin_revision':int((o.fecha_resultado_disponible.notna() & o.fecha_resultado_revisado.isna()).sum())}
    for name,(a,b) in PARES.items():
        d=e if a in e else o
        s=minutos(d[a],d[b]); s=s[s.ge(0)]
        result[name]={'n':int(s.count()),'media':None if s.empty else float(s.mean()),'p50':None if s.empty else float(s.median()),'p90':None if s.empty else float(s.quantile(.9))}
    ii=e[e.categoria_triage.eq('II') & e.triage_medico.notna()]
    result['II_n']=len(ii); result['II_mayor30']=int(ii.triage_medico.gt(30).sum())
    result['II_porcentaje_mayor30']=100*result['II_mayor30']/len(ii) if len(ii) else None
    return result

def alertas(e,o,corte,turno=30,medico=120,resultado=120,revision=30):
    rows=[]
    def add(eid,obj,motivo,valor,umbral,tipo):
        rows.append({'episodio_id':eid,'objeto':obj,'motivo':motivo,'minutos':round(float(valor),1),'referencia':str(umbral),'tipo':tipo})
    for _,r in e.iterrows():
        if pd.notna(r.egreso): continue
        if pd.isna(r.triage_inicio):
            n=(corte-r.fecha_turno).total_seconds()/60
            if n>turno: add(r.episodio_id,r.episodio_id,'Espera activa de triage',n,turno,'Umbral demo')
        if pd.notna(r.triage_fin) and pd.isna(r.primera_valoracion):
            n=(corte-r.triage_fin).total_seconds()/60
            if r.categoria_triage=='I': add(r.episodio_id,r.episodio_id,'Triage I sin valoración registrada: revisión inmediata',n,'Inmediata','Referencia normativa')
            elif r.categoria_triage=='II' and n>30: add(r.episodio_id,r.episodio_id,'Triage II: espera activa >30 min',n,30,'Referencia normativa')
            elif r.categoria_triage not in ['I','II'] and n>medico: add(r.episodio_id,r.episodio_id,'Espera activa de valoración III–V',n,medico,'Umbral demo')
    for _,r in o.iterrows():
        if pd.isna(r.fecha_resultado_disponible) and r.edad_pendiente_min>resultado:
            add(r.episodio_id,r.orden_id,'Sin resultado'+(' en episodio cerrado: validar datos' if r.episodio_cerrado else ''),r.edad_pendiente_min,resultado,'Calidad de datos' if r.episodio_cerrado else 'Umbral demo')
        elif pd.notna(r.fecha_resultado_disponible) and pd.isna(r.fecha_resultado_revisado) and r.espera_revision_min>revision:
            add(r.episodio_id,r.orden_id,'Resultado sin revisión'+(' en episodio cerrado: validar datos' if r.episodio_cerrado else ''),r.espera_revision_min,revision,'Calidad de datos' if r.episodio_cerrado else 'Umbral demo')
    return pd.DataFrame(rows,columns=['episodio_id','objeto','motivo','minutos','referencia','tipo'])
