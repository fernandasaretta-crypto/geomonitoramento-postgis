"""
Busca e recorta imagens Landsat 8 e 9 (Coleção 2, nível 2: reflectância de superfície)
para as TIs do piloto.

Fonte: Microsoft Planetary Computer, coleção landsat-c2-l2 (acesso público, sem conta;
o endereço de cada arquivo é assinado com um token temporário anônimo).
Lê só o recorte de cada TI direto da nuvem (COG).
Saída: dados/brutos/landsat/<ti>/<data>_<banda>.tif em SIRGAS 2000 / UTM 21S, 30 m.
Valores em número digital da Coleção 2; reflectância = DN * 0.0000275 - 0.2.
A banda qa_pixel traz a máscara de nuvem e sombra (bits 3 e 4).

Uso (com o Python do QGIS):
    scripts\\gdal.bat python scripts\\baixar_landsat.py 2025-06-01 2025-08-31
"""
import os
import sys
from collections import defaultdict

import requests
from osgeo import gdal

gdal.UseExceptions()
gdal.SetConfigOption("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
gdal.SetConfigOption("GDAL_HTTP_MAX_RETRY", "4")
gdal.SetConfigOption("GDAL_HTTP_RETRY_DELAY", "2")

STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
TOKEN = "https://planetarycomputer.microsoft.com/api/sas/v1/token/landsat-c2-l2"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAIDA = os.path.join(RAIZ, "dados", "brutos", "landsat")

# Mesmos recortes dos scripts do Sentinel (TI + 10 km + 1 km de folga)
RECORTES = {
    "manoki": {"utm": (372600, 8553600, 469300, 8646600),
               "lonlat": (-58.175, -13.083, -57.282, -12.240)},
    "menku":  {"utm": (322600, 8627100, 368500, 8679200),
               "lonlat": (-58.632, -12.417, -58.208, -11.943)},
}
BANDAS = ["red", "nir08", "swir16", "qa_pixel"]
RES = 30
NUVEM_MAX = 15


def buscar(bbox, inicio, fim):
    corpo = {
        "collections": ["landsat-c2-l2"],
        "bbox": list(bbox),
        "datetime": f"{inicio}T00:00:00Z/{fim}T23:59:59Z",
        "query": {"eo:cloud_cover": {"lt": NUVEM_MAX},
                  "platform": {"in": ["landsat-8", "landsat-9"]}},
        "limit": 200,
    }
    r = requests.post(STAC, json=corpo, timeout=60)
    r.raise_for_status()
    return r.json()["features"]


def cobertura(cenas, bbox):
    """Fração aproximada do recorte coberta pela união das caixas das cenas (em grade 20 x 20)."""
    x0, y0, x1, y1 = bbox
    n, dentro = 20, 0
    for i in range(n):
        for j in range(n):
            x = x0 + (i + 0.5) * (x1 - x0) / n
            y = y0 + (j + 0.5) * (y1 - y0) / n
            if any(c["bbox"][0] <= x <= c["bbox"][2] and c["bbox"][1] <= y <= c["bbox"][3]
                   for c in cenas):
                dentro += 1
    return dentro / (n * n)


def escolher_data(itens, bbox):
    """Agrupa por data e escolhe a que cobre mais do recorte, depois a de menos nuvem.
    Caminhos (path) diferentes passam em datas diferentes: um só caminho pode cobrir só parte da TI."""
    por_data = defaultdict(list)
    for it in itens:
        por_data[it["properties"]["datetime"][:10]].append(it)
    ordem = sorted(
        por_data.items(),
        key=lambda kv: (-round(cobertura(kv[1], bbox), 2),
                        sum(i["properties"]["eo:cloud_cover"] for i in kv[1]) / len(kv[1])),
    )
    return ordem[0]


def main():
    inicio, fim = sys.argv[1], sys.argv[2]
    token = requests.get(TOKEN, timeout=60).json()["token"]
    for ti, rec in RECORTES.items():
        itens = buscar(rec["lonlat"], inicio, fim)
        if not itens:
            print(f"{ti}: nenhuma cena com menos de {NUVEM_MAX}% de nuvem entre {inicio} e {fim}")
            continue
        data, cenas = escolher_data(itens, rec["lonlat"])
        ids = ", ".join(sorted(c["id"] for c in cenas))
        nuvem = [round(c["properties"]["eo:cloud_cover"], 1) for c in cenas]
        print(f"{ti}: {data}  cenas: {ids}  nuvem %: {nuvem}")
        pasta = os.path.join(SAIDA, ti)
        os.makedirs(pasta, exist_ok=True)
        for banda in BANDAS:
            destino = os.path.join(pasta, f"{data}_{banda}.tif")
            if os.path.exists(destino):
                continue
            fontes = ["/vsicurl/" + c["assets"][banda]["href"] + "?" + token for c in cenas]
            gdal.Warp(
                destino, fontes,
                dstSRS="EPSG:31981", outputBounds=rec["utm"], xRes=RES, yRes=RES,
                resampleAlg="near", srcNodata=0, dstNodata=0,
                creationOptions=["COMPRESS=DEFLATE", "PREDICTOR=2", "TILED=YES"],
                multithread=True,
            )
            print(f"   {banda}: {os.path.getsize(destino) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
