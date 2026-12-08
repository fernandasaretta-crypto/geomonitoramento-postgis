# Piloto de geomonitoramento territorial em PostGIS

Banco de dados geoespacial em PostgreSQL/PostGIS para monitorar desmatamento e vetores
de pressão em uma Terra Indígena da Amazônia e seu entorno, com dados públicos.

## O que o banco responde

1. Quanto foi desmatado por ano dentro da TI e numa faixa de 10 km ao redor?
2. Onde estão os alertas mais próximos do limite da TI?
3. Quais alertas ficam perto de estradas, rios, imóveis rurais e processos minerários?
4. Quantos focos de calor por mês, dentro e fora da TI?

5. A detecção própria com Sentinel-2 (NDVI entre duas secas) encontra o mesmo desmatamento que o DETER?
6. Como a chuva mensal (CHIRPS) ajuda a explicar fogo e escolher as imagens?

## Imagens e clima

Sentinel-2 L2A (Earth Search/AWS) e Sentinel-1 RTC (Microsoft Planetary Computer), recortados
para cada TI direto da nuvem; chuva mensal CHIRPS v3. Óptico na seca, radar na chuva.

## Dados (públicos)

FUNAI (Terras Indígenas), PRODES e DETER (INPE), MapBiomas, BDQueimadas (INPE),
SICAR, SIGEF/INCRA, SIGMINE/ANM, ANA (hidrografia) e OpenStreetMap.
Os dados não ficam no repositório; os scripts baixam e carregam.

## Estrutura

- `sql/`: criação do banco, esquemas, índices e consultas
- `scripts/`: download e carga dos dados (Python)
- `mapas/`: mapas e figuras de resultado

## Ferramentas

PostgreSQL 17, PostGIS 3.6, QGIS, Python.

## Autora

Fernanda Saretta, geógrafa.

## Direitos

© 2026 Fernanda Saretta. Todos os direitos reservados.
O código está público para consulta, como portfólio. Uso, cópia ou adaptação
dependem de autorização da autora.
