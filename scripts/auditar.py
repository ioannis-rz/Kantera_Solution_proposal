"""Auditoría de todas las filas del libro original, sin modificarlo."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'prototipo'))
from modelo import *

def ejecutar():
    w=cargar(); c=corte_base(w); e=w['EPISODIOS']; o=w['ORDENES_DIAGNOSTICAS']; v=w['EVENTOS']; cap=w['CAPACIDAD_SIMULADA']
    checks={}; findings={}
    for sheet,key in [('EPISODIOS','episodio_id'),('EVENTOS','evento_id'),('ORDENES_DIAGNOSTICAS','orden_id'),('CAPACIDAD_SIMULADA','bloque_id')]:
        d=w[sheet]; checks[f'{sheet}_llave_duplicada']=int(d[key].duplicated().sum()); checks[f'{sheet}_llave_nula']=int(d[key].isna().sum())
        checks[f'{sheet}_filas_duplicadas']=int(d.duplicated().sum())
    for name,d in [('EVENTOS',v),('ORDENES',o)]: checks[f'{name}_episodio_huerfano']=int((~d.episodio_id.isin(e.episodio_id)).sum())
    checks['triage_invalido']=int((~e.categoria_triage.isin(['I','II','III','IV','V'])).sum())
    for a,b in [('fecha_turno','triage_inicio'),('triage_inicio','triage_fin'),('triage_fin','admision_his'),('triage_fin','primera_valoracion'),('primera_valoracion','definicion_conducta'),('definicion_conducta','egreso')]: checks[f'episodios_{b}_antes_{a}']=int(e[b].lt(e[a]).sum())
    checks['valoracion_antes_admision']=int(e.primera_valoracion.lt(e.admision_his).sum())
    for a,b in zip(FECHAS_O,FECHAS_O[1:]): checks[f'ordenes_{b}_antes_{a}']=int(o[b].lt(o[a]).sum())
    for sheet,d,cols in [('EPISODIOS',e,FECHAS_E),('ORDENES',o,FECHAS_O),('EVENTOS',v,['fecha_hora_evento'])]:
        checks[sheet+'_fechas_despues_corte']=int(d[cols].gt(c).sum().sum())
    checks['estado_episodio_incoherente']=int((e.estado_episodio.eq('Cerrado')!=e.egreso.notna()).sum())
    expected=pd.Series('Solicitada',index=o.index); expected[o.fecha_toma_o_inicio.notna()]='En proceso'; expected[o.fecha_resultado_disponible.notna()]='Disponible'; expected[o.fecha_resultado_revisado.notna()]='Revisada'
    checks['estado_orden_incoherente']=int(expected.ne(o.estado_orden).sum())
    for name,col in [('turno_triage','min_turno_a_triage'),('triage_medico','min_fin_triage_a_medico'),('turno_medico','min_turno_a_medico'),('estancia','min_estancia_total'),('solicitud_resultado','min_solicitud_a_resultado'),('resultado_revision','min_resultado_a_revision')]:
        a,b=PARES[name]; d=e if a in e else o; calc=minutos(d[a],d[b]); checks['diferencias_'+col]=int((calc.sub(d[col]).abs().gt(1e-8) | calc.isna().ne(d[col].isna())).sum())
    # Un evento de orden no lleva orden_id: sólo es posible cotejar multiconjuntos por episodio, tipo y fecha.
    maps={'fecha_turno':'Turno generado','triage_inicio':'Triage iniciado','triage_fin':'Triage finalizado','admision_his':'Registro administrativo','primera_valoracion':'Primera valoración','definicion_conducta':'Conducta definida','egreso':'Egreso registrado'}
    maps_o=dict(zip(FECHAS_O,['Orden solicitada','Muestra o estudio iniciado','Resultado disponible','Resultado revisado']))
    from collections import Counter
    wanted=Counter()
    for d,mp in [(e,maps),(o,maps_o)]:
        for col,typ in mp.items():
            for _,r in d[d[col].notna()].iterrows(): wanted[(r.episodio_id,typ,r[col])]+=1
    actual=Counter(zip(v.episodio_id,v.tipo_evento,v.fecha_hora_evento))
    checks['eventos_faltantes_multiconjunto']=sum((wanted-actual).values()); checks['eventos_extra_multiconjunto']=sum((actual-wanted).values())
    vo=v.merge(e[['episodio_id','fecha_turno','egreso']],on='episodio_id',validate='many_to_one')
    checks['eventos_antes_turno']=int(vo.fecha_hora_evento.lt(vo.fecha_turno).sum())
    after=vo[vo.fecha_hora_evento.gt(vo.egreso)]
    checks['eventos_tras_egreso']=len(after); findings['eventos_tras_egreso']=after.to_dict('records')
    oc=ordenes_al_corte(w,c); closed_pending=oc[oc.episodio_cerrado & oc.fecha_resultado_disponible.isna()]
    checks['ordenes_sin_resultado_episodio_cerrado']=len(closed_pending)
    checks['resultados_tras_egreso']=int(oc.resultado_tras_egreso.sum()); checks['revisiones_tras_egreso']=int(oc.revision_tras_egreso.sum())
    findings['ordenes_sin_resultado_episodio_cerrado']=closed_pending.to_dict('records')
    findings['ordenes_tras_egreso']=oc[oc.resultado_tras_egreso|oc.revision_tras_egreso].to_dict('records')
    ec=episodios_al_corte(w,c); k=indicadores(ec,oc)
    rows=w['TABLERO_DEMO']; ref={str(r.iloc[0]):r.iloc[1] for _,r in rows.iterrows() if pd.notna(r.iloc[0])}
    mapping={'Episodios ficticios':k['episodios'],'Episodios abiertos en corte':k['abiertos'],'Episodios cerrados':k['cerrados'],'Órdenes ficticias':k['ordenes'],'Eventos trazables':len(v),'Triage II (registros)':k['II_n'],'Triage II con valoración >30 min (demo)':k['II_mayor30'],'Promedio de turno a triage (min)':k['turno_triage']['media'],'Promedio espera fin triage a médico (min)':k['triage_medico']['media']}
    contrast=[]
    for key,val in mapping.items():
        raw=e.min_fin_triage_a_medico.mean() if key=='Promedio espera fin triage a médico (min)' else val
        contrast.append({'indicador':key,'excel':ref[key],'reproducido_sin_excluir':float(raw),'valor_tablero_propuesto':float(val),'reproduccion_coincide':bool(abs(float(ref[key])-raw)<1e-8)})
    # Selección determinista sobre registros existentes.
    delay=e[e.categoria_triage.eq('II')].sort_values('min_fin_triage_a_medico',ascending=False).iloc[0]
    pending=oc[(~oc.episodio_cerrado)&oc.fecha_resultado_disponible.isna()].sort_values('fecha_solicitud').iloc[0]
    open_case=e[e.egreso.isna()].sort_values('fecha_turno').iloc[-1]
    cases={'demora':delay.episodio_id,'pendiente':pending.episodio_id,'orden_pendiente':pending.orden_id,'abierto':open_case.episodio_id}
    result={'corte':str(c),'filas':{s:len(d) for s,d in w.items()},'controles':checks,'faltantes':{s:{col:int(n) for col,n in d.isna().sum().items() if n} for s,d in w.items()},'indicadores':k,'contraste':contrast,'triage':e.categoria_triage.value_counts().to_dict(),'estados_orden':o.estado_orden.value_counts().to_dict(),'casos':cases,'hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in ROOT.glob('URGENTIA*') if p.is_file()}}
    (ROOT/'analisis/auditoria.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    (ROOT/'analisis/hallazgos_detalle.json').write_text(json.dumps(findings,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    pd.DataFrame(contrast).to_csv(ROOT/'analisis/contraste_tablero.csv',index=False,encoding='utf-8-sig')
    print(json.dumps(result,ensure_ascii=False,indent=2,default=str))
    for name,eid in cases.items():
        if name=='orden_pendiente':continue
        print(name,e[e.episodio_id.eq(eid)].to_string(index=False));print(o[o.episodio_id.eq(eid)].to_string(index=False))
    return result

if __name__=='__main__': ejecutar()
