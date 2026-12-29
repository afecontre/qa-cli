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

# Consolas Windows con codepage heredado (cp1252) revientan al imprimir
# tildes/emes/cajas Unicode del banner. Forzamos UTF-8 en stdout/stderr.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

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
    "catalogar": (
        "catalogar_tc.py",
        "Genera el esqueleto JSON para tcs_catalog.json desde un TC de ADO",
        "py qa.py catalogar 1177770\n"
        "  py qa.py catalogar 1177770 1177771 1177772   (lote)",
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


def _preguntar(mensaje, default=None):
    """input() con valor por defecto mostrado entre corchetes."""
    sufijo = f" [{default}]" if default else ""
    resp = input(f"{mensaje}{sufijo}: ").strip()
    return resp if resp else (default or "")


def _preguntar_ids(mensaje):
    """Pide uno o mas IDs numericos (separados por espacio o coma). Vacio = cancelar."""
    while True:
        resp = input(f"{mensaje}\n  (separa varios con espacio o coma, ENTER vacio para volver al menu): ").strip()
        if not resp:
            return None
        crudos = [p for p in resp.replace(",", " ").split() if p]
        validos = [p for p in crudos if p.isdigit()]
        invalidos = [p for p in crudos if not p.isdigit()]
        if invalidos:
            print(f"  {c('[!]', YELLOW)} Ignorando valores no numericos: {', '.join(invalidos)}")
        if validos:
            return validos
        print(f"  {c('[!]', YELLOW)} No ingresaste ningun ID valido, intenta de nuevo.\n")


def _preguntar_si_no(mensaje, default_si=False):
    sugerido = "S/n" if default_si else "s/N"
    resp = input(f"{mensaje} ({sugerido}): ").strip().lower()
    if not resp:
        return default_si
    return resp in ("s", "si", "sí", "y", "yes")


def _preguntar_opcion(mensaje, opciones, default):
    resp = input(f"{mensaje} ({'/'.join(opciones)}) [{default}]: ").strip().lower()
    return resp if resp in opciones else default


def _ejecutar_script(script, args_extra):
    """Corre un script del toolkit como subproceso y retorna su returncode."""
    script_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), script)
    if not os.path.exists(script_path):
        print(f"\n  {c('[ERROR]', YELLOW)} Script no encontrado: {script}")
        print(f"  Ruta esperada: {script_path}\n")
        return 1
    resultado = subprocess.run([sys.executable, script_path] + list(args_extra))
    return resultado.returncode


