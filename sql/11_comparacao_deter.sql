-- Pergunta: a detecção própria (Sentinel-2) encontra o mesmo que os alertas DETER do período?
-- Compara, em cada TI e entorno, a área detectada por nós, a área do DETER e a sobreposição.
-- Período de cada recorte = entre as duas datas de imagem (monitoramento.deteccao_s2).

-- 1. Detecções recortadas por zona
DROP TABLE IF EXISTS analise.deteccao_zonas CASCADE;
CREATE TABLE analise.deteccao_zonas AS
SELECT d.id, a.terrai_nome, a.zona, d.data_1, d.data_2,
       ST_Multi(ST_CollectionExtract(ST_Intersection(d.geom, a.geom), 3))::geometry(MultiPolygon, 31981) AS geom
FROM monitoramento.deteccao_s2 d
JOIN base.area_piloto a
  ON ST_Intersects(d.geom, a.geom)
 AND ((d.ti = 'manoki' AND a.terrai_nome = 'Manoki') OR (d.ti = 'menku' AND a.terrai_nome = 'Menkü'));
CREATE INDEX ON analise.deteccao_zonas USING gist (geom);

-- 2. Alertas DETER do mesmo período, recortados por zona
DROP TABLE IF EXISTS analise.deter_periodo CASCADE;
CREATE TABLE analise.deter_periodo AS
SELECT t.gid AS deter_id, t.classname, t.view_date, a.terrai_nome, a.zona,
       ST_Multi(ST_CollectionExtract(ST_Intersection(t.geom, a.geom), 3))::geometry(MultiPolygon, 31981) AS geom
FROM monitoramento.deter_regiao t
JOIN base.area_piloto a ON ST_Intersects(t.geom, a.geom)
JOIN (SELECT DISTINCT ti, data_1, data_2 FROM monitoramento.deteccao_s2) p
  ON ((p.ti = 'manoki' AND a.terrai_nome = 'Manoki') OR (p.ti = 'menku' AND a.terrai_nome = 'Menkü'))
WHERE t.view_date::date > p.data_1 AND t.view_date::date <= p.data_2;
CREATE INDEX ON analise.deter_periodo USING gist (geom);

-- 3. Resumo por TI e zona, sem filtro (a versão filtrada, analise.comparacao_deter, sai do script 12)
DROP TABLE IF EXISTS analise.comparacao_deter_sem_filtro;
CREATE TABLE analise.comparacao_deter_sem_filtro AS
WITH det AS (
  SELECT terrai_nome, zona, count(*) AS manchas, ST_Union(geom) AS geom
  FROM analise.deteccao_zonas GROUP BY 1, 2
), dtr AS (
  SELECT terrai_nome, zona, count(*) AS alertas, ST_Union(geom) AS geom
  FROM analise.deter_periodo GROUP BY 1, 2
)
SELECT a.terrai_nome, a.zona,
       coalesce(det.manchas, 0) AS manchas_s2,
       round(coalesce(ST_Area(det.geom), 0)::numeric / 10000, 1) AS ha_s2,
       coalesce(dtr.alertas, 0) AS alertas_deter,
       round(coalesce(ST_Area(dtr.geom), 0)::numeric / 10000, 1) AS ha_deter,
       round(coalesce(ST_Area(ST_Intersection(det.geom, dtr.geom)), 0)::numeric / 10000, 1) AS ha_em_ambos
FROM base.area_piloto a
LEFT JOIN det USING (terrai_nome, zona)
LEFT JOIN dtr USING (terrai_nome, zona)
ORDER BY 1, 2;

SELECT *,
       ha_s2 - ha_em_ambos    AS ha_so_s2,
       ha_deter - ha_em_ambos AS ha_so_deter
FROM analise.comparacao_deter_sem_filtro;

-- 4. Classes do DETER no período e quanto delas a detecção própria também pegou
SELECT p.terrai_nome, p.classname, count(*) AS alertas,
       round(sum(ST_Area(p.geom))::numeric / 10000, 1) AS ha,
       round(sum(coalesce((SELECT ST_Area(ST_Intersection(p.geom, ST_Union(d.geom)))
                           FROM analise.deteccao_zonas d
                           WHERE d.terrai_nome = p.terrai_nome AND ST_Intersects(d.geom, p.geom)), 0))::numeric / 10000, 1)
         AS ha_tambem_s2
FROM analise.deter_periodo p
GROUP BY 1, 2
ORDER BY 1, 4 DESC;
