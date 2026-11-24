"""Dibujos nativos editables en PPTX y exportación PDF equivalente sin Office."""
from pathlib import Path
import math,textwrap
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'presentacion'
NAVY='#172D43'; TEAL='#087F82'; BG='#F4F7FB'; MUTED='#536C80'; AMBER='#A56712'; WHITE='#FFFFFF'; PALE='#E2F0F0'
FONT_DIR=Path('C:/Windows/Fonts')
for name,file in [('Arial','arial.ttf'),('ArialBold','arialbd.ttf')]:pdfmetrics.registerFont(TTFont(name,str(FONT_DIR/file)))

def diagram(path,kind):
    c=canvas.Canvas(str(path),pagesize=(800,220 if kind=='recorrido' else 245))
    h=220 if kind=='recorrido' else 245
    def box(x,y,w,hh,title,sub='',color=PALE):
        c.setFillColor(HexColor(color));c.roundRect(x,h-y-hh,w,hh,9,fill=1,stroke=0)
        c.setFillColor(HexColor(NAVY));c.setFont('ArialBold',13);c.drawCentredString(x+w/2,h-y-23,title)
        c.setFont('Arial',10)
        for j,line in enumerate(sub.split('\n')):c.drawCentredString(x+w/2,h-y-40-j*13,line)
    def arrow(x,y,xx,yy):
        c.setStrokeColor(HexColor(TEAL));c.setFillColor(HexColor(TEAL));c.setLineWidth(1.5)
        c.line(x,h-y,xx,h-yy);a=math.atan2(yy-y,xx-x)
        p=c.beginPath();p.moveTo(xx,h-yy);p.lineTo(xx-7*math.cos(a-.5),h-(yy-7*math.sin(a-.5)));p.lineTo(xx-7*math.cos(a+.5),h-(yy-7*math.sin(a+.5)));p.close();c.drawPath(p,fill=1,stroke=0)
    if kind=='recorrido':
        for x,t,s in [(5,'Turno','Punto Cero'),(165,'Triage','Clasificación'),(325,'Admisión','Registro'),(485,'Valoración','Primer contacto'),(645,'Egreso','Cierre registrado')]:box(x,10,150,65,t,s)
        for x in [155,315,475,635]:arrow(x,42,x+10,42)
        box(200,130,180,70,'Ayudas diagnósticas','Solicitud → resultado\n→ revisión')
        box(420,130,210,70,'Observación / revaloración','Si corresponde; decisiones\ndel equipo asistencial')
        arrow(560,75,560,130);arrow(485,105,290,105);arrow(290,105,290,130)
        arrow(630,165,720,165);arrow(720,165,720,75)
        c.setFont('Arial',9);c.setFillColor(HexColor(MUTED));c.drawString(6,9,'Esquema funcional propuesto. La atención inmediata puede ocurrir en paralelo al registro administrativo.')
    else:
        box(10,15,225,90,'Excel sintético original','9 hojas · lectura local\nSin modificar los registros')
        box(285,15,225,90,'Motor Python / pandas','Corte · intervalos · reglas\nAuditoría reproducible')
        box(560,15,225,90,'Tablero Streamlit','Recorrido · órdenes · agregados\nRevisión humana')
        arrow(235,60,285,60);arrow(510,60,560,60)
        c.setStrokeColor(HexColor(AMBER));c.setDash(4,3);c.line(10,135,785,135);c.setDash()
        c.setFont('ArialBold',12);c.setFillColor(HexColor(AMBER));c.drawString(15,112,'FUTURO · sujeto a validación y autorización')
        box(10,165,225,65,'Fuentes candidatas','Turnos · HIS · LIS · PACS/RIS',color='#FFF1DD')
        box(285,165,225,65,'Adaptación autorizada','Lote o API si se confirma',color='#FFF1DD')
        box(560,165,225,65,'Gobierno y seguridad','Identidad · permisos · auditoría',color='#FFF1DD')
        arrow(235,195,285,195);arrow(510,195,560,195)
    c.save()

diagram(OUT/'recorrido.pdf','recorrido');diagram(OUT/'arquitectura.pdf','arquitectura')
import fitz
for stem in ['recorrido','arquitectura']:
    d=fitz.open(OUT/f'{stem}.pdf');d[0].get_pixmap(matrix=fitz.Matrix(2,2)).save(str(OUT/f'{stem}.png'));d.close()