def modo_guiado():
    """Menu interactivo: pregunta que se quiere hacer y arma los argumentos por ti.
    Pensado para quien no se sabe de memoria los comandos ni los flags."""
    print(f"\n{c(BANNER, CYAN)}")
    print(_estado_setup())

    cfg_ok = os.path.exists("config.json")
    pat_ok = bool(os.environ.get("AZURE_DEVOPS_PAT", "").strip())
    if not cfg_ok or not pat_ok:
        print()
        print(c("  Parece que es tu primera vez o falta configuracion.", YELLOW))
        if _preguntar_si_no("  ¿Quieres correr el diagnostico 'verificar' ahora?", default_si=True):
            _ejecutar_script("verificar.py", [])
            print()

    nombres = list(COMANDOS.keys())

    while True:
        print(f"\n{c('¿Qué quieres hacer?', BOLD)}\n")
        for i, nombre in enumerate(nombres, 1):
            _, desc, _ = COMANDOS[nombre]
            print(f"  {c(str(i), GREEN)}) {nombre:<10}{desc}")
        print(f"  {c('0', DIM)}) salir")

        eleccion = input("\nElige un numero: ").strip()
        if eleccion in ("0", "q", "salir", "exit", ""):
            print("\nHasta luego.\n")
            return
        if not eleccion.isdigit() or not (1 <= int(eleccion) <= len(nombres)):
            print(f"  {c('[!]', YELLOW)} Opcion invalida, elige un numero del menu.")
            continue

        comando = nombres[int(eleccion) - 1]
        script, _, _ = COMANDOS[comando]
        args_extra = None

        if comando == "verificar":
            args_extra = []

        elif comando == "crear":
            ids = _preguntar_ids("\nID(s) de la Historia de Usuario o Historia Tecnica a la que generarle Test Cases")
            if ids is None:
                continue
            sin_confirmar = _preguntar_si_no("¿Aplicar sin pedirte confirmacion HU por HU?", default_si=False)
            args_extra = (["--yes"] if sin_confirmar else []) + ids

        elif comando == "ejecutar":
            ids = _preguntar_ids("\nID de la HU o HT cuyos Test Cases quieres ejecutar")
            if ids is None:
                continue
            ambiente = _preguntar_opcion("Ambiente", ["lab", "dev"], "lab")
            dry = _preguntar_si_no("¿Modo dry-run (no sube evidencia real a ADO)?", default_si=False)
            args_extra = [ids[0], "--ambiente", ambiente] + (["--dry-run"] if dry else [])

        elif comando == "auditar":
            ids = _preguntar_ids("\nID(s) de la HU o HT a auditar")
            if ids is None:
                continue
            args_extra = ids

        elif comando == "bug":
            print(c("\n  Este comando te ira preguntando los datos uno por uno.", DIM))
            dry = _preguntar_si_no("¿Modo dry-run (no crea el Bug real en ADO)?", default_si=False)
            args_extra = (["--dry-run"] if dry else [])

        elif comando == "smoke":
            ambiente = _preguntar_opcion("Ambiente (lab funciona sin VPN, dev requiere VPN)", ["lab", "dev"], "lab")
            args_extra = [ambiente]

        elif comando == "buscar":
            texto = ""
            while not texto:
                texto = input("\nTexto a buscar en el titulo de los Test Cases: ").strip()
                if not texto:
                    print(f"  {c('[!]', YELLOW)} Escribe algo para buscar.")
            limite = _preguntar("Maximo de resultados", default="20")
            args_extra = [texto, "--limite", limite]

        elif comando == "catalogar":
            ids = _preguntar_ids("\nID(s) del TC de ADO para generar entrada en tcs_catalog.json")
            if ids is None:
                continue
            args_extra = ids

        if args_extra is None:
            continue

        print()
        _ejecutar_script(script, args_extra)

        if not _preguntar_si_no("\n¿Quieres hacer algo mas?", default_si=True):
            print("\nHasta luego.\n")
            return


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

    print()
    print(c("  ¿No te sabes los comandos de memoria? Corre 'py qa.py' sin argumentos", DIM))
    print(c("  y te va preguntando paso a paso que necesitas (modo guiado).", DIM))

    print(f"\n{c('Uso:', BOLD)}  py qa.py <comando> [argumentos]\n")
    print(c("Comandos disponibles:", BOLD))

    ancho = max(len(k) for k in COMANDOS) + 2
    for nombre, (_, desc, _) in COMANDOS.items():
        pad = " " * (ancho - len(nombre))
        # Destacar verificar como punto de partida
        color = YELLOW if nombre == "verificar" else GREEN
        print(f"  {c(nombre, color)}{pad}{desc}")

    print(f"\n{c('Ejemplos rapidos:', BOLD)}")
    print(f"  {c('py qa.py', YELLOW)}                      (modo guiado, te pregunta todo paso a paso)")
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

    # Sin argumentos -> modo guiado (pensado para quien no se sabe los comandos)
    if not args:
        try:
            modo_guiado()
        except KeyboardInterrupt:
            print("\n\nCancelado.\n")
        return

    # --help global o de un comando puntual
    if args[0] in ("-h", "--help", "help", "ayuda"):
        # py qa.py --help crear  →  ayuda especifica
        if len(args) == 2 and args[0] in ("-h", "--help"):
            mostrar_ayuda(args[1])
        else:
            mostrar_ayuda()
        return

    comando = args[0].lower()
    args_extra = args[1:]

    if comando in ("guiado", "menu", "wizard"):
        try:
            modo_guiado()
        except KeyboardInterrupt:
            print("\n\nCancelado.\n")
        return

    if comando not in COMANDOS:
        print(f"\n  {c('[ERROR]', YELLOW)} Comando desconocido: '{comando}'")
        print(f"  Comandos disponibles: {c(', '.join(COMANDOS), GREEN)}")
        print(f"  O corre {c('py qa.py', YELLOW)} sin argumentos para el modo guiado.")
        print(f"\n  Ejecuta {c('py qa.py --help', YELLOW)} para ver todos los ejemplos.\n")
        sys.exit(1)

    script, _, _ = COMANDOS[comando]
    sys.exit(_ejecutar_script(script, args_extra))


if __name__ == "__main__":
    main()
