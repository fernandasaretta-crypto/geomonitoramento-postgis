-- Classifica cada mancha da detecção própria (>= 50% da área dentro da máscara):
--   'area_ja_aberta':  já desmatada segundo o PRODES até a data 1 (acumulado até 2007,
--                      incrementos 2008 a 2025 e resíduo). Dinâmica de lavoura e pasto.
--   'nao_floresta':    área de não floresta do PRODES (cerrado e campos naturais, inclusive os
--                      já convertidos em lavoura). Fora do escopo do PRODES Amazônia;
--                      vai para conferência visual.
--   'possivel_desmatamento_novo': o restante, em floresta que o PRODES ainda considerava de pé.

DROP TABLE IF EXISTS analise.mascara_area_aberta CASCADE;
CREATE TABLE analise.mascara_area_aberta AS
SELECT ST_Union(geom) AS geom
FROM (
  SELECT geom FROM monitoramento.prodes_acumulado_2007
  UNION ALL
  SELECT geom FROM monitoramento.prodes_regiao WHERE year::int <= 2025
  UNION ALL
  SELECT geom FROM monitoramento.prodes_residual
) m
WHERE ST_Intersects(geom, (SELECT geom FROM base.recorte));

DROP TABLE IF EXISTS analise.mascara_nao_floresta CASCADE;
CREATE TABLE analise.mascara_nao_floresta AS
SELECT ST_Union(geom) AS geom
FROM monitoramento.prodes_no_forest
WHERE ST_Intersects(geom, (SELECT geom FROM base.recorte));

ALTER TABLE analise.deteccao_zonas ADD COLUMN IF NOT EXISTS tipo text;
UPDATE analise.deteccao_zonas d
SET tipo = CASE
  WHEN coalesce(ST_Area(ST_Intersection(d.geom, a.geom)) / nullif(ST_Area(d.geom), 0), 0) >= 0.5
    THEN 'area_ja_aberta'
  WHEN coalesce(ST_Area(ST_Intersection(d.geom, n.geom)) / nullif(ST_Area(d.geom), 0), 0) >= 0.5
    THEN 'nao_floresta'
  ELSE 'possivel_desmatamento_novo' END
FROM analise.mascara_area_aberta a, analise.mascara_nao_floresta n;

-- Comparação com o DETER (classes de desmatamento) usando só os possíveis desmatamentos novos.
-- É a tabela de referência dos números do piloto; a versão sem filtro fica em
-- analise.comparacao_deter_sem_filtro (script 11).
DROP TABLE IF EXISTS analise.comparacao_deter;
CREATE TABLE analise.comparacao_deter AS
WITH det AS (
  SELECT terrai_nome, zona, count(*) AS manchas, ST_Union(geom) AS geom
  FROM analise.deteccao_zonas WHERE tipo = 'possivel_desmatamento_novo' GROUP BY 1, 2
), dtr AS (
  SELECT terrai_nome, zona, ST_Union(geom) AS geom
  FROM analise.deter_periodo WHERE classname LIKE 'DESMATAMENTO%' GROUP BY 1, 2
)
SELECT a.terrai_nome, a.zona,
       coalesce(det.manchas, 0) AS manchas_novas_s2,
       round(coalesce(ST_Area(det.geom), 0)::numeric / 10000, 1) AS ha_novo_s2,
       round(coalesce(ST_Area(dtr.geom), 0)::numeric / 10000, 1) AS ha_deter_desmatamento,
       round(coalesce(ST_Area(ST_Intersection(det.geom, dtr.geom)), 0)::numeric / 10000, 1) AS ha_em_ambos
FROM base.area_piloto a
LEFT JOIN det USING (terrai_nome, zona)
LEFT JOIN dtr USING (terrai_nome, zona)
ORDER BY 1, 2;

COMMENT ON TABLE analise.comparacao_deter IS
  'Detecção Sentinel-2 (só possível desmatamento novo, após filtro PRODES) comparada ao DETER, classes de desmatamento';

SELECT * FROM analise.comparacao_deter;

-- Quanto da detecção caiu em cada tipo
SELECT terrai_nome, tipo, count(*) AS manchas, round(sum(ST_Area(geom))::numeric / 10000, 1) AS ha
FROM analise.deteccao_zonas GROUP BY 1, 2 ORDER BY 1, 2;
