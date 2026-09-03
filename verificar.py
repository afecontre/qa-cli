# -*- coding: utf-8 -*-
"""
verificar.py - Diagnostico de setup del QA Toolkit.

Revisa que todo este correctamente configurado antes de empezar a trabajar.
Ejecutalo la primera vez que uses el toolkit, o si algo no funciona.

Uso:
    py qa.py verificar
    py verificar.py
"""

import base64
import json
import os
import subprocess
import sys

# Consolas Windows con codepage heredado (cp1252) revientan al imprimir
# los iconos Unicode (check, cruz, etc). Forzamos UTF-8 en stdout/stderr.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


# ---------------------------------------------------------------------------
# ANSI colors
# ---------------------------------------------------------------------------
def _c(t, code): return f"\033[{code}m{t}\033[0m" if sys.stdout.isatty() else t

OK    = lambda t: _c(t, "92")   # verde
ERR   = lambda t: _c(t, "91")   # rojo
WARN  = lambda t: _c(t, "93")   # amarillo
BOLD  = lambda t: _c(t, "1")
DIM   = lambda t: _c(t, "2")


def icono(estado):
    if estado is True:  return OK("✓")
    if estado is False: return ERR("✗")
    return WARN("!")                # None = advertencia opcional


def imprimir(estado, mensaje, detalle=None):
    print(f"  {icono(estado)}  {mensaje}")
    if detalle:
        print(f"      {DIM(detalle)}")


# ---------------------------------------------------------------------------
# Checks individuales
# ---------------------------------------------------------------------------
def check_python():
    v = sys.version_info
    ok = v >= (3, 8)
    msg = f"Python {v.major}.{v.minor}.{v.micro}"
    detalle = None if ok else "Necesitas Python 3.8 o superior  →  https://python.org/downloads"
    return ok, msg, detalle


def check_requests():
    try:
        import requests as r
        return True, f"requests {r.__version__} instalado", None
    except ImportError:
        return False, "requests NO instalado", "Ejecuta:  pip install -r requirements.txt"


def check_config():
    if not os.path.exists("config.json"):
        return (
            False,
            "config.json NO encontrado",
            "Ejecuta:  cp config.json.example config.json   y completa tus datos",
        )
    try:
        with open("config.json", encoding="utf-8-sig") as f:
            cfg = json.load(f)
    except Exception as e:
        return False, "config.json tiene errores de formato", f"Error: {e}"

    faltantes = [c for c in ("organization", "project", "user_email") if not cfg.get(c)]
    if faltantes:
        return (
            False,
            f"config.json incompleto (faltan: {', '.join(faltantes)})",
            "Edita config.json y completa los campos marcados",
        )

    ejemplo = ["TU_ORGANIZACION", "TU_PROYECTO", "tu.correo@empresa.com"]
    defaults_sin_cambiar = [v for v in ejemplo if v in cfg.values()]
    if defaults_sin_cambiar:
        return (
            False,
            "config.json tiene valores de ejemplo sin cambiar",
            f"Edita config.json y reemplaza los valores de plantilla",
        )

    return True, f"config.json  →  {cfg['organization']} / {cfg['project']}", None


def check_pat():
    pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()
    if not pat:
        return (
            False,
            "AZURE_DEVOPS_PAT no esta configurada",
            "Ejecuta:  . .\\set_env.ps1   (si no tienes set_env.ps1, crea uno desde set_env.ps1.example)",
        )
    return True, f"AZURE_DEVOPS_PAT configurada ({len(pat)} caracteres)", None


def check_conexion_ado():
    pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()
    if not pat:
        return None, "Conexion ADO no verificada (falta PAT)", None

    if not os.path.exists("config.json"):
        return None, "Conexion ADO no verificada (falta config.json)", None

    try:
        with open("config.json", encoding="utf-8-sig") as f:
            cfg = json.load(f)
        org  = cfg.get("organization", "")
        proj = cfg.get("project", "")

        import requests as req
        token = base64.b64encode(f":{pat}".encode()).decode()
        headers = {"Authorization": f"Basic {token}", "Content-Type": "application/json"}
        # Validamos contra los tipos de work item del proyecto: existe siempre
        # (a diferencia de un WI puntual, que se puede borrar/archivar) y ya
        # exige el scope Work Items igual que un GET de work item normal.
        url = f"https://dev.azure.com/{org}/{proj}/_apis/wit/workitemtypes?api-version=7.1"
        r = req.get(url, headers=headers, timeout=10)

        if r.status_code == 200:
            usuario = ""
            try:
                r2 = req.get("https://app.vssps.visualstudio.com/_apis/profile/profiles/me?api-version=7.1",
                             headers=headers, timeout=5)
                if r2.status_code == 200:
                    usuario = r2.json().get("displayName", "")
            except Exception:
                pass
            return True, f"Conexion ADO OK  →  {org}/{proj}  ({usuario})", None
        if r.status_code == 401:
            return (
                False,
                "PAT invalido o expirado",
                f"Renueva tu PAT en:  https://dev.azure.com/{org}/_usersSettings/tokens",
            )
        if r.status_code == 403:
            return (
                False,
                "PAT sin permisos suficientes",
                "El PAT necesita scopes: Work Items (Read & Write) + Test Management (Read & Write)",
            )
        return False, f"ADO respondio HTTP {r.status_code}", None
    except Exception as e:
        return False, "No se pudo conectar a Azure DevOps", f"Error de red: {e}"


def check_apikey_lab():
    key = os.environ.get("SURA_APIKEY_LAB", "").strip()
    if not key:
        return (
            None,
            "SURA_APIKEY_LAB no configurada  (opcional)",
            "Necesaria para:  py qa.py ejecutar  y  py qa.py smoke\n"
            "      Agrega la variable en set_env.ps1",
        )
    return True, f"SURA_APIKEY_LAB configurada ({len(key)} caracteres)", None


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    print(f"\n{BOLD('Verificando setup del QA Toolkit...')}\n")

    resultados = []

    # -- Checks obligatorios -------------------------------------------------
    for fn in (check_python, check_requests, check_config, check_pat, check_conexion_ado):
        estado, msg, detalle = fn()
        imprimir(estado, msg, detalle)
        if estado is not False:     # True o None (advertencia) cuentan como OK
            resultados.append(True)
        else:
            resultados.append(False)

    print()

    # -- Checks opcionales ---------------------------------------------------
    estado, msg, detalle = check_apikey_lab()
    imprimir(estado, msg, detalle)

    # -- Resumen -------------------------------------------------------------
    ok_count = sum(resultados)
    total    = len(resultados)

    print()
    if all(resultados):
        print(f"  {OK(BOLD(f'Todo OK ({ok_count}/{total}).'))} El toolkit esta listo para usar.")
        print(f"\n  Primer comando:  {WARN('py qa.py crear <ID_HU>')}\n")
    else:
        fallidos = total - ok_count
        print(f"  {ERR(BOLD(f'{fallidos} problema(s) encontrado(s).'))} Revisa los errores marcados con  ✗  y sigue las instrucciones.")
        print(f"\n  Cuando lo corrijas, vuelve a ejecutar:  {WARN('py qa.py verificar')}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
