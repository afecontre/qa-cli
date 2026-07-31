# -*- coding: utf-8 -*-
"""aplicar_patch_e2e.py - Parcha ejecutar_tcs.py para soportar TCs tipo e2e_devolucion,
sin necesitar descargar el archivo completo de nuevo. Hace backup antes de escribir.

Uso: py aplicar_patch_e2e.py
"""
import shutil
from datetime import datetime

RUTA = "ejecutar_tcs.py"

VIEJO = '''    print(f"        [EXEC] {tc_config['method']} {tc_config['path_template'][:45]}...")
    resultado = ejecutar_endpoint(tc_config, ambiente_config, dry_run=dry_run)

    if not dry_run:
        validaciones = aplicar_validaciones(resultado, tc_config)
        pasaron = todas_pasaron(validaciones)
        ok_v = sum(1 for v in validaciones if v["paso"])
        print(f"        [VALID] {ok_v}/{len(validaciones)} validaciones pasaron")
    else:
        validaciones = []
        pasaron = True'''

NUEVO = '''    if tc_config.get("tipo") == "e2e_devolucion":
        print(f"        [EXEC] E2E colas -> process={tc_config['e2e']['process']}")
        from e2e_adapter import ejecutar_e2e
        resultado, validaciones = ejecutar_e2e(tc_config, dry_run=dry_run,
                                               tc_id=tc_id, ejecutor=ejecutor)
        pasaron = todas_pasaron(validaciones) if not dry_run else True
        if not dry_run:
            ok_v = sum(1 for v in validaciones if v["paso"])
            print(f"        [VALID] {ok_v}/{len(validaciones)} validaciones pasaron")
    else:
        print(f"        [EXEC] {tc_config['method']} {tc_config['path_template'][:45]}...")
        resultado = ejecutar_endpoint(tc_config, ambiente_config, dry_run=dry_run)
        if not dry_run:
            validaciones = aplicar_validaciones(resultado, tc_config)
            pasaron = todas_pasaron(validaciones)
            ok_v = sum(1 for v in validaciones if v["paso"])
            print(f"        [VALID] {ok_v}/{len(validaciones)} validaciones pasaron")
        else:
            validaciones = []
            pasaron = True'''


def main():
    with open(RUTA, encoding="utf-8") as f:
        contenido = f.read()

    if NUEVO in contenido:
        print("[OK] El patch ya estaba aplicado. Nada que hacer.")
        return

    if VIEJO not in contenido:
        print("[ERROR] No se encontro el bloque esperado en ejecutar_tcs.py.")
        print("        Puede que el archivo ya haya sido modificado de otra forma.")
        print("        Pega el contenido de procesar_tc() para revisar manualmente.")
        return

    backup = f"{RUTA}.bak_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    shutil.copy(RUTA, backup)
    print(f"[BACKUP] {backup}")

    contenido_nuevo = contenido.replace(VIEJO, NUEVO)
    with open(RUTA, "w", encoding="utf-8") as f:
        f.write(contenido_nuevo)

    print("[OK] Patch aplicado correctamente sobre ejecutar_tcs.py")
    print("     Ahora los TCs con \"tipo\": \"e2e_devolucion\" se ejecutan via e2e_adapter.py")


if __name__ == "__main__":
    main()
