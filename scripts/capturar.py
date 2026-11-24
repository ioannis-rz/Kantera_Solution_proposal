from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',headless=True)
 page=b.new_page(viewport={'width':1500,'height':1100},device_scale_factor=1)
 page.goto('http://127.0.0.1:8501');page.get_by_role('tab',name='Operación',exact=True).wait_for()
 page.wait_for_timeout(1500)
 page.screenshot(path=str(root/'presentacion/captura_tablero.png'))
 page.get_by_role('tab',name='Recorrido de un episodio',exact=True).click()
 page.get_by_text('Casos de presentación',exact=True).scroll_into_view_if_needed()
 page.get_by_role('combobox').filter(has_text='Selección libre')
 boxes=page.get_by_test_id('stSelectbox')
 target=boxes.filter(has=page.get_by_text('Casos de presentación',exact=True))
 target.get_by_role('combobox').click()
 page.get_by_role('option',name='3 · Abierto: DEM-URG-00289',exact=True).click()
 page.get_by_role('heading',name='Del turno al último hito registrado').scroll_into_view_if_needed()
 page.wait_for_timeout(1500)
 page.screenshot(path=str(root/'presentacion/captura_recorrido.png'))
 assert page.get_by_text('DEM-URG-00289',exact=False).count()>0
 assert page.get_by_test_id('stException').count()==0
 page.set_viewport_size({'width':420,'height':900});page.screenshot(path=str(root/'analisis/captura_movil.png'))
 b.close()
print('Capturas reales guardadas y navegador sin excepciones.')
