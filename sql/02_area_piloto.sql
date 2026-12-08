-- Área do piloto: TIs Manoki e Menkü (Brasnorte, MT), cada uma com entorno de 10 km.
-- A TI Irantxe fica inteira dentro da Manoki, por isso não entra separada.
-- As demais TIs da região ficam como contexto (aparecem nos mapas, fora da análise).
-- Depende de base.tis_regiao (FUNAI, carregada pelo scripts/carregar_funai.ps1).

-- TIs analisadas
DROP TABLE IF EXISTS base.tis_piloto CASCADE;
CREATE TABLE base.tis_piloto AS
SELECT terrai_codigo,
       terrai_nome,
       etnia_nome,
       fase_ti,
       superficie_perimetro_ha,
       ST_Multi(ST_MakeValid(geom))::geometry(MultiPolygon, 31981) AS geom
FROM base.tis_regiao
WHERE terrai_nome IN ('Manoki', 'Menkü');

ALTER TABLE base.tis_piloto ADD PRIMARY KEY (terrai_codigo);
CREATE INDEX ON base.tis_piloto USING gist (geom);

-- TIs de contexto
DROP TABLE IF EXISTS base.tis_contexto CASCADE;
CREATE TABLE base.tis_contexto AS
SELECT terrai_codigo, terrai_nome, etnia_nome, fase_ti, geom
FROM base.tis_regiao
WHERE terrai_nome NOT IN ('Manoki', 'Menkü', 'Irantxe');

CREATE INDEX ON base.tis_contexto USING gist (geom);

-- Zonas de análise: a TI e o entorno de 10 km de cada uma
DROP TABLE IF EXISTS base.area_piloto CASCADE;
CREATE TABLE base.area_piloto AS
SELECT terrai_nome,
       'ti'::text AS zona,
       geom
FROM base.tis_piloto
UNION ALL
SELECT terrai_nome,
       'entorno_10km',
       ST_Multi(ST_Difference(ST_Buffer(geom, 10000), geom))::geometry(MultiPolygon, 31981)
FROM base.tis_piloto;

ALTER TABLE base.area_piloto ADD PRIMARY KEY (terrai_nome, zona);
CREATE INDEX ON base.area_piloto USING gist (geom);

-- Recorte geral para cortar as bases públicas (as duas zonas de todas as TIs)
DROP VIEW IF EXISTS base.recorte;
CREATE VIEW base.recorte AS
SELECT ST_Union(geom)::geometry(MultiPolygon, 31981) AS geom
FROM base.area_piloto;

-- Conferência: área de cada zona em hectares
SELECT terrai_nome, zona, round((ST_Area(geom) / 10000)::numeric, 0) AS area_ha
FROM base.area_piloto
ORDER BY terrai_nome, zona;
