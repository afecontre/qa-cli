import requests, base64, os, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
import json

PAT = os.environ["AZURE_DEVOPS_PAT"]
h = {
    "Authorization": "Basic " + base64.b64encode(f":{PAT}".encode()).decode(),
    "Content-Type": "application/json"
}
ids = list(range(1233706, 1233728))
body = {"ids": ids, "fields": ["System.Id","System.Title","System.WorkItemType","System.Parent"]}
r = requests.post(
    "https://dev.azure.com/SuraColombia/Gerencia_Tecnologia/_apis/wit/workitemsbatch?api-version=7.1",
    headers=h, json=body
)
print(f"{'Tipo':<18} {'ID':<10} {'Padre':<10} Titulo")
print("-"*75)
for wi in r.json().get("value", []):
    f = wi["fields"]
    print(f"{f.get('System.WorkItemType',''):<18} #{f.get('System.Id'):<9} -> #{f.get('System.Parent','?'):<8} {f.get('System.Title','')[:40]}")
