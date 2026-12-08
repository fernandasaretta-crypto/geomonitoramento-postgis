"""
Detecção de perda de vegetação entre duas datas Sentinel-2 (mesma época do ano).

Método:
  1. NDVI = (NIR - Vermelho) / (NIR + Vermelho) em cada data.
  2. Máscara de qualidade pela banda SCL: descarta nuvem, sombra de nuvem, cirros e sem dado.
  3. Perda = vegetação densa na data 1 (NDVI >= 0,70) que caiu pelo menos 0,30 na data 2.
  4. Limpeza: remove manchas menores que a área mínima (1 ha) e vetoriza.
  5. Carrega os polígonos no banco: monitoramento.deteccao_s2.

Uso (com o Python do QGIS):
    scripts\\gdal.bat python scripts\\detectar_perda_vegetacao.py manoki 2025-07-09 2026-07-24
"""
import os
import sys

import numpy as np
from osgeo import gdal, ogr, osr

gdal.UseExceptions()

NDVI_MIN_T1 = 0.70   # vegetação densa na primeira data
QUEDA_MIN = 0.30     # queda mínima de NDVI
AREA_MIN_HA = 1.0    # área mínima da mancha
SCL_INVALIDOS = [0, 1, 3, 8, 9, 10, 11]  # sem dado, saturado, sombra, nuvens, cirros, neve

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRUTOS = os.path.join(RAIZ, "dados", "brutos", "sentinel2")
PROC = os.path.join(RAIZ, "dados", "processados", "deteccao")
PG = "PG:host=localhost port=5432 user=postgres dbname=piloto_geomonitoramento"


def ler(caminho, ref=None):
    """Lê uma banda; se ref for dado, reamostra para a grade de ref (usado na SCL de 20 m)."""
    if ref is None:
        ds = gdal.Open(caminho)
        return ds.GetRasterBand(1).ReadAsArray(), ds
    gt, w, h = ref.GetGeoTransform(), ref.RasterXSize, ref.RasterYSize
    limites = (gt[0], gt[3] + gt[5] * h, gt[0] + gt[1] * w, gt[3])
    ds = gdal.Warp("", caminho, format="MEM", outputBounds=limites, width=w, height=h, resampleAlg="near")
    return ds.GetRasterBand(1).ReadAsArray(), None


def ndvi_valido(pasta, data, ref=None):
    red, ds = ler(os.path.join(pasta, f"{data}_red.tif"))
    nir, _ = ler(os.path.join(pasta, f"{data}_nir.tif"))
    scl, _ = ler(os.path.join(pasta, f"{data}_scl.tif"), ref or ds)
    red = red.astype(np.float32)
    nir = nir.astype(np.float32)
    with np.errstate(divide="ignore", invalid="ignore"):
        ndvi = (nir - red) / (nir + red)
    valido = ~np.isin(scl, SCL_INVALIDOS) & (red > 0) & (nir > 0)
    ndvi[~valido] = np.nan
    return ndvi, ds


def salvar(arr, ref, caminho, tipo, nodata):
    drv = gdal.GetDriverByName("GTiff")
    out = drv.Create(caminho, ref.RasterXSize, ref.RasterYSize, 1, tipo,
                     options=["COMPRESS=DEFLATE", "TILED=YES"])
    out.SetGeoTransform(ref.GetGeoTransform())
    out.SetProjection(ref.GetProjection())
    b = out.GetRasterBand(1)
    b.SetNoDataValue(nodata)
    b.WriteArray(arr)
    return out


def main():
    ti, d1, d2 = sys.argv[1], sys.argv[2], sys.argv[3]
    pasta = os.path.join(BRUTOS, ti)
    os.makedirs(PROC, exist_ok=True)

    ndvi1, ref = ndvi_valido(pasta, d1)
    ndvi2, _ = ndvi_valido(pasta, d2, ref)
    dndvi = ndvi2 - ndvi1
    del ndvi2

    perda = (ndvi1 >= NDVI_MIN_T1) & (dndvi <= -QUEDA_MIN)
    perda = np.where(np.isnan(dndvi), 0, perda).astype(np.uint8)
    del ndvi1

    base = os.path.join(PROC, f"{ti}_{d1}_{d2}")
    salvar(np.nan_to_num(dndvi, nan=-9999).astype(np.float32), ref, base + "_dndvi.tif",
           gdal.GDT_Float32, -9999).FlushCache()
    del dndvi

    # Remove manchas menores que a área mínima (8 vizinhos)
    px_ha = 10000 / (ref.GetGeoTransform()[1] ** 2)
    msk = salvar(perda, ref, base + "_perda.tif", gdal.GDT_Byte, 0)
    banda = msk.GetRasterBand(1)
    gdal.SieveFilter(banda, None, banda, int(AREA_MIN_HA * px_ha), 8)
    msk.FlushCache()

    # Vetoriza direto para o banco
    pg = ogr.Open(PG, update=1)
    srs = osr.SpatialReference()
    srs.ImportFromEPSG(31981)
    tmp = ogr.GetDriverByName("Memory").CreateDataSource("tmp")
    lyr = tmp.CreateLayer("p", srs, ogr.wkbPolygon)
    lyr.CreateField(ogr.FieldDefn("valor", ogr.OFTInteger))
    gdal.Polygonize(banda, banda, lyr, 0, ["8CONNECTED=8"])

    pg.ExecuteSQL(f"DELETE FROM monitoramento.deteccao_s2 WHERE ti = '{ti}' "
                  f"AND data_1 = '{d1}' AND data_2 = '{d2}'")
    n = 0
    pg.StartTransaction()
    for f in lyr:
        g = f.GetGeometryRef()
        pg.ExecuteSQL(
            "INSERT INTO monitoramento.deteccao_s2 (ti, data_1, data_2, geom) VALUES "
            f"('{ti}', '{d1}', '{d2}', ST_Multi(ST_GeomFromText('{g.ExportToWkt()}', 31981)))"
        )
        n += 1
    pg.CommitTransaction()
    print(f"{ti} {d1} -> {d2}: {n} manchas de perda de vegetação (>= {AREA_MIN_HA} ha)")


if __name__ == "__main__":
    main()
