-- Estrutura do banco piloto_geomonitoramento
-- Sistema de referência de trabalho: SIRGAS 2000 / UTM 21S (EPSG:31981), em metros.

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS postgis_raster;

-- Esquemas
CREATE SCHEMA IF NOT EXISTS base;           -- limites: TIs, área do piloto, bacias
CREATE SCHEMA IF NOT EXISTS monitoramento;  -- PRODES, DETER, focos de calor
CREATE SCHEMA IF NOT EXISTS pressao;        -- CAR, SIGEF, SIGMINE, estradas
CREATE SCHEMA IF NOT EXISTS analise;        -- resultados e indicadores

COMMENT ON SCHEMA base IS 'Limites territoriais do piloto';
COMMENT ON SCHEMA monitoramento IS 'Alertas e mapeamentos de desmatamento e fogo';
COMMENT ON SCHEMA pressao IS 'Vetores de pressão: imóveis rurais, mineração, infraestrutura';
COMMENT ON SCHEMA analise IS 'Tabelas e visões de resultado';
