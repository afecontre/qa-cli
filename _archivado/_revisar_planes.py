import requests, base64, os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

PAT  = os.environ.get('AZURE_DEVOPS_PAT', '')
BASE = 'https://dev.azure.com/SuraColombia/Gerencia_Tecnologia'
COLS = ['System.WorkItemType', 'System.Title', 'System.State', 'System.AssignedTo']

def h():
    t = base64.b64encode(f':{PAT}'.encode()).decode()
    return {'Authorization': f'Basic {t}', 'Content-Type': 'application/json'}

def get(wid, expand=False):
    suf = '&%24expand=relations' if expand else ''
    r = requests.get(f'{BASE}/_apis/wit/workitems/{wid}?api-version=7.1{suf}',
                     headers=h(), timeout=15)
    return r.json() if r.status_code == 200 else None

def hijos(wi):
    return [int(r['url'].split('/')[-1]) for r in (wi.get('relations') or [])
            if r.get('rel') == 'System.LinkTypes.Hierarchy-Forward']

def get_varios(ids):
    if not ids: return []
    r = requests.get(f'{BASE}/_apis/wit/workitems?ids={",".join(str(x) for x in ids[:50])}&api-version=7.1',
                     headers=h(), timeout=15)
    return r.json().get('value', []) if r.status_code == 200 else []

def fld(w, campo): return w['fields'].get(campo, '')


# ------------------------------------------------------------------
# PARTE 1: Estructura de las 6 Features
# ------------------------------------------------------------------
print('=' * 70)
print('PARTE 1 — ESTRUCTURA DE LAS FEATURES (Pilar Estrategia de Pruebas)')
print('=' * 70)

features = [
    (1225184, 'ARL MOD1 Contratación'),
    (1229893, 'ARL MOD2 FEV/RIPS'),
    (1229904, 'EPS MOD1 Contratación'),
    (1229913, 'EPS MOD2 FEV/RIPS'),
    (1229897, 'EPS MOD3 Seg.Facturas'),
    (1229900, 'EPS MOD4 Seg.Pagos'),
]

matriz = {}   # fid -> {tipo: count}
for fid, alias in features:
    f = get(fid, expand=True)
    if not f:
        print(f'[{fid}] ERROR')
        continue
    titulo = fld(f, 'System.Title')
    kids   = hijos(f)
    print(f'\nFEATURE [{fid}]  {titulo}  ({len(kids)} hijos)')
    items  = get_varios(kids)
    tipo_count = {}
    for w in items:
        tp  = fld(w, 'System.WorkItemType')
        tt  = fld(w, 'System.Title')[:60]
        st  = fld(w, 'System.State')
        wid = w['id']
        tipo_count[tp] = tipo_count.get(tp, 0) + 1
        marca = '  '
        if tp == 'Tarea':       marca = '⚙ '
        elif tp == 'Riesgo':    marca = '⚠ '
        elif tp == 'Historia':  marca = '📋'
        print(f'  {marca} {wid:>10}  {tp[:18]:<18}  {st[:14]:<14}  {tt}')
    matriz[fid] = tipo_count
    print(f'  → Tipos: {tipo_count}')

# ------------------------------------------------------------------
# PARTE 2: Contenido de los 6 Planes de Prueba
# ------------------------------------------------------------------
print()
print('=' * 70)
print('PARTE 2 — HIJOS DE CADA "PLAN DE PRUEBAS"')
print('=' * 70)

planes = [1232927, 1231671, 1232994, 1233020, 1231276, 1233036]
for pid in planes:
    p = get(pid, expand=True)
    if not p:
        print(f'[{pid}] ERROR')
        continue
    titulo = fld(p, 'System.Title')[:60]
    kids   = hijos(p)
    estado = fld(p, 'System.State')
    print(f'\n[{pid}]  {titulo}  — Estado: {estado}')
    if not kids:
        print('  ⚠  VACÍO — sin hijos / sin TCs')
    else:
        items = get_varios(kids)
        for w in items:
            tp = fld(w, 'System.WorkItemType')
            tt = fld(w, 'System.Title')[:58]
            st = fld(w, 'System.State')
            print(f'  {w["id"]:>10}  {tp[:18]:<18}  {st[:14]:<14}  {tt}')

