import json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

proyectos = {
    1031484: "ARL + MOD 1 - FASE 1 (Contratacion)",
    1124826: "ARL + POLIZA - MOD 2 - FASE 1 (FEV/RIPS)",
    934404:  "EPS - MOD 1 - FASE 1 (Contratacion)",
    1019571: "EPS - MOD 2 - FASE 1 (FEV/RIPS)",
    1078349: "EPS + PRESTACION - MOD 3 (Seg. Facturas)",
    1162135: "EPS + PRESTACION - MOD 4 (Seg. Pagos)",
}

print(f"{'Proyecto':<10} {'Nombre':<43} {'Total':>6}  HU   HT   TC   Bug")
print("-" * 90)
for pid, nombre in proyectos.items():
    try:
        with open(f"inventario_completo_{pid}.json", encoding="utf-8") as f:
            inv = json.load(f)
        tipos = inv.get("por_tipo", {})
        hu  = tipos.get("Historia", 0)
        ht  = tipos.get("Historia tecnica", tipos.get("Historia técnica", 0))
        tc  = tipos.get("Caso de prueba", 0)
        bug = tipos.get("Bug", 0)
        total = inv["total"]
        print(f"{pid:<10} {nombre:<43} {total:>6}  {hu:<4} {ht:<4} {tc:<4} {bug}")
    except FileNotFoundError:
        print(f"{pid:<10} {nombre:<43}  [sin inventario local]")
