import json,re
from copy import copy
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
path=Path('test/functional/casos_de_prueba_polleria_v2.xlsx')
items=json.loads(Path('tmp/functional_items.json').read_text(encoding='utf-8'))
w=load_workbook(path)
# Remove first-pass additions and restore the original case wording / steps from extracted source data.
for sn in [x for x in w.sheetnames if x=='Matriz Caja Negra' or x.startswith('BB ') or re.match(r'\d+(?:\.\d+)?\.BB$',x)]:
    del w[sn]
cover=w['Matriz de Pruebas']
try: cover.unmerge_cells('A5:F5')
except: pass
cover['A5']=None
cover.row_dimensions[5].height=None
# Restore functional detail-sheet source rows; all source cases and IDs remain intact.
for x in items:
    s=w[x['sheet']]
    start=next(r for r in range(1,s.max_row+1) if s.cell(r,1).value=='Nro de Caso' and str(s.cell(r,2).value)==x['id'])
    s.cell(start+2,2).value=x['name']
    login=x['login']
    s.cell(start+5,2).value=login
    rows=[];r=start+7
    while r<=s.max_row and isinstance(s.cell(r,1).value,str) and re.fullmatch(r'Paso \d+',s.cell(r,1).value or ''):
        rows.append(r);r+=1
    for j,row in enumerate(rows):
        if j<len(x['steps']):
            step=x['steps'][j]
            for c,v in enumerate([f'Paso {j+1}',step[1],step[2],step[3]],1):s.cell(row,c).value=v
        else:
            for c in range(1,5):s.cell(row,c).value=None
    if s.cell(start+5,2).value and 'Escenario BB:' in str(s.cell(start+5,2).value):s.cell(start+5,2).value=login
# Rules are explicit and reviewed case-by-case, avoiding keyword-only classification.
WHOLE=set('1.2 1.3 1.4 1.6 1.8 1.10 2.2 2.4 2.5 2.6 2.7 2.12 2.13 3.2 3.3 3.8 3.10 3.11 3.12 4.7 5.3 5.4 5.5 5.6 5.10 5.14 6.2 6.3 6.4 6.8 6.9 6.14 6.16 7.2 7.5 7.6 7.7 7.12 9.5 9.6 9.7 10.2 10.3 10.6 10.7 10.9 10.12 11.2 11.14 11.15 12.6 13.4 14.9 14.10 15.6 16.3 16.8 16.11 17.3 18.2 18.8 19.2 19.4 20.2 20.3 20.12 21.7 22.7 23.5 23.6 23.7'.split())
# Explicit negative response steps for mixed cases; one-indexed steps from source.
NEG_STEPS={
 '1.1':[5], '1.7':[3], '2.3':[1,2], '2.9':[2], '2.10':[1,2], '2.11':[2],
 '3.5':[3], '3.15':[2,3], '3.16':[2], '4.8':[2], '5.7':[1,2], '5.9':[3],
 '6.5':[2], '6.6':[2], '7.8':[2], '8.6':[1], '8.9':[3], '9.2':[2], '9.3':[1],
 '9.4':[1], '9.8':[2], '10.5':[], '10.10':[], '10.11':[1,3], '11.12':[1,3],
 '11.13':[2,3], '12.7':[3], '13.6':[2], '14.4':[1], '14.6':[2], '16.6':[2],
 '17.2':[2], '17.5':[2], '18.7':[2,3], '20.4':[2], '21.1':[2], '22.8':[2], '23.8':[2]
}
# Whole cases may retain positive observations if an error is only part of their deliberate black-box coverage.
for cid in ['3.9','5.17','14.5','16.7','23.1','23.2','23.3','23.4','23.8']:
    if cid in WHOLE: WHOLE.remove(cid)
