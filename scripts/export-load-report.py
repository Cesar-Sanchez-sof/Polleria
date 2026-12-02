import json,re
from pathlib import Path
from datetime import datetime,timezone,timedelta
from xml.sax.saxutils import escape
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
import pymupdf
base=Path('test/load');data=json.loads((base/'reports/load-evaluation-latest.json').read_text(encoding='utf-8-sig'))
now=datetime.now(timezone(timedelta(hours=-5))).isoformat()
report={'generado':now,'ejecucionOriginal':data['timestamp'],'origen':'reports/load-evaluation-latest.json','nota':'Reporte de mediciones previas. No se volvió a ejecutar carga. Escalones de 7 segundos: evidencia exploratoria, no certificación de capacidad sostenida.','mediciones':data}
(base/'load-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
md=(base/'reports/load-evaluation-latest.md').read_text(encoding='utf-8-sig')
md=md.replace('# Reporte de Segunda Evaluación: Carga, Estrés y Concurrencia','# Reporte de carga, estrés y concurrencia')
md=md.replace('\n\n','\n\nGenerado: '+now+'\n\n'+report['nota']+'\n\n',1)
(base/'load-report.md').write_text(md,encoding='utf-8')
styles=getSampleStyleSheet();story=[];lines=md.splitlines();i=0
clean=lambda s:escape(s.replace('**','').replace('`',''))
while i<len(lines):
 line=lines[i]
 if line.startswith('|'):
  rows=[]
  while i<len(lines) and lines[i].startswith('|'):
   row=lines[i];i+=1
   if re.fullmatch(r'[| :\-]+',row):continue
   rows.append([Paragraph(clean(c.strip()),styles['BodyText']) for c in row.strip('|').split('|')])
  table=Table(rows,colWidths=[740/len(rows[0])]*len(rows[0]),repeatRows=1)
  table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e2e8f0')),('GRID',(0,0),(-1,-1),0.3,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP')]))
  story.extend([table,Spacer(1,10)]);continue
 if line.strip():story.extend([Paragraph(clean(line.lstrip('#> ')),styles['Heading1'] if line.startswith('# ') else styles['Heading2'] if line.startswith('##') else styles['BodyText']),Spacer(1,7)])
 i+=1
pdf=base/'load-latest.pdf';SimpleDocTemplate(str(pdf),pagesize=(842,595),leftMargin=45,rightMargin=45,topMargin=30,bottomMargin=30).build(story)
doc=pymupdf.open(pdf)
for n,page in enumerate(doc):page.get_pixmap().save(str(base/f'load-preview-{n+1}.png'))
print('Carga:',len(doc),'páginas')
