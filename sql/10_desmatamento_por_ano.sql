-- Pergunta 1: quanto foi desmatado por ano dentro de cada TI e no entorno de 10 km?
-- Fonte: PRODES (INPE), incremento anual de desmatamento.
-- A área é a do pedaço do polígono que cai em cada zona (interseção), em hectares.

DROP TABLE IF EXISTS analise.prodes_por_ano;
CREATE TABLE analise.prodes_por_ano AS
SELECT a.terrai_nome,
       a.zona,
       p.year::int AS ano,
       count(*) AS poligonos,
       round(sum(ST_Area(ST_Intersection(p.geom, a.geom)))::numeric / 10000, 1) AS area_ha
FROM base.area_piloto a
JOIN monitoramento.prodes_regiao p
  ON ST_Intersects(p.geom, a.geom)
WHERE lower(p.main_class) = 'desmatamento'
GROUP BY 1, 2, 3;

-- Tabela larga: uma linha por ano, colunas por TI e zona
SELECT ano,
       sum(area_ha) FILTER (WHERE terrai_nome = 'Manoki' AND zona = 'ti')           AS manoki_ti,
       sum(area_ha) FILTER (WHERE terrai_nome = 'Manoki' AND zona = 'entorno_10km') AS manoki_entorno,
       sum(area_ha) FILTER (WHERE terrai_nome = 'Menkü'  AND zona = 'ti')           AS menku_ti,
       sum(area_ha) FILTER (WHERE terrai_nome = 'Menkü'  AND zona = 'entorno_10km') AS menku_entorno
FROM analise.prodes_por_ano
GROUP BY ano
ORDER BY ano;