byid={x['id']:x for x in items}
neg_by_id={}
for x in items:
    if x['id'] in WHOLE: inds=list(range(len(x['steps'])))
    else: inds=[i-1 for i in NEG_STEPS.get(x['id'],[]) if 1<=i<=len(x['steps'])]
    # Additional single-step cases which are black-box observations / negative states.
    if x['id'] in {'1.9','2.12','2.13','3.16','4.7','5.3','5.6','5.10','5.14','5.17','6.2','6.3','6.4','6.8','6.9','6.14','6.16','7.2','7.5','7.6','7.7','7.12','9.5','9.6','9.7','10.2','10.3','10.6','10.7','10.9','10.12','11.2','11.14','11.15','12.6','13.4','13.7','14.9','14.10','15.6','16.3','16.8','16.11','17.3','18.2','18.8','19.2','19.4','20.2','20.3','20.12','21.7','22.7','23.5','23.6','23.7'}: inds=list(range(len(x['steps'])))
    # Mixed negative validation cases called out by name.
    neg_by_id[x['id']]=sorted(set(inds))
all_bb=[]
for x in items:
    inds=neg_by_id[x['id']]
    if not inds: continue
    kept=[i for i in range(len(x['steps'])) if i not in inds]
    split=bool(kept)
    bbid=x['id']+'.BB' if split else x['id']
    all_bb.append({**x,'bbid':bbid,'scenario_steps':[x['steps'][i] for i in inds],'split':split,'indices':inds})
# Remove black-box steps from functional sheets; renumber remaining happy-path steps.
for x in items:
    inds=neg_by_id[x['id']]
    if not inds: continue
    kept=[x['steps'][i] for i in range(len(x['steps'])) if i not in inds]
    if not kept: continue
    s=w[x['sheet']];start=next(r for r in range(1,s.max_row+1) if s.cell(r,1).value=='Nro de Caso' and str(s.cell(r,2).value)==x['id'])
    step_rows=[];r=start+7
    while r<=s.max_row and isinstance(s.cell(r,1).value,str) and re.fullmatch(r'Paso \d+',s.cell(r,1).value or ''):step_rows.append(r);r+=1
    for j,row in enumerate(step_rows):
        if j<len(kept):
            st=kept[j]
            for c,v in enumerate([f'Paso {j+1}',st[1],st[2],st[3]],1):s.cell(row,c).value=v
        else:
            for c in range(1,5):s.cell(row,c).value=None
    if len(kept)<len(x['steps']):s.cell(start+2,2).value=x['name']+' (solo camino feliz)'
    if kept and len(kept)<len(x['steps']):s.cell(start+5,2).value=(str(x['login'] or '')+' | Caja negra: '+x['id']+'.BB').strip(' |')
# Identify functional rows and retain only cases with a positive flow/result.
# Black-box scenarios can still include a positive contrast outcome where it is part of the partition/decision test.
mat0=w['Matriz de Pruebas']
for row in range(1,mat0.max_row+1):
    cid=mat0.cell(row,1).value
    if not isinstance(cid,str) or '.' not in cid: continue
    src=byid.get(cid)
    if src is None:continue
    inds=neg_by_id[cid]
    if len(inds)==len(src['steps']):
        for c in range(1,7):mat0.cell(row,c).value=None
# Build matrix of the new suite.
mat=w.create_sheet('Matriz Caja Negra',3);mat.sheet_view.showGridLines=False
mat.merge_cells('A1:G1');mat['A1']='Plan de pruebas de caja negra — Sistema Pollería';mat['A1'].fill=PatternFill('solid',fgColor='203864');mat['A1'].font=Font(name='Arial',size=14,bold=True,color='FFFFFF');mat['A1'].alignment=Alignment(vertical='center');mat.row_dimensions[1].height=30
mat.merge_cells('A2:G2');mat['A2']='Escenarios de interfaz y API: entradas, estados incompatibles, autorizaciones y respuestas del sistema. Estructura tomada como referencia del Anexo 9 del PDF.';mat['A2'].font=Font(name='Arial',size=10,color='404040',italic=True);mat['A2'].alignment=Alignment(wrap_text=True,vertical='center');mat.row_dimensions[2].height=32
mat.merge_cells('A3:G3');mat['A3']='Los resultados quedan pendientes de ejecución. El documento PDF aporta formato y ejemplos de método; sus reglas de otro sistema no se consideran requisitos de Pollería.';mat['A3'].font=Font(name='Arial',size=10,color='7F6000',bold=True);mat['A3'].alignment=Alignment(wrap_text=True,vertical='center');mat.row_dimensions[3].height=32
headers=['ID Caja Negra','Caso relacionado','Área / módulo','Escenario','Técnica / enfoque','Resultado de ejecución','Referencia']
for c,v in enumerate(headers,1):
    cell=mat.cell(5,c,v);cell.fill=PatternFill('solid',fgColor='203864');cell.font=Font(name='Arial',size=10,bold=True,color='FFFFFF');cell.alignment=Alignment(wrap_text=True,vertical='center')
