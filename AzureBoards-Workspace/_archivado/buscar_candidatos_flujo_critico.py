# -*- coding: utf-8 -*-
"""buscar_candidatos_flujo_critico.py - Filtra Historia/HT de un modulo
buscando palabras clave que el propio equipo usa para marcar criticidad
("transversal", "critico", "todas las aplicaciones", etc). Imprime SOLO
los que matchean, con su estado Gherkin, para reducir el ruido antes de
proponer candidatos a Flujo Critico de Negocio.

Uso: py buscar_candidatos_flujo_critico.py <ID_proyecto>
"""
import requests, base64, os, sys, json, re
from getpass import getpass

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()

PALABRAS_CLAVE = ["transversal", "critico", "crítico", "todas las aplicaciones",
                  "todas las modalidades", "general", "comun", "común",
                  "principal", "flujo", "e2e", "end to end", "integral"]

def h():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

def limpiar_html(html):
    if not html:
        return ""
    t = re.sub(r"<br\s*/?>", " ", html, flags=re.I)
    t = re.sub(r"<[^>]+>", "", t)
    return t.replace("&nbsp;", " ").strip()

def obtener_varios(ids):
    if not ids:
        return []
    todos = []
    for i in range(0, len(ids), 200):
        lote = ",".join(str(x) for x in ids[i:i+200])
        url = (f"{BASE}/{PROJ}/_apis/wit/workitems?ids={lote}"
               f"&fields=System.Title,System.WorkItemType,System.Description&api-version=7.1")
        r = requests.get(url, headers=h(), timeout=30)
        if r.status_code == 200:
            todos.extend(r.json().get("value", []))
    return todos

def es_gherkin(desc_limpia):
    d = desc_limpia.lower()
    return all(k in d for k in ("given", "when", "then")) or \
           ("dado" in d and "cuando" in d and "entonces" in d)

proyecto_id = sys.argv[1]
inv_path = f"inventario_completo_{proyecto_id}.json"
if not os.path.exists(inv_path):
    sys.exit(f"[ERROR] No existe {inv_path}. Corre antes ver_inventario_completo.py {proyecto_id}")

with open(inv_path, encoding="utf-8") as f:
    inv = json.load(f)

ids = inv["ids_por_tipo"].get("Historia", []) + inv["ids_por_tipo"].get("Historia técnica", [])
items = obtener_varios(ids)

candidatos = []
for it in items:
    f_ = it["fields"]
    titulo = f_.get("System.Title", "")
    desc = limpiar_html(f_.get("System.Description", ""))
    texto_completo = (titulo + " " + desc).lower()
    if any(k in texto_completo for k in PALABRAS_CLAVE):
        candidatos.append((it["id"], f_.get("System.WorkItemType"), titulo,
                          "Gherkin OK" if es_gherkin(desc) else "sin Gherkin claro"))

print(f"\n{'='*70}\nCandidatos con palabra clave de criticidad en #{proyecto_id} "
     f"({len(candidatos)} de {len(items)} Historia/HT)\n{'='*70}")
for cid, tipo, titulo, estado_g in sorted(candidatos):
    print(f"#{cid} [{tipo}] [{estado_g}] {titulo}")

if not candidatos:
    print("(ninguno encontrado con estas palabras clave)")