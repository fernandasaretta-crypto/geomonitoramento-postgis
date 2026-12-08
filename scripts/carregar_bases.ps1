# Baixa as bases públicas da região do piloto e carrega no banco piloto_geomonitoramento.
# Rodar depois de sql/01_estrutura.sql e scripts/carregar_funai.ps1 + sql/02_area_piloto.sql.
# Depois de rodar, executar sql/03_validar_geometrias.sql.
# A senha do banco vem do pgpass.conf do usuário.

$raiz  = Split-Path $PSScriptRoot -Parent
$brutos = Join-Path $raiz "dados\brutos"
$gdal  = Join-Path $PSScriptRoot "gdal.bat"
$pg    = "PG:host=localhost port=5432 user=postgres dbname=piloto_geomonitoramento"

# Caixa envolvente: área do piloto + 20 km (lon/lat SIRGAS 2000)
$xmin = -58.81; $ymin = -13.26; $xmax = -57.10; $ymax = -11.77
$bb = "$xmin,$ymin,$xmax,$ymax"

function Baixar($url, $arquivo) {
    New-Item -ItemType Directory -Force (Split-Path $arquivo) | Out-Null
    curl.exe -sS -L --max-time 280 -o $arquivo $url
    if ($LASTEXITCODE -ne 0) { Write-Warning "Falhou: $url" }
}

function Carregar($arquivo, $tabela, $extra = @()) {
    & $gdal ogr2ogr -f PostgreSQL $pg $arquivo -nln $tabela -overwrite `
        -t_srs EPSG:31981 -nlt PROMOTE_TO_MULTI -lco GEOMETRY_NAME=geom @extra
}

# PRODES: incremento anual de desmatamento (INPE TerraBrasilis)
$f = "$brutos\inpe\prodes_amz.geojson"
Baixar ("https://terrabrasilis.dpi.inpe.br/geoserver/prodes-legal-amz/ows?service=WFS&version=1.0.0" +
        "&request=GetFeature&typeName=prodes-legal-amz:yearly_deforestation&outputFormat=application/json&bbox=$bb") $f
Carregar $f "monitoramento.prodes_regiao"

# DETER: alertas de desmatamento e degradação (INPE TerraBrasilis)
$f = "$brutos\inpe\deter_amz.geojson"
Baixar ("https://terrabrasilis.dpi.inpe.br/geoserver/deter-amz/ows?service=WFS&version=1.0.0" +
        "&request=GetFeature&typeName=deter-amz:deter_amz&outputFormat=application/json&bbox=$bb") $f
Carregar $f "monitoramento.deter_regiao"

# SIGMINE: processos minerários (ANM, serviço ArcGIS)
$f = "$brutos\anm\sigmine_regiao.geojson"
Baixar ("https://geo.anm.gov.br/arcgis/rest/services/SIGMINE/dados_anm/MapServer/0/query?where=1%3D1" +
        "&geometry=$bb&geometryType=esriGeometryEnvelope&inSR=4674&spatialRel=esriSpatialRelIntersects" +
        "&outFields=*&outSR=4674&f=geojson") $f
Carregar $f "pressao.sigmine_regiao"

# CAR: imóveis rurais de MT (SICAR GeoServer)
$f = "$brutos\sicar\car_regiao.geojson"
Baixar ("https://geoserver.car.gov.br/geoserver/sicar/wfs?service=WFS&version=1.0.0&request=GetFeature" +
        "&typeName=sicar:sicar_imoveis_mt&outputFormat=application/json&bbox=$bb,EPSG:4674") $f
Carregar $f "pressao.car_regiao" @("-s_srs", "EPSG:4674")

# Focos de calor, satélite de referência (INPE BDQueimadas), por ano
$primeiro = $true
foreach ($ano in 2024, 2025) {
    $zip = "$brutos\queimadas\focos_$ano.zip"
    Baixar "https://dataserver-coids.inpe.br/queimadas/queimadas/focos/csv/anual/Brasil_sat_ref/focos_br_ref_$ano.zip" $zip
    Expand-Archive $zip -DestinationPath "$brutos\queimadas\$ano" -Force
    $csv = Get-ChildItem "$brutos\queimadas\$ano" -Recurse -Filter *.csv | Select-Object -First 1
    $modo = if ($primeiro) { "-overwrite" } else { "-append" }
    & $gdal ogr2ogr -f PostgreSQL $pg $csv.FullName -nln monitoramento.focos_regiao $modo `
        -oo X_POSSIBLE_NAMES=lon -oo Y_POSSIBLE_NAMES=lat -oo KEEP_GEOM_COLUMNS=NO `
        -s_srs EPSG:4326 -spat $xmin $ymin $xmax $ymax -t_srs EPSG:31981 -lco GEOMETRY_NAME=geom
    $primeiro = $false
}

# Pendentes: SIGEF/INCRA (acervo fundiário fora do ar em 07/12/2026), ottobacias e rios (ANA), estradas (DNIT/OSM)
