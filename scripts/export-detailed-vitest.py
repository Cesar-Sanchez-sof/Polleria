import json
from pathlib import Path
from datetime import datetime, timezone, timedelta
from xml.sax.saxutils import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import pymupdf
source=Path('test/reports/improved-suites.json')
raw=json.loads(source.read_text(encoding='utf-8-sig'))
styles=getSampleStyleSheet()
for suite in ['unit','integration']:
 files=[f for f in raw['testResults'] if '/test/'+suite+'/' in f['name'].replace('\\','/')]
 cases=[t for f in files for t in f['assertionResults']]
 summary={s:sum(t['status']==s for t in cases) for s in sorted({t['status'] for t in cases})}
 date=datetime.fromtimestamp(raw['startTime']/1000,timezone(timedelta(hours=-5))).isoformat()
 out=Path('test')/suite
 report={'suite':suite,'fechaEjecucion':date,'zonaHoraria':'America/Lima','resumen':summary,'total':len(cases),'alcance':'Persistencia simulada en integración HTTP/dominio; no acredita rollback real de PostgreSQL. Algunas pruebas heredadas usan servicios externos.','archivos':files}
 (out/f'{suite}-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 lines=[f'# Reporte {suite}', '',f'Fecha: {date}',f'Resultados: {summary}; total: {len(cases)}',report['alcance'],'']
 story=[Paragraph(f'Pruebas {suite}',styles['Title']),Paragraph(escape(f'Fecha: {date}'),styles['Normal']),Paragraph(escape(f'Resultados: {summary}; total: {len(cases)}'),styles['Normal']),Paragraph(escape(report['alcance']),styles['Normal']),Spacer(1,12)]
 for f in files:
  name=f['name'].replace('\\','/').split('/test/')[-1]
  lines+=['## '+name,''];story.append(Paragraph(escape(name),styles['Heading2']))
  for t in f['assertionResults']:
   text=f"[{t['status']}] {t['fullName']} ({t.get('duration',0)} ms)"
   lines+=['- '+text];story.append(Paragraph(escape(text),styles['Normal']));story.append(Spacer(1,5))
   for error in t.get('failureMessages',[]):
    lines+=['','```text',error,'```',''];story.append(Paragraph(escape(error).replace('\n','<br/>'),styles['Normal']))
 (out/f'{suite}-report.md').write_text('\n'.join(lines),encoding='utf-8')
 pdf=out/f'{suite}-latest.pdf'
 SimpleDocTemplate(str(pdf),rightMargin=40,leftMargin=40,topMargin=40,bottomMargin=40).build(story)
 doc=pymupdf.open(pdf)
 for idx in {0,len(doc)-1}:doc[idx].get_pixmap().save(str(out/f'{suite}-preview-{idx+1}.png'))
 print(suite,summary,len(cases),'pages',len(doc))
