from pathlib import Path
from pypdf import PdfReader
import openpyxl, json
root=Path('.')
pdf=next(root.glob('URGENTIA*.pdf'))
r=PdfReader(pdf)
text='\n'.join(f'\n--- PAGINA {i+1} ---\n'+(p.extract_text() or '') for i,p in enumerate(r.pages))
Path('analisis/pdf_institucional.txt').write_text(text,encoding='utf-8')
w=openpyxl.load_workbook(next(root.glob('*.xlsx')),data_only=True)
for s in w:
 rows=list(s.values)
 Path(f'analisis/{s.title}.json').write_text(json.dumps(rows,default=str,ensure_ascii=False,indent=2),encoding='utf-8')
 print(s.title,s.max_row,s.max_column)
 print(json.dumps(rows[:4],default=str,ensure_ascii=False))
print(text)
