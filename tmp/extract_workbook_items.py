import json,re
from pathlib import Path
from openpyxl import load_workbook
src=Path(r'test/functional/casos_de_prueba_polleria_v2.xlsx')
w=load_workbook(src, data_only=False)
items=[]
for s in list(w.worksheets)[3:26]:
    for r in range(1,s.max_row+1):
        if s.cell(r,1).value=='Nro de Caso':
            cid=str(s.cell(r,2).value)
            name=s.cell(r+2,2).value
            role=s.cell(r+3,2).value
            login=s.cell(r+5,2).value
            steps=[]
            k=r+7
            while k<=s.max_row and isinstance(s.cell(k,1).value,str) and re.fullmatch(r'Paso \d+',s.cell(k,1).value or ''):
                steps.append([s.cell(k,1).value,s.cell(k,2).value,s.cell(k,3).value,s.cell(k,4).value]); k+=1
            items.append({'sheet':s.title,'id':cid,'name':name,'role':role,'login':login,'steps':steps})
Path(r'tmp/functional_items.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf-8')
print('items',len(items))
print('hybrid and blackbox candidate count',sum(any(w in str(x['name']).lower() for w in ['inválid','inval','restric','duplicad','desactiv','no puede','sin permiso','sin sesión','sin sesion','incorrect','rechaz','vacío','negativ','sin stock','no admite','exige','superpuest','periodo cerrado','falta','deneg','aislamiento']) for x in items))
