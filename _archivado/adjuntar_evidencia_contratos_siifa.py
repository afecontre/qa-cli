# -*- coding: utf-8 -*-
"""
adjuntar_evidencia_contratos_siifa.py — Redistribuye a nivel de Caso de Prueba
la evidencia REAL que ya existe (adjunta) en las Historias tecnicas padre
#1033017 y #1033016 ("Contrato ARIBA -> OHI -> Firestore -> SIIFA", creacion
y modificacion de contratos, contrato CW2238091).

El gate 'Test Design and Execution' audita Evidencia a nivel de Caso de
Prueba, no de Historia tecnica, por eso no la reconoce aunque ya exista.
Este script NO fabrica nada nuevo: descarga el archivo ya adjunto en la HT
(HT-1033017-Evidencia.xlsx / HT-1033016-Evidencia.xlsx, 11 capturas reales
de ARIBA + logs de Cloud Run del integrador-siifa para el contrato
CW2238091) y lo adjunta tal cual a cada Caso de Prueba hijo.

No toca 1033242 ni 1042843 en su campo de Redaccion (Description placeholder
sin contenido real que reformatear) — solo les adjunta la evidencia de
Evidencia donde aplica (1033242 si, por ser hijo de 1033016; 1042843 no,
porque es hijo de una HT distinta -1038379- sin evidencia real disponible).

Uso:
    . .\\set_env.ps1
    py adjuntar_evidencia_contratos_siifa.py            # dry-run
    py adjuntar_evidencia_contratos_siifa.py --apply    # aplica de verdad
"""
import argparse, os, base64, requests, json, io, sys, re

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
BASE = f"https://dev.azure.com/{ORG}/{PROJ}"
API = "7.1"
pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()


def _h(patch=False, binario=False):
    tok = base64.b64encode(f":{pat}".encode()).decode()
    h = {"Authorization": f"Basic {tok}"}
    if binario:
        h["Content-Type"] = "application/octet-stream"
    elif patch:
        h["Content-Type"] = "application/json-patch+json"
    return h


# GUID del adjunto real ya existente en la HT padre (mismo archivo en ambas,
# 11 capturas: contrato en ARIBA + logs Cloud Run integrador-siifa)
GUID_EVIDENCIA_REAL = "7373ce27-609f-4c15-a17a-3c1b77d465fc"
NOMBRE_ORIGEN = "HT-1033017-Evidencia.xlsx"

# TC -> HT padre, para el nombre y la nota del comentario
DESTINOS = {
    1113358: 1033017,
    1033249: 1033017,
    1113366: 1033016,
    1113370: 1033016,
    1033242: 1033016,
}

NOTA = (
    "Evidencia de ejecución adjuntada. Corresponde a la evidencia real ya "
    "existente en la Historia técnica padre #{ht} ({archivo}: capturas del "
    "contrato en ARIBA y logs de Cloud Run del integrador-siifa para el "
    "contrato CW2238091, flujo ARIBA→OHI→Firestore→SIIFA). Se redistribuye "
    "a este Caso de prueba porque el gate de Excelencia Técnica audita "
    "Evidencia a nivel de Caso de prueba, no de Historia técnica. No se "
    "generó evidencia nueva."
)


def descargar_evidencia():
    url = f"{BASE}/_apis/wit/attachments/{GUID_EVIDENCIA_REAL}?fileName={NOMBRE_ORIGEN}&api-version={API}"
    r = requests.get(url, headers=_h(), timeout=30)
    r.raise_for_status()
    return r.content


def subir_adjunto(contenido, nombre):
    url = f"{BASE}/_apis/wit/attachments?fileName={nombre}&api-version={API}"
    r = requests.post(url, headers=_h(binario=True), data=contenido, timeout=60)
    if r.status_code not in (200, 201):
        raise RuntimeError(f"upload fallo: {r.status_code} {r.text[:200]}")
    return r.json()["url"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    dry = not args.apply

    if not pat:
        raise SystemExit("ERROR: ejecuta primero . .\\set_env.ps1")

    print(f"\n{'[DRY-RUN] ' if dry else '[APLICANDO CAMBIOS REALES] '}Adjuntar evidencia real de contratos ARIBA-OHI-SIIFA a Casos de Prueba\n")

    contenido = descargar_evidencia()
    print(f"Evidencia origen: {NOMBRE_ORIGEN} ({len(contenido)} bytes, 11 capturas)\n")

    for tc, ht in DESTINOS.items():
        nombre = f"TC-{tc}-Evidencia.xlsx"
        nota = NOTA.format(ht=ht, archivo=NOMBRE_ORIGEN)
        print("=" * 70)
        print(f"#{tc} (hijo de HT #{ht}) <- adjuntar {nombre}")
        print(f"  Comentario: {nota[:120]}...")
        if dry:
            print("  [dry-run] no se sube ni se adjunta")
            continue
        att_url = subir_adjunto(contenido, nombre)
        ops = [
            {
                "op": "add",
                "path": "/relations/-",
                "value": {
                    "rel": "AttachedFile",
                    "url": att_url,
                    "attributes": {"comment": "Evidencia real de ejecución (redistribuida desde HT padre)"},
                },
            },
            {"op": "add", "path": "/fields/System.History", "value": nota},
        ]
        r = requests.patch(f"{BASE}/_apis/wit/workitems/{tc}?api-version={API}", headers=_h(True), json=ops, timeout=20)
        ok = r.status_code in (200, 201)
        print(f"  {'[OK]' if ok else '[ERROR] ' + r.text[:250]}")


if __name__ == "__main__":
    main()
