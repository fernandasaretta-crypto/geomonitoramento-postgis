"""
Chuva mensal (CHIRPS v3, Climate Hazards Center / UCSB) para cada TI do piloto e seu entorno.

Lê só o recorte da região direto do arquivo mensal global (sem baixar o mundo inteiro),
calcula a chuva média (mm no mês) dentro de cada TI + entorno de 10 km
e grava em analise.chuva_mensal.

Uso (com o Python do QGIS):
    scripts\\gdal.bat python scripts\\baixar_chirps.py 2023-01 2026-10
"""
import sys

import numpy as np
from osgeo import gdal, ogr

gdal.UseExceptions()
gdal.SetConfigOption("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
gdal.SetConfigOption("GDAL_HTTP_MAX_RETRY", "4")

URL = "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/tifs/chirps-v3.0.{a}.{m:02d}.tif"
PG = "PG:host=localhost port=5432 user=postgres dbname=piloto_geomonitoramento"
BBOX = (-58.81, -13.26, -57.10, -11.77)  # oeste, sul, leste, norte (lon/lat)


def meses(inicio, fim):
    a, m = map(int, inicio.split("-"))
    af, mf = map(int, fim.split("-"))
    while (a, m) <= (af, mf):
        yield a, m
        m += 1
        if m == 13:
            a, m = a + 1, 1


def main():
    pg = ogr.Open(PG, update=1)
    pg.ExecuteSQL("""
        CREATE TABLE IF NOT EXISTS analise.chuva_mensal (
            terrai_nome text, mes date, chuva_mm numeric,
            PRIMARY KEY (terrai_nome, mes))""")
    # Polígono de cada TI + entorno, em lon/lat
    sql = ("SELECT terrai_nome, ST_Transform(ST_Union(geom), 4326) AS geom "
           "FROM base.area_piloto GROUP BY terrai_nome")
    areas = [(f.GetField("terrai_nome"), f.GetGeometryRef().Clone())
             for f in pg.ExecuteSQL(sql)]

    for a, m in meses(sys.argv[1], sys.argv[2]):
        url = "/vsicurl/" + URL.format(a=a, m=m)
        try:
            ds = gdal.Translate("", url, format="MEM",
                                projWin=[BBOX[0], BBOX[3], BBOX[2], BBOX[1]])
        except RuntimeError as e:
            print(f"{a}-{m:02d}: não disponível ({e})")
            continue
        chuva = ds.GetRasterBand(1).ReadAsArray().astype(np.float64)
        nodata = ds.GetRasterBand(1).GetNoDataValue()
        valido = chuva != nodata if nodata is not None else np.ones_like(chuva, bool)
        valido &= chuva >= 0

        linha = []
        for nome, geom in areas:
            mascara_ds = gdal.GetDriverByName("MEM").Create("", ds.RasterXSize, ds.RasterYSize, 1, gdal.GDT_Byte)
            mascara_ds.SetGeoTransform(ds.GetGeoTransform())
            mascara_ds.SetProjection(ds.GetProjection())
            mem = ogr.GetDriverByName("Memory").CreateDataSource("")
            lyr = mem.CreateLayer("a", srs=ds.GetSpatialRef(), geom_type=ogr.wkbMultiPolygon)
            feat = ogr.Feature(lyr.GetLayerDefn())
            feat.SetGeometry(geom)
            lyr.CreateFeature(feat)
            gdal.RasterizeLayer(mascara_ds, [1], lyr, burn_values=[1], options=["ALL_TOUCHED=TRUE"])
            dentro = (mascara_ds.ReadAsArray() == 1) & valido
            media = float(chuva[dentro].mean()) if dentro.any() else None
            if media is not None:
                pg.ExecuteSQL(
                    "INSERT INTO analise.chuva_mensal VALUES "
                    f"('{nome}', '{a}-{m:02d}-01', {media:.1f}) "
                    "ON CONFLICT (terrai_nome, mes) DO UPDATE SET chuva_mm = EXCLUDED.chuva_mm")
                linha.append(f"{nome} {media:.0f} mm")
        print(f"{a}-{m:02d}: " + ", ".join(linha))


if __name__ == "__main__":
    main()