prs=Presentation();prs.slide_width=Inches(13.333333);prs.slide_height=Inches(7.5)
pdf=canvas.Canvas(str(OUT/'presentacion_urgentia.pdf'),pagesize=(960,540))
pdf.setTitle('URGENTIA 360° · Equipo GLOW · Presentación')
slide=None
def rgb(h):return RGBColor.from_string(h.lstrip('#'))
def box(x,y,w,h,fill=WHITE,line=None,radius=False):
    shape=slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,Inches(x/72),Inches(y/72),Inches(w/72),Inches(h/72))
    shape.fill.solid();shape.fill.fore_color.rgb=rgb(fill)
    shape.line.fill.background() if not line else None
    if line:shape.line.color.rgb=rgb(line)
    pdf.setFillColor(HexColor(fill));pdf.setStrokeColor(HexColor(line or fill))
    pdf.roundRect(x,540-y-h,w,h,8,fill=1,stroke=int(bool(line))) if radius else pdf.rect(x,540-y-h,w,h,fill=1,stroke=int(bool(line)))
    return shape
def text(x,y,w,h,content,size=22,color=NAVY,bold=False):
    tb=slide.shapes.add_textbox(Inches(x/72),Inches(y/72),Inches(w/72),Inches(h/72))
    tf=tb.text_frame;tf.word_wrap=True;tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
    lines=[]
    font='ArialBold' if bold else 'Arial'
    for para in content.split('\n'):
        cur=''
        for word in para.split(' '):
            cand=(cur+' '+word).strip()
            if cur and pdfmetrics.stringWidth(cand,font,size)>w:lines.append(cur);cur=word
            else:cur=cand
        lines.append(cur)
    for i,line in enumerate(lines):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.text=line;p.font.name='Arial';p.font.size=Pt(size);p.font.bold=bold;p.font.color.rgb=rgb(color);p.space_after=Pt(0);p.line_spacing=1.1
        pdf.setFillColor(HexColor(color));pdf.setFont(font,size);pdf.drawString(x,540-y-size-i*size*1.16,line)
    return tb
def picture(path,x,y,w,h):
    slide.shapes.add_picture(str(path),Inches(x/72),Inches(y/72),Inches(w/72),Inches(h/72))
    pdf.drawImage(str(path),x,540-y-h,w,h,mask='auto')
def start(n,title,kicker='PROPUESTA ACADÉMICA · DATOS SINTÉTICOS'):
    global slide
    slide=prs.slides.add_slide(prs.slide_layouts[6]);box(0,0,960,540,BG);box(0,0,960,8,TEAL)
    text(42,28,880,22,kicker,11,TEAL,True);text(42,65,880,100,title,32,NAVY,True)
    text(42,510,820,18,'URGENTIA 360° · GLOW · 10/11/2026 · No representa desempeño institucional',10,MUTED)
    text(905,505,30,24,f'{n:02d}',13,TEAL,True)
def end(notes):
    slide.notes_slide.notes_text_frame.text=notes
    pdf.showPage()

notes=[]
notes.append(('00:00–00:35','Abrimos con una pregunta: ¿dónde está el episodio y qué pendiente requiere revisión? Proponemos un tablero local desde el turno hasta el egreso. Todo lo que mostraremos es ficticio: 360 episodios, 4.240 eventos y 495 órdenes del Excel suministrado. No estamos presentando resultados de una clínica.'))
start(1,'Un recorrido visible.\nUna revisión a tiempo.')
text(42,175,740,65,'Tablero operativo desde la generación del turno hasta el egreso.',25,MUTED)
for x,num,label in [(42,'360','episodios ficticios'),(342,'4.240','eventos simulados'),(642,'495','órdenes ficticias')]:
    box(x,285,275,130,WHITE,radius=True);text(x+22,303,230,55,num,42,TEAL,True);text(x+22,369,235,35,label,18,MUTED)
text(42,449,860,35,'Demostrador funcional · Python + Streamlit · Sin integración institucional',17,NAVY)
end(notes[-1][1]+' Fuentes: [1] respuestas Kantera; [2] Excel sintético. Véase informe técnico.')

notes.append(('00:35–01:10','El reto es reunir hitos que permitan entender el recorrido, distinguir una espera activa de una demora ya ocurrida y ubicar pendientes. No conocemos los procesos específicos de CUC ni sus ANS. Además, se reportó un tablero institucional existente: el primer paso de una implementación sería revisar qué cubre y dónde hay una brecha.'))
start(2,'Tres preguntas para orientar la gestión')
for y,num,title,body in [(157,'01','¿En qué momento del recorrido está?','Turno, triage, valoración, ayudas y egreso.'),(259,'02','¿Qué pendiente necesita verificación?','Esperas activas, resultados y revisión de registros.'),(361,'03','¿Dónde se acumula el trabajo?','Conteos y tiempos con un denominador visible.')]:
    box(42,y,876,86,WHITE,radius=True);text(60,y+17,60,50,num,30,TEAL,True);text(135,y+12,760,32,title,23,NAVY,True);text(135,y+47,760,28,body,17,MUTED)
