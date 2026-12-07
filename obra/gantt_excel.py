"""Lee la carta Gantt en Excel (semanas en columnas) y la convierte al programa de la app.

Formato del Excel (Gantt Casas Loma La Cruz):
  - una fila con la fecha del lunes de cada semana y, justo debajo, otra con el viernes;
  - filas de tareas con el nombre en la columna B y, en cada semana, los sitios que se trabajan:
    "6-5" = sitios 6 y 5, "25" = sitio 25.

Por cada sitio el programa va del lunes de su primera tarea ("Entrega de plataformas") al viernes de la tarea
"Relleno compactado" (fila 23 de la carta): en esa fecha las terrazas de acceso y living deberían estar
completas. Las tareas que vienen después (muros, casas) no se consideran.
"""
import io
import re
from datetime import date, datetime, timedelta

import openpyxl

HASTA_TAREA = 'relleno compactado'


def a_fecha(v):
    if isinstance(v, datetime):
        return v.date()
    return v if isinstance(v, date) else None


def sitios_de(v):
    if v is None:
        return []
    if isinstance(v, (int, float)):
        return [int(v)] if 1 <= int(v) <= 48 else []
    return [int(x) for x in re.findall(r'\d+', str(v)) if 1 <= int(x) <= 48]


def _hoja(origen):
    if isinstance(origen, (bytes, bytearray)):
        origen = io.BytesIO(origen)
    return openpyxl.load_workbook(origen, data_only=True).active


def leer(origen):
    """[(fila, tarea, [((lunes, viernes), [sitios])])] de todas las tareas del Excel."""
    ws = _hoja(origen)
    # fila de lunes: la que tiene más fechas; la de viernes es la siguiente
    conteo = {r: sum(a_fecha(c.value) is not None for c in ws[r]) for r in range(1, min(ws.max_row, 30) + 1)}
    fila_ini = max(conteo, key=conteo.get)
    if conteo[fila_ini] < 2:
        raise ValueError('no se encontró la fila de semanas (fechas de lunes y viernes)')
    semanas = {}
    for c in range(1, ws.max_column + 1):
        ini, fin = a_fecha(ws.cell(fila_ini, c).value), a_fecha(ws.cell(fila_ini + 1, c).value)
        if ini and fin:
            semanas[c] = (ini, fin)
    # columnas a la derecha sin fecha en el encabezado: se siguen numerando semana a semana
    ultima = max(semanas)
    for c in range(ultima + 1, ws.max_column + 1):
        ini, fin = semanas[c - 1]
        semanas[c] = (ini + timedelta(days=7), fin + timedelta(days=7))
    tareas = []
    for r in range(fila_ini + 2, ws.max_row + 1):
        nombre = ws.cell(r, 2).value
        if not isinstance(nombre, str) or not nombre.strip():
            continue
        celdas = [(semanas[c], sitios_de(ws.cell(r, c).value)) for c in semanas if sitios_de(ws.cell(r, c).value)]
        if celdas:
            tareas.append((r, nombre.strip(), celdas))
    return tareas


def es_gantt_semanal(contenido: bytes) -> bool:
    try:
        return bool(_tareas_programa(leer(contenido)))
    except Exception:
        return False


def _tareas_programa(tareas, desde_tarea=None, hasta_tarea=HASTA_TAREA):
    if desde_tarea:
        i = next(i for i, t in enumerate(tareas) if desde_tarea.lower() in t[1].lower())
        tareas = tareas[i:]
    if hasta_tarea:
        j = next((i for i, t in enumerate(tareas) if hasta_tarea.lower() in t[1].lower()), None)
        if j is None:
            return []
        tareas = tareas[:j + 1]
    return tareas


def programa(origen, desde_tarea=None, hasta_tarea=HASTA_TAREA):
    """(filas, detalle). filas: [(sitio, inicio, termino, texto)] ordenadas por fecha; detalle: cada tarea y semana."""
    tareas = _tareas_programa(leer(origen), desde_tarea, hasta_tarea)
    if not tareas:
        raise ValueError(f'no se encontró la tarea "{hasta_tarea}" en la carta Gantt')
    detalle, rango = [], {}
    for fila, nombre, celdas in tareas:
        for (ini, fin), sitios in celdas:
            for s in sitios:
                detalle.append((s, nombre, ini, fin, fila))
                i0, f0 = rango.get(s, (ini, fin))
                rango[s] = (min(i0, ini), max(f0, fin))
    texto = f'{tareas[0][1]} → {tareas[-1][1]} (fila {tareas[-1][0]})'
    filas = [(s, *rango[s], texto) for s in sorted(rango, key=lambda s: (rango[s], s))]
    return filas, sorted(detalle, key=lambda x: (x[0], x[2]))


def a_csv(filas) -> bytes:
    lineas = ['sitio;inicio;termino;tarea'] + [f'{s};{i.isoformat()};{f.isoformat()};{t}' for s, i, f, t in filas]
    return ('﻿' + '\n'.join(lineas) + '\n').encode('utf-8')