area_by_id={x['id']:x['sheet'].split('. ',1)[-1] for x in items}
for i,x in enumerate(all_bb,6):
    technique='Partición de equivalencia / validación de entradas'
    if any(t in x['name'].lower() for t in ['acceso','permiso','sesión','sesion','rol','autoriz','aislamiento']):technique='Decisiones / autorización y respuesta HTTP'
    elif any(t in x['name'].lower() for t in ['duplic','superpuest','una sesión']):technique='Estado y conflicto de negocio'
    elif x['id'] in {'14.5','16.7'}:technique='Decisiones / comportamiento según configuración'
    elif x['id']=='23.8':technique='Integridad de entrada / seguridad de interfaz'
    vals=[x['bbid'],x['id'],area_by_id[x['id']],x['name'],technique,'PENDIENTE DE EJECUCIÓN','PDF de referencia: Anexo 9']
    for c,v in enumerate(vals,1):
        cell=mat.cell(i,c,v);cell.font=Font(name='Arial',size=10,color='000000');cell.alignment=Alignment(wrap_text=True,vertical='top');cell.border=Border(bottom=Side(style='hair',color='D9E2F3'))
    mat.cell(i,1).font=Font(name='Arial',size=10,bold=True,color='1F4E78');mat.cell(i,6).fill=PatternFill('solid',fgColor='FFF2CC')
    mat.cell(i,1).hyperlink=f"#'{x['bbid']}'!A1";mat.cell(i,1).style='Hyperlink'
