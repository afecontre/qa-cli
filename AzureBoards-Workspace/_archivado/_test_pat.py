import os, base64, requests

pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()
if not pat:
    print("ERROR: AZURE_DEVOPS_PAT no esta en el entorno")
    exit(1)

print(f"PAT longitud: {len(pat)}")
token = base64.b64encode(f":{pat}".encode()).decode()
headers = {"Authorization": f"Basic {token}"}

url = "https://dev.azure.com/SuraColombia/Gerencia_Tecnologia/_apis/wit/workitems/1225184?api-version=7.1"
r = requests.get(url, headers=headers, timeout=10)
print(f"GET workitem 1225184: HTTP {r.status_code}")
if r.status_code == 200:
    print("PAT VALIDO - OK para operar")
    t = r.json().get("fields", {}).get("System.Title","")
    print(f"  Titulo: {t}")
elif r.status_code == 401:
    print("PAT INVALIDO O EXPIRADO")
    print(f"Renueva en: https://dev.azure.com/SuraColombia/_usersSettings/tokens")
else:
    print(f"Respuesta: {r.text[:200]}")
