-- Corrige geometrias inválidas das bases públicas depois de cada carga.
-- Polígonos com autointerseção quebram as operações de interseção (erro GEOS TopologyException).
-- ST_MakeValid conserta; ST_CollectionExtract(..., 3) mantém só a parte poligonal.

-- Quantas inválidas antes
SELECT 'prodes' AS base, count(*) AS invalidas FROM monitoramento.prodes_regiao WHERE NOT ST_IsValid(geom)
UNION ALL
SELECT 'deter', count(*) FROM monitoramento.deter_regiao WHERE NOT ST_IsValid(geom);

UPDATE monitoramento.prodes_regiao
SET geom = ST_Multi(ST_CollectionExtract(ST_MakeValid(geom), 3))
WHERE NOT ST_IsValid(geom);

UPDATE monitoramento.deter_regiao
SET geom = ST_Multi(ST_CollectionExtract(ST_MakeValid(geom), 3))
WHERE NOT ST_IsValid(geom);
