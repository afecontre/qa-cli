# -*- coding: utf-8 -*-
"""
02_organizacion_1242641.py - HT 1242641 "Resolver Referencias Organization desde el Bundle del RDA".

Publica 3 mensajes (uno por escenario) y deja, por cada TC, su JSON, su Excel y el log de su ventana:
  TC 1258884  exitoso            las tres Organizations COUPLED
  TC 1258886  faltan_gestor      gestor farmaceutico que no existe en el Bundle -> DECOUPLED (emulado)
  TC 1258886  faltan_ips_gestor  IPS y gestor que no existen en el Bundle -> DECOUPLED (emulado)

Es un envoltorio de e2e_organizacion_rda.py (mismo codigo, sin cambios).
Requiere: GCP_TOKEN (00_preparar.ps1), kubectl, y permiso de lectura de metricas en Cloud Monitoring
(si no lo tiene, el script falla DESPUES de guardar log_rda_medications_*.txt: enviar ese archivo igual).

Uso:
  py 02_organizacion_1242641.py                 # solo muestra el plan, no publica nada
  py 02_organizacion_1242641.py --ejecutar      # publica y captura (espera 180 s por caso, ~10 min en total)
  py 02_organizacion_1242641.py --ejecutar --caso exitoso
Salida: output/HT_1242641/<fecha_hora>/
"""
import os
import runpy
import sys

RAIZ = os.path.dirname(os.path.abspath(__file__))
os.chdir(RAIZ)
sys.path.insert(0, RAIZ)
sys.argv[0] = os.path.join(RAIZ, "e2e_organizacion_rda.py")
runpy.run_path(sys.argv[0], run_name="__main__")
