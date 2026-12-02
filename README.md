# ETL de vendas com múltiplas fontes

Trabalho da disciplina de Análise de Dados e Big Data (Ciência da Computação – IBMR, 2026.2), feito em grupo.

A ideia era juntar dados de três lugares diferentes — um CSV de vendas, uma tabela de clientes no MySQL e uma planilha de metas no Excel — numa base só, e depois usar essa base pra responder três perguntas: como cada região foi em relação à meta, quem são os 5 maiores clientes e qual o percentual de atingimento por região.

## Dados

- `dados/vendas.csv` – 20 vendas de janeiro a outubro de 2025
- `dados/clientes.sql` – dump MySQL com 10 clientes (cidade, estado, região)
- `dados/metas.xlsx` – meta mensal por região, só de janeiro a março de 2025

## Como funciona

O script `etl_a3.py` faz as três etapas:

1. **Extract:** lê o CSV e o Excel com pandas. Os clientes vêm do MySQL; se não tiver servidor configurado, ele roda o `clientes.sql` num SQLite em memória. Pra isso precisou adaptar o dialeto com regex (tirar o `CREATE DATABASE`/`USE` e trocar o `AUTO_INCREMENT`).
2. **Transform:** padroniza datas e textos, confere se `valor_venda = quantidade × valor_unitario`, procura duplicadas e vendas sem cliente, cria a coluna do mês por extenso (a planilha de metas usa o nome do mês) e faz os dois joins: vendas × clientes por `cliente_id` e realizado × metas por `regiao` + `mes`.
3. **Load:** grava tudo em `saida/` — um SQLite (`dw_vendas.db`, com as tabelas `fato_vendas` e `vendas_x_metas`), uma planilha consolidada, um CSV e os gráficos.

## Rodando

```bash
pip install -r requirements.txt
python etl_a3.py
```

Se quiser ler os clientes de um MySQL de verdade, é só definir `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD` e `MYSQL_DB` e instalar `sqlalchemy` e `pymysql`.

## Resultados

Como as metas só cobrem o primeiro trimestre, a comparação com metas usa só jan–mar. Nesse período nenhuma região chegou perto: foram R$ 10.250 vendidos pra uma meta de R$ 88.100 (11,6%), e o Sudeste foi o melhor, com 25,1%. Já no ano todo, 5 dos 10 clientes respondem por 79% das vendas.

![Vendas x metas por região](docs/img/q1_vendas_x_metas.png)

![Top 5 clientes](docs/img/q2_top5_clientes.png)

![Atingimento de metas](docs/img/q3_atingimento.png)

## Grupo

Desenvolvimento: Kailanny Muniz e Caio de Campos da Silva.

Trabalho entregue em grupo com João Felix Gonçalves de Oliveira, Juan Bernardo Ramalho Rocha e Lucas Fernandes Affonso.