for col,width in {'A':16,'B':16,'C':25,'D':55,'E':39,'F':25,'G':31}.items():mat.column_dimensions[col].width=width
mat.freeze_panes='A6';mat.auto_filter.ref=f'A5:G{5+len(all_bb)}'
# Detailed, PDF-shaped scenario blocks.
for x in all_bb:
    s=w.create_sheet(x['bbid']);s.sheet_view.showGridLines=False
    for col,width in {'A':24,'B':68,'C':63,'D':27}.items():s.column_dimensions[col].width=width
    s.merge_cells('A1:D1');s['A1']=f"{x['bbid']} — {x['name']}";s['A1'].fill=PatternFill('solid',fgColor='203864');s['A1'].font=Font(name='Arial',size=13,bold=True,color='FFFFFF');s['A1'].alignment=Alignment(wrap_text=True,vertical='center');s.row_dimensions[1].height=34
    s.merge_cells('A2:D2');s['A2']=f"Tipo de prueba: Caja negra | Caso de origen: {x['id']} | Área: {area_by_id[x['id']]}";s['A2'].font=Font(name='Arial',size=10,bold=True);s['A2'].alignment=Alignment(wrap_text=True,vertical='center');s.row_dimensions[2].height=24
    labels=[('Descripción del caso de prueba',x['name']),('Datos de entrada','; '.join(str(a[1]) for a in x['scenario_steps'])),('Entorno',f"Sistema Pollería; módulo {area_by_id[x['id']]}; interacción por interfaz y/o API según los pasos."),('Parámetros','Entradas, datos de prueba, estado previo y rol indicados por cada paso.'),('Respuesta de otros módulos','Registrar respuestas visibles o HTTP y efectos en módulos relacionados.'),('Condiciones iniciales','Preparar el usuario, rol, datos, estado del negocio y sesión descritos en los pasos.'),('Datos de salida / resultados esperados','Comparar la respuesta observada con la respuesta esperada indicada por paso.'),('Estado final de variables','Anotar cambios de estado y datos persistidos luego de cada escenario.'),('Método de prueba','Partición de equivalencia, decisiones o validación del estado según el caso.'),('Módulos','Interfaz, ruta API y áreas relacionadas indicadas en los pasos.'),('Hardware y software','Registrar navegador, dispositivo y versión utilizados en el ambiente Pollería.'),('Procedimientos o herramientas necesarios','Preparar precondiciones, ejecutar cada paso y registrar resultado y evidencia.'),('Dependencias o relación con otros casos',f"Caso funcional relacionado: {x['id']}"+(' (conserva el recorrido exitoso).' if x['split'] else '.')),('Resultado de la prueba','PENDIENTE DE EJECUCIÓN')]
    rr=4
    for label,value in labels:
        s.merge_cells(start_row=rr,start_column=1,end_row=rr,end_column=4);c=s.cell(rr,1,label);c.fill=PatternFill('solid',fgColor='D9EAF7');c.font=Font(name='Arial',size=10,bold=True,color='203864');c.alignment=Alignment(vertical='center',wrap_text=True)
        s.merge_cells(start_row=rr+1,start_column=1,end_row=rr+1,end_column=4);c=s.cell(rr+1,1,value);c.font=Font(name='Arial',size=10);c.alignment=Alignment(vertical='top',wrap_text=True);s.row_dimensions[rr+1].height=34 if len(str(value))>130 else 25;rr+=2
    s.merge_cells(start_row=rr,start_column=1,end_row=rr,end_column=4);s.cell(rr,1,'Secuencia de escenarios');s.cell(rr,1).fill=PatternFill('solid',fgColor='203864');s.cell(rr,1).font=Font(name='Arial',size=10,bold=True,color='FFFFFF');rr+=1
    for c,v in enumerate(['#','Datos de entrada / paso','Respuesta esperada del sistema','Respuesta observada'],1):s.cell(rr,c,v);s.cell(rr,c).fill=PatternFill('solid',fgColor='5B9BD5');s.cell(rr,c).font=Font(name='Arial',size=10,bold=True,color='FFFFFF');s.cell(rr,c).alignment=Alignment(wrap_text=True,vertical='center')
    rr+=1
    for j,step in enumerate(x['scenario_steps'],1):
        vals=[j,step[1],step[2] or 'Observar y registrar la respuesta de la aplicación.',None]
        for c,v in enumerate(vals,1):s.cell(rr,c,v);s.cell(rr,c).font=Font(name='Arial',size=10);s.cell(rr,c).alignment=Alignment(wrap_text=True,vertical='top');s.cell(rr,c).border=Border(bottom=Side(style='thin',color='D9E2F3'))
        s.row_dimensions[rr].height=50 if max(len(str(step[1] or '')),len(str(step[2] or '')))>100 else 34;rr+=1
    s.freeze_panes='A'+str(rr-len(x['scenario_steps']));s.page_setup.fitToWidth=1;s.page_setup.fitToHeight=0;s.page_setup.orientation='landscape'
# Note the distinction on the existing functional cover page.
cover.merge_cells('A5:F5');cover['A5']='Esta matriz contiene pruebas funcionales de caminos felices. Los escenarios de entradas inválidas, estados incompatibles y permisos denegados están en “Matriz Caja Negra”.';cover['A5'].font=Font(name='Arial',size=10,bold=True,color='203864');cover['A5'].fill=PatternFill('solid',fgColor='DDEBF7');cover['A5'].alignment=Alignment(wrap_text=True,vertical='center');cover.row_dimensions[5].height=33
w.active=0;w.calculation.fullCalcOnLoad=True;w.calculation.forceFullCalc=True;w.calculation.calcMode='auto';w.save(path)
report={'source_cases':len(items),'black_box_cases':len(all_bb),'split_cases':[x['id'] for x in all_bb if x['split']],'step_count_bb':sum(len(x['scenario_steps']) for x in all_bb),'details':[{'id':x['bbid'],'source':x['id'],'name':x['name'],'steps':len(x['scenario_steps']),'split':x['split']} for x in all_bb]}
Path('tmp/classification_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='details'},ensure_ascii=False))
