# -*- coding: utf-8 -*-
"""ver_resumen_historias.py - Vuelca titulo + descripcion (limpia de HTML) de
las Historias y Historias tecnicas de un modulo, para redactar un ALCANCE/
ESTRATEGIA con contenido real del negocio (no generico).

Uso: py ver_resumen_historias.py <ID_proyecto>
"""
import requests, base64, os, sys, json, re
from getpass import getpass

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()

def h():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

def limpiar_html(html):
    if not html:
        return ""
    t = re.sub(r"<br\s*/?>", "\n", html, flags=re.I)
    t = re.sub(r"</p>|</div>|</li>", "\n", t, flags=re.I)
    t = re.sub(r"<li>", "- ", t, flags=re.I)
    t = re.sub(r"<[^>]+>", "", t)
    t = t.replace("&nbsp;", " ").replace("&amp;", "&")
    t = t.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')
    return re.sub(r"\n{3,}", "\n\n", t).strip()

def obtener_varios(ids):
    if not ids:
        return []
    todos = []
    for i in range(0, len(ids), 200):
        lote = ",".join(str(x) for x in ids[i:i+200])
        url = f"{BASE}/{PROJ}/_apis/wit/workitems?ids={lote}&api-version=7.1"
        r = requests.get(url, headers=h(), timeout=30)
        if r.status_code == 200:
            todos.extend(r.json().get("value", []))
    return todos

proyecto_id = sys.argv[1]
inv_path = f"inventario_completo_{proyecto_id}.json"
if not os.path.exists(inv_path):
    sys.exit(f"[ERROR] No existe {inv_path}. Corre antes ver_inventario_completo.py {proyecto_id}")

with open(inv_path, encoding="utf-8") as f:
    inv = json.load(f)

ids = inv["ids_por_tipo"].get("Historia", []) + inv["ids_por_tipo"].get("Historia técnica", [])
items = obtener_varios(ids)

out_path = f"resumen_historias_{proyecto_id}.txt"
with open(out_path, "w", encoding="utf-8") as f:
    for it in sorted(items, key=lambda x: x["id"]):
        f_ = it["fields"]
        f.write(f"\n{'='*70}\n#{it['id']} [{f_.get('System.WorkItemType')}] {f_.get('System.Title')}\n{'='*70}\n")
        f.write(limpiar_html(f_.get("System.Description", ""))[:2000])
        f.write("\n")

print(f"[OK] {len(items)} historias volcadas en {out_path}")
print(f"     Abrelo con: code {out_path}")
print(f"     Pega el contenido en el chat para redactar el ALCANCE/ESTRATEGIA reales.")