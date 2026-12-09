"""
Baixa estradas e ramais do OpenStreetMap (Overpass API) na caixa do piloto.

Pega todas as vias (highway=*), inclusive trilhas e ramais (track, path, unclassified),
que são os vetores de acesso ao desmatamento.
Saída: dados/brutos/osm/vias_regiao.geojson (EPSG:4326), com os campos highway, name,
surface e osm_id.

Uso:
    python scripts\\baixar_osm.py
"""
import json
import os

import requests

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAIDA = os.path.join(RAIZ, "dados", "brutos", "osm", "vias_regiao.geojson")

# Caixa do piloto (lon/lat), igual à de carregar_bases.ps1
XMIN, YMIN, XMAX, YMAX = -58.81, -13.26, -57.10, -11.77
OVERPASS = "https://overpass-api.de/api/interpreter"

CONSULTA = f"""
[out:json][timeout:240];
way["highway"]({YMIN},{XMIN},{YMAX},{XMAX});
out tags geom;
"""


def main():
    r = requests.post(OVERPASS, data={"data": CONSULTA}, timeout=300,
                      headers={"User-Agent": "piloto-geomonitoramento/1.0"})
    r.raise_for_status()
    feicoes = []
    for el in r.json()["elements"]:
        if el.get("type") != "way" or "geometry" not in el:
            continue
        tags = el.get("tags", {})
        feicoes.append({
            "type": "Feature",
            "properties": {
                "osm_id": el["id"],
                "highway": tags.get("highway"),
                "name": tags.get("name"),
                "surface": tags.get("surface"),
            },
            "geometry": {
                "type": "LineString",
                "coordinates": [[p["lon"], p["lat"]] for p in el["geometry"]],
            },
        })
    os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
    with open(SAIDA, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": feicoes}, f, ensure_ascii=False)
    print(f"osm/vias_regiao: {len(feicoes)} vias")


if __name__ == "__main__":
    main()
