# Baixa as Terras Indígenas da região de Brasnorte (FUNAI GeoServer, WFS)
# e carrega no banco em base.tis_regiao, reprojetado para SIRGAS 2000 / UTM 21S.
# A senha do banco vem do pgpass.conf do usuário.

$raiz  = Split-Path $PSScriptRoot -Parent
$dir   = Join-Path $raiz "dados\brutos\funai"
$saida = Join-Path $dir "tis_regiao.geojson"
$gdal  = Join-Path $PSScriptRoot "gdal.bat"
$pg    = "PG:host=localhost port=5432 user=postgres dbname=piloto_geomonitoramento"

New-Item -ItemType Directory -Force $dir | Out-Null

# Caixa envolvente da região (lon/lat SIRGAS 2000)
$bbox = "-60.5,-14.0,-56.5,-10.5,EPSG:4674"
$url  = "https://geoserver.funai.gov.br/geoserver/Funai/ows?service=WFS&version=1.0.0" +
        "&request=GetFeature&typeName=Funai:tis_poligonais&outputFormat=application/json" +
        "&srsName=EPSG:4674&bbox=$bbox"

Invoke-WebRequest $url -OutFile $saida -UseBasicParsing -TimeoutSec 170

& $gdal ogr2ogr -f PostgreSQL $pg $saida `
    -nln base.tis_regiao -overwrite `
    -t_srs EPSG:31981 -nlt PROMOTE_TO_MULTI -lco GEOMETRY_NAME=geom
