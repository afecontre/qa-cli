#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
qa.py - Punto de entrada unico del toolkit QA Sura

Uso:
    py qa.py <comando> [argumentos]
    py qa.py --help
"""

import os
import subprocess
import sys

# ---------------------------------------------------------------------------
# Mapa de comandos: nombre -> (script, descripcion corta, ejemplo de uso)
# ---------------------------------------------------------------------------
COMANDOS = {
    "verificar": (
        "verificar.py",
        "Diagnostica el setup: Python, config, PAT y conexion ADO",
        "py qa.py verificar\n"
        "  (ejecutalo la primera vez o cuando algo no funcione)",
    ),
    "crear": (
        "qa-cli.py",
        "Genera TCs con Gherkin en ADO desde una HU o HT",
        "py qa.py crear 1129579\n"
        "  py qa.py crear 1129577 1129578 1129579   (lote)\n"
        "  py qa.py crear --yes 1129577 1129578     (lote sin confirmacion)",
    ),
    "ejecutar": (
        "ejecutar_tcs.py",
        "Ejecuta TCs contra el API y sube evidencia a ADO",
        "py qa.py ejecutar 1129579\n"
        "  py qa.py ejecutar 1129579 --ambiente lab\n"
        "  py qa.py ejecutar 1129579 --ambiente dev --dry-run",
    ),
    "auditar": (
        "auditar_tcs.py",
        "Audita y reporta el estado actual de los TCs de una HU",
        "py qa.py auditar 1129579\n"
        "  py qa.py auditar 1083516 1083517 1083518",
    ),
    "bug": (
        "crear_bug.py",
        "Crea un Bug en ADO a partir de un TC fallido",
        "py qa.py bug\n"
        "  py qa.py bug --tc 1234567\n"
        "  py qa.py bug --tc 1234567 --dry-run",
    ),
    "smoke": (
        "smoke.py",
        "Smoke test rapido de los endpoints (lab sin VPN, dev con VPN)",
        "py qa.py smoke lab\n"
        "  py qa.py smoke dev",
    ),
    "buscar": (
        "buscar_tcs_por_palabra.py",
        "Busca Test Cases en ADO que contengan cierto texto en el titulo",
        'py qa.py buscar "factura devolucion"\n'
        '  py qa.py buscar "radicacion previa" --limite 20',
    ),
}

# ---------------------------------------------------------------------------
# ANSI colors (funciona en Windows 10+ y VS Code)
# ---------------------------------------------------------------------------
def _ansi(code): return f"\033[{code}m"

RESET  = _ansi(0)
BOLD   = _ansi(1)
CYAN   = _ansi(96)
GREEN  = _ansi(92)
YELLOW = _ansi(93)
DIM    = _ansi(2)


def _soporte_color():
    return sys.stdout.isatty() or os.environ.get("TERM") or os.environ.get("WT_SESSION")


def c(texto, color):
    return f"{color}{texto}{RESET}" if _soporte_color() else texto


# ---------------------------------------------------------------------------
# Ayuda
# ---------------------------------------------------------------------------
BANNER = """
╔══════════════════════════════════════════════════════════════╗
║        QA Toolkit — Azure DevOps · Sura Colombia            ║
║        Iniciativa SIIFA · Quality Engineering               ║
╚══════════════════════════════════════════════════════════════╝"""

SETUP = """
Setup (primera vez):
  1. cp config.json.example config.json     → configura tu usuario
  2. cp set_env.ps1.example set_env.ps1     → configura tus credenciales
  3. . .\\set_env.ps1                        → carga las credenciales
  4. pip install -r requirements.txt        → instala dependencias Python"""


def _estado_setup():
    """Retorna una linea rapida de estado de setup para mostrar en el banner."""
    import json as _json
    cfg_ok  = os.path.exists("config.json")
    pat_ok  = bool(os.environ.get("AZURE_DEVOPS_PAT", "").strip())

    if cfg_ok and pat_ok:
        try:
            with open("config.json", encoding="utf-8-sig") as f:
                cfg = _json.load(f)
            org  = cfg.get("organization", "?")
            proj = cfg.get("project", "?")
            return c(f"  config.json \u2713  |  PAT \u2713  |  {org}/{proj}", GREEN)
        except Exception:
            pass
    partes = []
    partes.append(c("config.json " + ("\u2713" if cfg_ok else "\u2717 no encontrado"), GREEN if cfg_ok else YELLOW))
    partes.append(c("PAT " + ("\u2713" if pat_ok else "\u2717 no configurada"), GREEN if pat_ok else YELLOW))
    return "  " + "  |  ".join(partes)


def mostrar_ayuda(comando=None):
    if comando and comando in COMANDOS:
        script, desc, ejemplos = COMANDOS[comando]
        print(f"\n{c(BANNER, CYAN)}")
        print(f"\n{c(BOLD + comando.upper(), GREEN)}")
        print(f"  {desc}\n")
        print(f"{c('Script:', BOLD)} {script}")
        print(f"\n{c('Ejemplos:', BOLD)}")
        for linea in ejemplos.split("\n"):
            print(f"  {c(linea.strip(), YELLOW)}")
        print()
        return

    cfg_ok = os.path.exists("config.json")
    pat_ok = bool(os.environ.get("AZURE_DEVOPS_PAT", "").strip())
    es_primera_vez = not cfg_ok or not pat_ok

    print(f"\n{c(BANNER, CYAN)}")
    print(_estado_setup())

    if es_primera_vez:
        print()
        print(c("  Primera vez aqui? Ejecuta esto primero:", YELLOW))
        print(f"  {c('py qa.py verificar', YELLOW)}")

    print(f"\n{c('Uso:', BOLD)}  py qa.py <comando> [argumentos]\n")
    print(c("Comandos disponibles:", BOLD))

    ancho = max(len(k) for k in COMANDOS) + 2
    for nombre, (_, desc, _) in COMANDOS.items():
        pad = " " * (ancho - len(nombre))
        # Destacar verificar como punto de partida
        color = YELLOW if nombre == "verificar" else GREEN
        print(f"  {c(nombre, color)}{pad}{desc}")

    print(f"\n{c('Ejemplos rapidos:', BOLD)}")
    print(f"  {c('py qa.py crear   1129579', YELLOW)}")
    print(f"  {c('py qa.py auditar 1129579', YELLOW)}")
    print(f"  {c('py qa.py ejecutar 1129579 --ambiente lab', YELLOW)}")
    print(f"  {c('py qa.py bug --tc 1234567', YELLOW)}")
    print(f"  {c('py qa.py smoke lab', YELLOW)}")
    print(f"  {c('py qa.py buscar \"factura devolucion\"', YELLOW)}")
    print(f"\n{c('Ayuda de un comando especifico:', BOLD)}")
    print(f"  py qa.py --help <comando>   (ej: py qa.py --help crear)")
    print(c(SETUP, DIM))
    print()


# ---------------------------------------------------------------------------
# Dispatch
# ---------------------------------------------------------------------------
def main():
    args = sys.argv[1:]

    # Sin argumentos o --help global
    if not args or args[0] in ("-h", "--help", "help", "ayuda"):
        # py qa.py --help crear  →  ayuda especifica
        if len(args) == 2 and args[0] in ("-h", "--help"):
            mostrar_ayuda(args[1])
        else:
            mostrar_ayuda()
        return

    comando = args[0].lower()
    args_extra = args[1:]

    if comando not in COMANDOS:
        print(f"\n  {c('[ERROR]', YELLOW)} Comando desconocido: '{comando}'")
        print(f"  Comandos disponibles: {c(', '.join(COMANDOS), GREEN)}")
        print(f"\n  Ejecuta {c('py qa.py --help', YELLOW)} para ver todos los ejemplos.\n")
        sys.exit(1)

    script, _, _ = COMANDOS[comando]
    script_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), script)

    if not os.path.exists(script_path):
        print(f"\n  {c('[ERROR]', YELLOW)} Script no encontrado: {script}")
        print(f"  Ruta esperada: {script_path}\n")
        sys.exit(1)

    resultado = subprocess.run([sys.executable, script_path] + list(args_extra))
    sys.exit(resultado.returncode)


if __name__ == "__main__":
    main()