text(42,465,875,28,'Antes de integrar: verificar el alcance del tablero institucional existente.',17,AMBER,True)
end(notes[-1][1]+' Fuente: [1], preguntas 4, 5, 7 y 8. No constituye diagnóstico de la operación real.')

notes.append(('01:10–01:45','Elegimos la alternativa más fácil de demostrar: leer el Excel original, calcular con reglas visibles y navegar en una web local. Se puede filtrar, buscar un episodio y recorrer sus eventos. Las alertas son señales para verificar, no decisiones clínicas. No hace falta inteligencia artificial para esta primera prueba.'))
start(3,'Una solución ligera, basada en eventos')
for x,t,s in [(42,'Excel original','Datos ficticios\nLectura sin cambios'),(342,'Motor de reglas','Cortes y tiempos\nControles de calidad'),(642,'Tablero local','Recorrido y pendientes\nAgregados por periodo')]:
    box(x,173,275,140,WHITE,radius=True);text(x+20,191,237,36,t,25,TEAL,True);text(x+20,245,237,55,s,18,MUTED)
text(320,220,22,30,'→',22,TEAL,True);text(620,220,22,30,'→',22,TEAL,True)
box(42,348,876,105,PALE,radius=True);text(65,365,830,70,'Filtrar → localizar → explicar el tiempo → revisar con el equipo',25,NAVY,True)
end(notes[-1][1]+' Diseño del equipo. Implementado en prototipo/modelo.py y app.py.')

notes.append(('01:45–02:25','El Punto Cero es el turno. Mostramos triage, registro administrativo y valoración, con ramas para diagnósticos, observación y revaloración cuando corresponden. No imponemos una secuencia rígida: una atención inmediata puede ocurrir antes de completar registros. El reloj del turno y el de la clasificación son distintos; la referencia de treinta minutos para II se cuenta desde clasificación.'))
start(4,'El recorrido admite actividades en paralelo')
picture(OUT/'recorrido.png',40,158,880,242)
box(42,418,876,65,WHITE,radius=True);text(62,430,837,47,'Turno: seguimiento operativo. Clasificación: referencia de triage II.',22,TEAL,True)
end(notes[-1][1]+' Fuentes: [1] Punto Cero; [3] Resolución 5596. Observación y revaloración carecen de entradas/salidas propias en la base.')

notes.append(('02:25–03:05','Esta es una captura del prototipo real. En el corte del quince de octubre hay diez episodios abiertos. La espera media del turno al inicio de triage es 16,59 minutos sobre 360 pares. Hay 117 órdenes sin resultado, pero 108 pertenecen a episodios cerrados y se separan para revisión de datos. El selector de perfil cambia el contenido y no es un sistema de permisos.'))
start(5,'Un tablero que permite explicar cada cifra')
picture(OUT/'captura_tablero.png',42,139,575,354)
text(648,158,270,62,'10 abiertos\nal corte original',25,TEAL,True)
text(648,254,270,70,'16,59 min\nturno → triage',25,NAVY,True)
text(648,352,270,102,'117 sin resultado:\n108 en cerrados\n9 en abiertos',20,MUTED)
end(notes[-1][1]+' Fuente: captura local y analisis/auditoria.json. El screenshot usa 16.6 por redondeo de interfaz.')

notes.append(('03:05–03:55','Los tres casos provienen del Excel. El 00313 es triage II y tiene cuarenta y cinco minutos entre fin de clasificación y valoración. Si reproducimos el cuatro de octubre a las quince horas, vemos cuarenta y un minutos de espera activa. El 00085 tiene una imagen sin resultado: ochenta y siete minutos desde solicitud, todavía bajo el umbral ilustrativo de ciento veinte. El 00289 permanece abierto: sus ciento treinta y cuatro minutos son tiempo hasta el corte, no estancia final.'))
start(6,'Tres casos listos para demostrar')
for x,title,eid,num,body in [(42,'Demora','DEM-URG-00313','45 min','Fin triage II → médico\nReproducción: 04/10 15:00'),(342,'Imagen pendiente','DEM-URG-00085','87 min','ORD-FICT-000125\nSin resultado al corte'),(642,'Episodio abierto','DEM-URG-00289','134 min','Turno → corte\nSin duración final de estancia')]:
    box(x,162,275,288,WHITE,radius=True);text(x+18,179,240,60,title,24,TEAL,True);text(x+18,251,240,30,eid,16,NAVY,True);text(x+18,301,240,60,num,36,NAVY,True);text(x+18,373,240,65,body,15,MUTED)
