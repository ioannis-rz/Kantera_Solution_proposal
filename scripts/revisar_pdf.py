from pathlib import Path
import pymupdf as fitz
from PIL import Image
import io
root=Path('.')
for name in ['resumen_ejecutivo','informe_tecnico']:
 d=fitz.open(root/'documentacion'/f'{name}.pdf')
 print(name,len(d),'pages',d[0].get_text()[:65].encode('ascii','backslashreplace').decode())
 for i in ([0,1] if name=='resumen_ejecutivo' else [4,6,8,13]):
  d[i].get_pixmap(matrix=fitz.Matrix(1.1,1.1)).save(str(root/'analisis'/f'{name}_{i+1}.png'))
