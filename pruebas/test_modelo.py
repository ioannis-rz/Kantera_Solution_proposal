import sys,unittest
from pathlib import Path
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'prototipo'))
from modelo import *

class ModeloTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.w=cargar();cls.c=corte_base(cls.w)
    def test_recuento_y_denominadores(self):
        k=indicadores(episodios_al_corte(self.w,self.c),ordenes_al_corte(self.w,self.c))
        self.assertEqual((k['episodios'],k['abiertos'],k['cerrados'],k['sin_resultado'],k['sin_revision']),(360,10,350,117,2))
        self.assertEqual((k['II_n'],k['II_mayor30']),(48,21))
        self.assertEqual(k['triage_medico']['n'],348)
        self.assertAlmostEqual(k['triage_medico']['media'],95.16379310344827)
        self.assertEqual(k['estancia']['n'],350)
    def test_demora_antes_y_despues(self):
        c=pd.Timestamp('2026-10-04 15:00');e=episodios_al_corte(self.w,c);o=ordenes_al_corte(self.w,c)
        r=e[e.episodio_id.eq('DEM-URG-00313')].iloc[0]
        self.assertTrue(pd.isna(r.primera_valoracion));self.assertEqual(r.espera_medico_activa_min,41)
        al=alertas(e,o,c)
        self.assertTrue(al.episodio_id.eq(r.episodio_id).any())
        c=pd.Timestamp('2026-10-04 15:04');e=episodios_al_corte(self.w,c)
        self.assertFalse(alertas(e,ordenes_al_corte(self.w,c),c).episodio_id.eq(r.episodio_id).any())
    def test_sin_hitos_futuros(self):
        for c in [pd.Timestamp('2026-10-01 00:00'),pd.Timestamp('2026-10-04 15:00'),self.c]:
            e=episodios_al_corte(self.w,c);o=ordenes_al_corte(self.w,c)
            self.assertFalse(e[FECHAS_E].gt(c).any().any());self.assertFalse(o[FECHAS_O].gt(c).any().any())
            self.assertTrue(e[e.triage_fin.isna()].categoria_triage.eq('Sin clasificar').all())
    def test_ordenes_pendientes_separadas(self):
        o=ordenes_al_corte(self.w,self.c)
        self.assertEqual(len(o[o.episodio_cerrado & o.fecha_resultado_disponible.isna()]),108)
        self.assertEqual(len(o[~o.episodio_cerrado & o.fecha_resultado_disponible.isna()]),9)
        al=alertas(episodios_al_corte(self.w,self.c),o,self.c)
        self.assertTrue(al[al.objeto.isin(o[o.episodio_cerrado].orden_id)].tipo.eq('Calidad de datos').all())
    def test_casos_originales(self):
        e=episodios_al_corte(self.w,self.c);o=ordenes_al_corte(self.w,self.c)
        self.assertEqual(e.set_index('episodio_id').loc['DEM-URG-00313','triage_medico'],45)
        self.assertEqual(o.set_index('orden_id').loc['ORD-FICT-000125','estado_corte'],'En proceso')
        self.assertEqual(e.set_index('episodio_id').loc['DEM-URG-00289','transcurrido_min'],134)
        self.assertEqual(o.set_index('orden_id').loc['ORD-FICT-000310','estado_corte'],'Disponible sin revisión')
    def test_filtro_denominador_vacio(self):
        e=episodios_al_corte(self.w,pd.Timestamp('2026-10-01 00:00'))
        k=indicadores(e,ordenes_al_corte(self.w,pd.Timestamp('2026-10-01 00:00')))
        self.assertEqual(k['episodios'],0);self.assertIsNone(k['turno_triage']['media']);self.assertIsNone(k['II_porcentaje_mayor30'])
    def test_umbrales_y_limite_estricto(self):
        c=pd.Timestamp('2026-10-14 23:10');e=episodios_al_corte(self.w,c);o=ordenes_al_corte(self.w,c)
        a=alertas(e,o,c,resultado=100000,revision=100000)
        self.assertFalse(a.objeto.str.startswith('ORD-').any())
        # 30 minutos exactos no exceden el límite de II; 31 sí.
        for at,expected in [('2026-10-04 14:49',False),('2026-10-04 14:50',True)]:
            c=pd.Timestamp(at);e=episodios_al_corte(self.w,c);o=ordenes_al_corte(self.w,c)
            self.assertEqual(alertas(e,o,c).episodio_id.eq('DEM-URG-00313').any(),expected)
    def test_cohorte_ordenes(self):
        e=episodios_al_corte(self.w,self.c);e=e[e.categoria_triage.eq('II')]
        o=ordenes_al_corte(self.w,self.c,e.episodio_id)
        self.assertTrue(o.episodio_id.isin(e.episodio_id).all())

if __name__=='__main__':unittest.main(verbosity=2)
