"""
Busca e recorta imagens Sentinel-1 (radar, RTC: retroespalhamento corrigido pelo terreno)
para as TIs do piloto.

Fonte: Microsoft Planetary Computer, coleção sentinel-1-rtc (acesso público, sem conta;
o endereço de cada arquivo é assinado com um token temporário anônimo).
Lê só o recorte de cada TI direto da nuvem (COG).
Saída: dados/brutos/sentinel1/<ti>/<data>_<vv|vh>.tif, em SIRGAS 2000 / UTM 21S, 20 m,
valores de retroespalhamento gamma0 em escala linear.

Uso (com o Python do QGIS):
    scripts\\gdal.bat python scripts\\baixar_sentinel1.py 2025-07-01 2025-08-31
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
TOKEN = "https://planetarycomputer.microsoft.com/api/sas/v1/token/sentinel-1-rtc"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAIDA = os.path.join(RAIZ, "dados", "brutos", "sentinel1")

RECORTES = {
    "manoki": {"utm": (372600, 8553600, 469300, 8646600),
               "lonlat": (-58.175, -13.083, -57.282, -12.240)},
    "menku":  {"utm": (322600, 8627100, 368500, 8679200),
               "lonlat": (-58.632, -12.417, -58.208, -11.943)},
}
POLARIZACOES = ["vv", "vh"]
RES = 20


def buscar(bbox, inicio, fim):
    corpo = {
        "collections": ["sentinel-1-rtc"],
        "bbox": list(bbox),
        "datetime": f"{inicio}T00:00:00Z/{fim}T23:59:59Z",
        "limit": 200,
    }
    r = requests.post(STAC, json=corpo, timeout=60)
    r.raise_for_status()
    return r.json()["features"]


def escolher_data(itens):
    """Agrupa por data e órbita e escolhe a passagem mais recente com mais cenas."""
    grupos = defaultdict(list)
    for it in itens:
        p = it["properties"]
        chave = (p["datetime"][:10], p.get("sat:orbit_state", ""))
        grupos[chave].append(it)
    ordem = sorted(grupos.items(), key=lambda kv: (len(kv[1]), kv[0][0]), reverse=True)
    (data, orbita), cenas = ordem[0]
    return data, orbita, cenas


def main():
    inicio, fim = sys.argv[1], sys.argv[2]
    token = requests.get(TOKEN, timeout=60).json()["token"]
    for ti, rec in RECORTES.items():
        itens = buscar(rec["lonlat"], inicio, fim)
        if not itens:
            print(f"{ti}: nenhuma cena entre {inicio} e {fim}")
            continue
        data, orbita, cenas = escolher_data(itens)
        print(f"{ti}: {data} órbita {orbita}  cenas: {len(cenas)}")
        pasta = os.path.join(SAIDA, ti)
        os.makedirs(pasta, exist_ok=True)
        for pol in POLARIZACOES:
            destino = os.path.join(pasta, f"{data}_{pol}.tif")
            if os.path.exists(destino):
                continue
            fontes = ["/vsicurl/" + c["assets"][pol]["href"] + "?" + token for c in cenas]
            gdal.Warp(
                destino, fontes,
                dstSRS="EPSG:31981", outputBounds=rec["utm"], xRes=RES, yRes=RES,
                resampleAlg="average", srcNodata=-32768, dstNodata=-32768,
                outputType=gdal.GDT_Float32,
                creationOptions=["COMPRESS=DEFLATE", "PREDICTOR=3", "TILED=YES"],
                multithread=True,
            )
            print(f"   {pol}: {os.path.getsize(destino) / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
