"""Genera evidencia final de archivos, dimensiones, fuentes y pruebas."""
import sys,json,hashlib,subprocess,unittest
from pathlib import Path
import pymupdf as fitz
from pptx import Presentation
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'prototipo'))
from modelo import *

def main():
    audit=json.loads((ROOT/'analisis/auditoria.json').read_text(encoding='utf-8'))
    assert all(x['reproduccion_coincide'] for x in audit['contraste'])
    for name,sha in audit['hashes'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha
    expected={'documentacion/resumen_ejecutivo.pdf':2,'documentacion/informe_tecnico.pdf':14,'presentacion/presentacion_urgentia.pdf':8}
    pages={};outside=[]
    for rel,n in expected.items():
        d=fitz.open(ROOT/rel);assert len(d)==n,(rel,len(d));pages[rel]=len(d)
        for i,p in enumerate(d):
            assert len(p.get_text().strip())>80,(rel,i)
            for block in p.get_text('dict')['blocks']:
                if block.get('type')!=0:continue
                x0,y0,x1,y1=block['bbox']
                if x0<-1 or y0<-1 or x1>p.rect.width+1 or y1>p.rect.height+1:outside.append({'archivo':rel,'pagina':i+1,'bbox':block['bbox']})
        d.close()
    assert not outside,outside
    deck=Presentation(ROOT/'presentacion/presentacion_urgentia.pptx')
    assert len(deck.slides)==8
    assert all(s.has_notes_slide and len(s.notes_slide.notes_text_frame.text)>100 for s in deck.slides)
    pp=(ROOT/'analisis/revision_powerpoint.txt').read_text(encoding='utf-8-sig')
    assert 'Sin desbordamientos' in pp
    suite=unittest.defaultTestLoader.discover(str(ROOT/'pruebas'))
    import io
    log=io.StringIO();test=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    assert test.wasSuccessful()
    (ROOT/'analisis/pruebas_motor.txt').write_text(log.getvalue(),encoding='utf-8')
    interface=json.loads((ROOT/'analisis/prueba_interfaz.json').read_text(encoding='utf-8'))
    w=cargar(); c=corte_base(w);e=episodios_al_corte(w,c);o=ordenes_al_corte(w,c)
    result={'fecha_referencia':'2026-11-10','originales_sin_cambios':True,'paginas_pdf':pages,'diapositivas_editables':len(deck.slides),'notas_presentador':True,'apertura_y_exportacion_powerpoint':pp.strip(),'bloques_fuera_pagina':outside,'pruebas_motor':{'ejecutadas':test.testsRun,'fallos':len(test.failures),'errores':len(test.errors)},'comprobaciones_interfaz':interface,'contraste_tablero':'9/9 valores originales reproducidos; media no negativa informada por separado','indicadores':indicadores(e,o),'limitaciones':['Sin integración institucional, permisos reales o ANS aprobados','Sin validación con usuarios clínicos ni medición de impacto','No genera ni transmite reporte PISIS','Observación sin hitos propios; EVENTOS sin orden_id']}
    (ROOT/'analisis/verificacion_final.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
    files={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for folder in ['documentacion','presentacion','prototipo','pruebas','scripts'] for p in (ROOT/folder).rglob('*') if p.is_file() and p.suffix not in ['.log','.pyc','.aux','.out']}
    (ROOT/'analisis/manifiesto_sha256.json').write_text(json.dumps(files,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps({k:result[k] for k in ['originales_sin_cambios','paginas_pdf','diapositivas_editables','pruebas_motor','bloques_fuera_pagina']},ensure_ascii=True,indent=2))

if __name__=='__main__':main()
