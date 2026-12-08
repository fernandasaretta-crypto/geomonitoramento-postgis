"""
Busca e recorta imagens Sentinel-2 L2A (reflectância de superfície) para as TIs do piloto.

Fonte: catálogo STAC público Earth Search (Element 84 / AWS), sem conta.
Lê só o recorte de cada TI direto das imagens na nuvem (COG), sem baixar a cena inteira.
Saída: dados/brutos/sentinel2/<ti>/<data>_<banda>.tif em SIRGAS 2000 / UTM 21S.

Uso (com o Python do QGIS):
    scripts\\gdal.bat python scripts\\baixar_sentinel2.py 2025-07-01 2025-08-31
"""
import os
import sys
from collections import defaultdict

import requests
from osgeo import gdal

gdal.UseExceptions()
gdal.SetConfigOption("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
gdal.SetConfigOption("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tif")
gdal.SetConfigOption("GDAL_HTTP_MAX_RETRY", "4")
gdal.SetConfigOption("GDAL_HTTP_RETRY_DELAY", "2")

STAC = "https://earth-search.aws.element84.com/v1/search"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAIDA = os.path.join(RAIZ, "dados", "brutos", "sentinel2")

# Recortes (TI + entorno de 10 km + 1 km de folga), em EPSG:31981 e em lon/lat
RECORTES = {
    "manoki": {"utm": (372600, 8553600, 469300, 8646600),
               "lonlat": (-58.175, -13.083, -57.282, -12.240)},
    "menku":  {"utm": (322600, 8627100, 368500, 8679200),
               "lonlat": (-58.632, -12.417, -58.208, -11.943)},
}

# Bandas: vermelho e infravermelho próximo (10 m), infravermelho médio e máscara de cena (20 m)
BANDAS = {"red": 10, "nir": 10, "swir16": 20, "scl": 20}

NUVEM_MAX = 15  # % de nuvem por cena


def buscar(bbox, inicio, fim):
    corpo = {
        "collections": ["sentinel-2-l2a"],
        "bbox": list(bbox),
        "datetime": f"{inicio}T00:00:00Z/{fim}T23:59:59Z",
        "query": {"eo:cloud_cover": {"lt": NUVEM_MAX}},
        "limit": 200,
    }
    r = requests.post(STAC, json=corpo, timeout=60)
    r.raise_for_status()
    return r.json()["features"]


def escolher_data(itens):
    """Agrupa as cenas por data e escolhe a data com mais tiles e menos nuvem."""
    por_data = defaultdict(list)
    for it in itens:
        por_data[it["properties"]["datetime"][:10]].append(it)
    ordem = sorted(
        por_data.items(),
        key=lambda kv: (-len(kv[1]), sum(i["properties"]["eo:cloud_cover"] for i in kv[1]) / len(kv[1])),
    )
    data, cenas = ordem[0]
    return data, cenas


def recortar(cenas, banda, res, utm, destino):
    fontes = ["/vsicurl/" + c["assets"][banda]["href"] for c in cenas]
    nodata = 0
    gdal.Warp(
        destino,
        fontes,
        dstSRS="EPSG:31981",
        outputBounds=utm,
        xRes=res,
        yRes=res,
        resampleAlg="near",
        srcNodata=nodata,
        dstNodata=nodata,
        creationOptions=["COMPRESS=DEFLATE", "PREDICTOR=2", "TILED=YES"],
        multithread=True,
    )


def main():
    inicio, fim = sys.argv[1], sys.argv[2]
    for ti, rec in RECORTES.items():
        itens = buscar(rec["lonlat"], inicio, fim)
        if not itens:
            print(f"{ti}: nenhuma cena com menos de {NUVEM_MAX}% de nuvem entre {inicio} e {fim}")
            continue
        data, cenas = escolher_data(itens)
        tiles = ", ".join(sorted(c["properties"]["s2:mgrs_tile"] if "s2:mgrs_tile" in c["properties"]
                                 else c["id"] for c in cenas))
        nuvem = [round(c["properties"]["eo:cloud_cover"], 1) for c in cenas]
        print(f"{ti}: {data}  cenas: {tiles}  nuvem %: {nuvem}")
        pasta = os.path.join(SAIDA, ti)
        os.makedirs(pasta, exist_ok=True)
        for banda, res in BANDAS.items():
            destino = os.path.join(pasta, f"{data}_{banda}.tif")
            if os.path.exists(destino):
                continue
            recortar(cenas, banda, res, rec["utm"], destino)
            print(f"   {banda}: {os.path.getsize(destino) / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
