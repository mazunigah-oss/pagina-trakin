"""Genera data/geometria.json desde el GeoJSON del plano del dashboard (versión v3 corregida por Fer).

Uso:
    python scripts/geometria_desde_geojson.py data/fuente/plano_dashboard_v3.geojson [data/geometria.json]

El GeoJSON viene en metros con origen abajo-izquierda; la app usa y hacia abajo, así que se invierte el eje y.
Capas: `zona` (ids sitio-XX-acceso / -living / -patio), `sitio` (contorno), `edificio` (ED-1, ED-2) y
`contexto` (líneas de fondo). La geometría se copia tal cual (sin simplificar ni mover vértices).
Los datos de cada terreno (modelo, etapa, superficie) se mantienen del geometria.json actual.
"""
import json
import sys
from pathlib import Path

MARGEN = 2.0
ZONA = {'acceso': 'acceso', 'living': 'living', 'patio': 'fondo_patio'}


def area(pts):
    return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))) / 2


def main():
    origen = Path(sys.argv[1])
    destino = Path(sys.argv[2] if len(sys.argv) > 2 else 'data/geometria.json')
    gj = json.loads(origen.read_text())
    anterior = json.loads(destino.read_text()) if destino.exists() else {}
    xs, ys = [], []

    def recorrer(c):
        if isinstance(c[0], (int, float)):
            xs.append(c[0]); ys.append(c[1])
        else:
            for d in c:
                recorrer(d)

    for f in gj['features']:
        recorrer(f['geometry']['coordinates'])
    x0, y1 = min(xs), max(ys)

    def tr(pts, cerrar=True):
        p = [[round(x - x0 + MARGEN, 2), round(y1 - y + MARGEN, 2)] for x, y in pts]
        return p[:-1] if cerrar and len(p) > 1 and p[0] == p[-1] else p

    zonas, sitios, fondo = [], [], []
    for f in gj['features']:
        p, geom = f['properties'], f['geometry']
        if p['capa'] == 'zona':
            pts = tr(geom['coordinates'][0])
            zonas.append(dict(terreno=f"S-{int(p['sitio']):02d}", zona=ZONA[p['zona']], area_m2=round(area(pts), 1),
                              puntos=pts))
        elif p['capa'] == 'sitio':
            sitios.append(dict(terreno=f"S-{int(p['sitio']):02d}", puntos=tr(geom['coordinates'][0])))
        elif p['capa'] == 'edificio':
            pts = tr(geom['coordinates'][0])
            sitios.append(dict(terreno=p['id'], puntos=pts))
            zonas.append(dict(terreno=p['id'], zona='unica', area_m2=round(area(pts), 1), puntos=pts))
        elif p['capa'] == 'contexto':
            fondo.append(tr(geom['coordinates'], cerrar=False))
    orden = {'acceso': 0, 'living': 1, 'fondo_patio': 2, 'unica': 3}
    zonas.sort(key=lambda z: (z['terreno'].startswith('ED'), z['terreno'], orden[z['zona']]))
    sitios.sort(key=lambda s: (s['terreno'].startswith('ED'), s['terreno']))
    terrenos = anterior.get('terrenos') or [dict(codigo=s['terreno'], tipo='edificio' if s['terreno'].startswith('ED')
                                                 else 'sitio', nombre=s['terreno']) for s in sitios]
    out = dict(fuente=origen.name, unidad='m', ancho=round(max(xs) - x0 + 2 * MARGEN, 2),
               alto=round(y1 - min(ys) + 2 * MARGEN, 2), terrenos=terrenos, zonas=zonas, fondo=fondo, sitios=sitios)
    destino.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')))
    print(f'{len(zonas)} terrazas, {len(sitios)} contornos, {len(fondo)} líneas de fondo → {destino}')


if __name__ == '__main__':
    main()
