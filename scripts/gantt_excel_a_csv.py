"""Convierte la carta Gantt en Excel (formato semanas en columnas) al CSV de programa de la app.

Uso:
    python scripts/gantt_excel_a_csv.py Gantt.xlsx data/carga_inicial/5_programa_gantt.csv

Por cada sitio el programa va del lunes de su primera tarea ("Entrega de plataformas") al viernes de
"Relleno compactado" (fila 23): en esa fecha acceso y living deberían estar completos. Con --desde-tarea y
--hasta-tarea se puede elegir otro tramo. También escribe <salida>_detalle.csv con cada tarea y semana.
No es obligatorio: en "Cargar datos → Programa" se puede subir el Excel directamente.
"""
import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from obra.gantt_excel import HASTA_TAREA, a_csv, programa  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('xlsx')
    ap.add_argument('salida')
    ap.add_argument('--desde-tarea', help='usar solo las tareas desde la primera cuyo nombre contenga este texto')
    ap.add_argument('--hasta-tarea', default=HASTA_TAREA, help='última tarea considerada (por defecto: relleno compactado)')
    a = ap.parse_args()
    filas, detalle = programa(a.xlsx, a.desde_tarea, a.hasta_tarea)
    salida = Path(a.salida)
    salida.write_bytes(a_csv(filas))
    with salida.with_name(salida.stem + '_detalle.csv').open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['sitio', 'tarea', 'inicio', 'termino', 'fila_excel'])
        for s, nombre, ini, fin, fila in detalle:
            w.writerow([s, nombre, ini.isoformat(), fin.isoformat(), fila])
    print(f'{len(filas)} sitios ({filas[0][3]}) → {salida}')


if __name__ == '__main__':
    main()
