-- Tabela que recebe as manchas de perda de vegetação detectadas no Sentinel-2
-- (scripts/detectar_perda_vegetacao.py).

CREATE TABLE IF NOT EXISTS monitoramento.deteccao_s2 (
    id       serial PRIMARY KEY,
    ti       text NOT NULL,          -- recorte de imagem: manoki ou menku
    data_1   date NOT NULL,          -- imagem de antes
    data_2   date NOT NULL,          -- imagem de depois
    area_ha  numeric GENERATED ALWAYS AS (round((ST_Area(geom) / 10000)::numeric, 2)) STORED,
    geom     geometry(MultiPolygon, 31981) NOT NULL
);

CREATE INDEX IF NOT EXISTS deteccao_s2_geom_idx ON monitoramento.deteccao_s2 USING gist (geom);

COMMENT ON TABLE monitoramento.deteccao_s2 IS
  'Perda de vegetação: NDVI >= 0,70 na data 1 e queda >= 0,30 na data 2; manchas >= 1 ha; nuvem e sombra mascaradas pela SCL';