text(42,464,875,25,'Corte original: 15/10/2026 00:00 · Casos seleccionados, sin inventar registros',16,AMBER)
end(notes[-1][1]+' Fuente: [2]. Recetas completas en informe técnico, sección 12.')

notes.append(('03:55–04:30','El beneficio esperado es localizar y explicar pendientes más fácilmente. El prototipo no demuestra una reducción de esperas. Preserva la revisión humana: el equipo confirma el registro, interpreta resultados y decide la conducta. Las metas III a V y los ANS están por aprobar. Además de los pendientes en cerrados, identificamos valoraciones simultáneas al triage y revisiones después del egreso; están documentadas.'))
start(7,'La señal informa; el equipo decide')
box(42,164,420,285,PALE,radius=True);text(65,185,370,42,'Apoyo disponible',25,TEAL,True)
text(65,250,370,175,'Localizar un pendiente\nReconstruir el recorrido\nVerificar tiempos y fuentes\nExplorar acumulaciones',21,NAVY)
box(490,164,428,285,WHITE,radius=True);text(513,185,380,42,'Revisión humana esencial',25,AMBER,True)
text(513,250,380,175,'Confirmar registros\nInterpretar resultados\nRevalorar y priorizar\nDefinir conducta y acciones',21,NAVY)
text(42,468,870,26,'Metas III–V y ANS pendientes · Perfiles demo sin permisos reales',17,MUTED)
end(notes[-1][1]+' Beneficios esperados, no medidos. Límites del alcance en informe técnico, secciones 6, 8 y 10.')

notes.append(('04:30–05:00','La entrega deja una demostración reproducible. Para avanzar proponemos primero revisar el tablero existente y validar hitos con Urgencias; luego evaluar con TI y Jurídica un lote autorizado y los permisos. Un piloto sólo tendría sentido después. La Resolución 373 sigue siendo la referencia vigente consultada: su modificación está en consulta del seis al trece de noviembre, no se presenta como norma ya expedida. No afirmamos cumplir el reporte PISIS.'))
start(8,'El siguiente paso es validar una brecha real')
for x,n,t,s in [(42,'1','Contrastar','Tablero existente\nHitos y usuarios'),(267,'2','Acordar','Reglas y responsables\nFinalidad y accesos'),(492,'3','Probar','Lote autorizado\nCalidad y seguridad'),(717,'4','Pilotear','Una sede / turno\nEvaluación humana')]:
    box(x,166,201,195,WHITE,radius=True);text(x+18,180,165,50,n,36,TEAL,True);text(x+18,237,165,32,t,23,NAVY,True);text(x+18,287,165,65,s,16,MUTED)
box(42,393,876,95,'#FFF1DD',radius=True);text(62,406,834,68,'373/2026: norma vigente consultada.\nModificación: proyecto en consulta 6–13/11. La demo no reporta a PISIS.',19,AMBER,True)
end(notes[-1][1]+' Fuentes normativas [4] y [5]. Plan propuesto sujeto a autorización, sin presupuesto comprometido.')
pdf.save();prs.save(str(OUT/'presentacion_urgentia.pptx'))
guion='# Guion de sustentación — cinco minutos\n\nEquipo GLOW · URGENTIA 360° · 10/11/2026. Todos los casos y cifras son sintéticos.\n\n'
for i,(tm,body) in enumerate(notes,1):guion+=f'## Diapositiva {i} · {tm}\n\n{body}\n\n'
guion+='## Preparación y respaldo\n\nAbrir el PDF o PowerPoint y el prototipo antes de presentar. Mantener filtros vacíos, perfil Coordinación y reproducción desactivada. Las diapositivas cubren los cinco minutos; la navegación interactiva puede mostrarse como demostración posterior o reemplazar parte de la diapositiva 6. Las notas del PowerPoint contienen este guion.\n\nPara la reproducción: caso DEM-URG-00313, fecha 04/10/2026, hora 15:00; volver al corte original después. Para señalar la imagen de DEM-URG-00085, bajar el umbral demostrativo de resultado a 60 y devolverlo a 120. Si el servidor falla, usar las capturas reales incluidas y explicar que son un respaldo estático.\n'
(OUT/'guion_5_minutos.md').write_text(guion,encoding='utf-8')
print('Presentación editable: 8 diapositivas; PDF equivalente y guion generados.')
