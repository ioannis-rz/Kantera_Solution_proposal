"""Verificación funcional local con AppTest, sin conexión institucional."""
from pathlib import Path
import sys,json
from streamlit.testing.v1 import AppTest
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'prototipo'))
at=AppTest.from_file(str(root/'prototipo/app.py'),default_timeout=40)
at.run();assert not at.exception,at.exception
checks=['Carga inicial sin excepciones']
next(x for x in at.selectbox if x.label=='Perfil demostrativo').select('Directivos').run();assert not at.exception
assert not any(s.label=='Episodio' for s in at.selectbox)
checks.append('Directivos: contenido agregado sin selector de episodios')
next(x for x in at.selectbox if x.label=='Perfil demostrativo').select('Acompañantes (concepto)').run();assert not at.exception
assert len(at.dataframe)==0
checks.append('Acompañantes: concepto sin filas de pacientes')
next(x for x in at.selectbox if x.label=='Perfil demostrativo').select('Coordinación').run();assert not at.exception
case=next(x for x in at.selectbox if x.label=='Casos de presentación')
case.select('1 · Demora: DEM-URG-00313').run();assert not at.exception
checks.append('Caso de demora accesible')
at.checkbox[0].check().run();assert not at.exception
checks.append('Corte histórico 04/10 15:00 sin excepción')
at.checkbox[0].uncheck().run();assert not at.exception
at.multiselect[0].select('V').run();assert not at.exception
checks.append('Filtro de triage y selección sin coincidencias controlados')
(root/'analisis/prueba_interfaz.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
print('\n'.join(checks))
