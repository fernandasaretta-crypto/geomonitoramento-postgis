@echo off
rem Roda comandos do GDAL (ogr2ogr, ogrinfo, gdalwarp) com o ambiente do QGIS.
rem Uso: scripts\gdal.bat ogrinfo arquivo.gpkg
call "C:\Program Files\QGIS 3.36.2\bin\o4w_env.bat"
%*
