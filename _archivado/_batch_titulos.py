"""_batch_titulos.py - Lee titulos de Features/HUs de MOD 3 y MOD 4."""
import requests, base64, os, json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
with open("config.json", encoding="utf-8-sig") as f: C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
PAT = os.environ.get("AZURE_DEVOPS_PAT", "")
t = base64.b64encode(f":{PAT}".encode()).decode()
hdr = {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

# MOD 4 Features + HUs
ids_mod4 = [1162146, 1162193, 1162194, 1169187,
            1163332, 1163333, 1163334, 1163345, 1163351, 1163352]
# MOD 3 HUs relevantes (las no-descartadas)
ids_mod3 = [1083509, 1083510, 1083531, 1133175, 1155945,
            # 9 Features MOD3
            1078353, 1078355, 1078357, 1078358, 1078360, 1078363, 1078365, 1097728, 1217564]

all_ids = ids_mod4 + ids_mod3
r = requests.post(
    f"https://dev.azure.com/{ORG}/{PROJ}/_apis/wit/workitemsbatch?api-version=7.1",
    headers=hdr,
    json={"ids": all_ids, "fields": ["System.Id", "System.Title", "System.WorkItemType"]},
    timeout=20
)
items = sorted(r.json().get("value", []), key=lambda x: x["id"])
print("\n--- MOD 4 (Seguimiento Pagos #1162135) ---")
for wi in items:
    if wi["id"] in ids_mod4:
        tp = wi["fields"]["System.WorkItemType"]
        tt = wi["fields"]["System.Title"]
        print(f"  #{wi['id']} [{tp}]: {tt}")

print("\n--- MOD 3 Features ---")
for wi in items:
    if wi["id"] in [1078353, 1078355, 1078357, 1078358, 1078360, 1078363, 1078365, 1097728, 1217564]:
        print(f"  #{wi['id']}: {wi['fields']['System.Title']}")

print("\n--- MOD 3 HUs activas ---")
for wi in items:
    if wi["id"] in ids_mod3 and wi["fields"]["System.WorkItemType"] == "Historia":
        print(f"  #{wi['id']}: {wi['fields']['System.Title']}")
