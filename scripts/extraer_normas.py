from pathlib import Path
from pypdf import PdfReader
for p in Path('documentacion/fuentes').glob('*.pdf'):
 r=PdfReader(p)
 t='\n'.join(f'\n--- PAGINA {i+1} ---\n'+(x.extract_text() or '') for i,x in enumerate(r.pages))
 p.with_suffix('.txt').write_text(t,encoding='utf-8')
 print(p,len(r.pages),len(t))
 print(t if 'proyecto' in p.name else t[:1400])
