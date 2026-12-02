"""
Trabalho A3 - ETL com multiplas fontes
Fontes: vendas.csv (CSV), tabela clientes (MySQL), metas.xlsx (Excel)

Uso: python etl_a3.py
  Le os clientes do MySQL se MYSQL_HOST estiver definida; senao,
  executa o dump clientes.sql em um SQLite em memoria.
  Variaveis opcionais: MYSQL_HOST, MYSQL_PORT, MYSQL_USER,
  MYSQL_PASSWORD, MYSQL_DB (padrao: empresa)
"""
import os
import re
import sqlite3
from pathlib import Path

import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent
DADOS = BASE / "dados"
SAIDA = BASE / "saida"
SAIDA.mkdir(exist_ok=True)

MESES = {
    1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
    5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
    9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro",
}


# ---------------------------------------------------------------
# EXTRACT
# ---------------------------------------------------------------
def extrair_vendas():
    return pd.read_csv(DADOS / "vendas.csv")


def extrair_metas():
    return pd.read_excel(DADOS / "metas.xlsx",
                         sheet_name="Metas2025")


def extrair_clientes():
    """MySQL se houver servidor; senao, dump em SQLite."""
    host = os.getenv("MYSQL_HOST")
    if host:
        # pip install sqlalchemy pymysql
        from sqlalchemy import create_engine
        user = os.getenv("MYSQL_USER", "root")
        senha = os.getenv("MYSQL_PASSWORD", "")
        porta = os.getenv("MYSQL_PORT", "3306")
        banco = os.getenv("MYSQL_DB", "empresa")
        url = (f"mysql+pymysql://{user}:{senha}"
               f"@{host}:{porta}/{banco}")
        print(f"[extract] clientes via MySQL ({host})")
        return pd.read_sql("SELECT * FROM clientes",
                           create_engine(url))

    print("[extract] clientes via dump clientes.sql (SQLite)")
    sql = (DADOS / "clientes.sql").read_text(encoding="utf-8")
    # adapta o dialeto MySQL -> SQLite
    sql = re.sub(r"(?im)^\s*(CREATE DATABASE|USE)\b.*?;\s*$",
                 "", sql)
    sql = re.sub(r"(?i)INT AUTO_INCREMENT PRIMARY KEY",
                 "INTEGER PRIMARY KEY AUTOINCREMENT", sql)
    con = sqlite3.connect(":memory:")
    con.executescript(sql)
    return pd.read_sql("SELECT * FROM clientes", con)


# ---------------------------------------------------------------
# TRANSFORM
# ---------------------------------------------------------------
def transformar(vendas, clientes, metas):
    # padronizacao de tipos e textos
    vendas["data_venda"] = pd.to_datetime(vendas["data_venda"])
    vendas["produto"] = vendas["produto"].str.strip()
    clientes["nome"] = clientes["nome"].str.strip()
    clientes["regiao"] = clientes["regiao"].str.strip().str.title()
    metas["regiao"] = metas["regiao"].str.strip().str.title()
    metas["mes"] = metas["mes"].str.strip().str.capitalize()

    # validacoes de qualidade
    calculado = vendas["quantidade"] * vendas["valor_unitario"]
    divergentes = (calculado != vendas["valor_venda"]).sum()
    print(f"[transform] valor_venda divergente: {divergentes}")
    vendas = vendas.drop_duplicates(subset="venda_id")
    orfas = ~vendas["cliente_id"].isin(clientes["cliente_id"])
    print(f"[transform] vendas sem cliente: {int(orfas.sum())}")

    # enriquecimento: mes (numero e nome) para cruzar com as metas
    vendas["mes_num"] = vendas["data_venda"].dt.month
    vendas["mes"] = vendas["mes_num"].map(MESES)
    vendas["ano"] = vendas["data_venda"].dt.year

    # JOIN 1: vendas x clientes (CSV + MySQL)
    colunas = ["cliente_id", "nome", "cidade", "estado", "regiao"]
    vendas_cli = vendas.merge(clientes[colunas],
                              on="cliente_id", how="left")

    # JOIN 2: realizado por regiao/mes x metas (Excel)
    realizado = (vendas_cli
                 .groupby(["regiao", "mes"], as_index=False)
                 ["valor_venda"].sum()
                 .rename(columns={"valor_venda":
                                  "vendas_realizadas"}))
    consolidado = metas.merge(realizado, on=["regiao", "mes"],
                              how="left")
    consolidado["vendas_realizadas"] = (
        consolidado["vendas_realizadas"].fillna(0))
    consolidado["atingimento_pct"] = (
        consolidado["vendas_realizadas"]
        / consolidado["meta_mensal"] * 100).round(1)
    return vendas_cli, consolidado


# ---------------------------------------------------------------
# LOAD
# ---------------------------------------------------------------
def carregar(vendas_cli, consolidado):
    dw = sqlite3.connect(SAIDA / "dw_vendas.db")  # "Data Warehouse"
    vendas_cli.to_sql("fato_vendas", dw, if_exists="replace",
                      index=False)
    consolidado.to_sql("vendas_x_metas", dw, if_exists="replace",
                       index=False)
    dw.close()
    with pd.ExcelWriter(SAIDA / "relatorio_consolidado.xlsx") as xl:
        vendas_cli.to_excel(xl, sheet_name="vendas_clientes",
                            index=False)
        consolidado.to_excel(xl, sheet_name="vendas_x_metas",
                             index=False)
    vendas_cli.to_csv(SAIDA / "vendas_consolidadas.csv", index=False)
    print(f"[load] arquivos gravados em {SAIDA}")


# ---------------------------------------------------------------
# RELATORIOS (Questoes 1, 2 e 3)
# ---------------------------------------------------------------
def relatorios(vendas_cli, consolidado):
    # Questoes 1 e 3: periodo com metas (jan-mar)
    regiao = (consolidado.groupby("regiao", as_index=False)
              [["meta_mensal", "vendas_realizadas"]].sum())
    regiao["atingimento_pct"] = (regiao["vendas_realizadas"]
                                 / regiao["meta_mensal"]
                                 * 100).round(1)
    regiao = regiao.sort_values("atingimento_pct", ascending=False)
    geral = (regiao["vendas_realizadas"].sum()
             / regiao["meta_mensal"].sum() * 100)
    print("\nQuestoes 1 e 3 - vendas x metas (jan-mar/2025)")
    print(regiao.to_string(index=False))
    print(f"Atingimento geral: {geral:.1f}%")

    # Grafico Q1: barras agrupadas meta x realizado
    ax = regiao.plot(x="regiao",
                     y=["meta_mensal", "vendas_realizadas"],
                     kind="bar", color=["#b0b0b0", "#2f6fdf"],
                     figsize=(9, 5), rot=0)
    ax.set_title("Vendas realizadas x metas por região "
                 "(jan–mar/2025)")
    ax.set_xlabel("")
    ax.set_ylabel("R$")
    ax.legend(["Meta do trimestre", "Realizado"])
    plt.tight_layout()
    plt.savefig(SAIDA / "q1_vendas_x_metas.png", dpi=150)
    plt.close()

    # Questao 2: top 5 clientes (todas as vendas do ano)
    top5 = (vendas_cli
            .groupby(["nome", "regiao"], as_index=False)
            ["valor_venda"].sum()
            .sort_values("valor_venda", ascending=False)
            .head(5))
    total = vendas_cli["valor_venda"].sum()
    fatia = top5["valor_venda"].sum() / total
    print(f"\nQuestao 2 - top 5 = {fatia:.1%} de R$ {total:,.0f}")
    print(top5.to_string(index=False))

    ax = top5.iloc[::-1].plot(x="nome", y="valor_venda",
                              kind="barh", color="#2f6fdf",
                              legend=False, figsize=(9, 4.5))
    ax.set_title("Top 5 clientes por valor total de vendas "
                 "(jan–out/2025)")
    ax.set_ylabel("")
    ax.set_xlabel("R$")
    plt.tight_layout()
    plt.savefig(SAIDA / "q2_top5_clientes.png", dpi=150)
    plt.close()

    # Grafico Q3: colunas com % de atingimento
    ax = regiao.plot(x="regiao", y="atingimento_pct", kind="bar",
                     color="#2f6fdf", legend=False,
                     figsize=(9, 5), rot=0)
    ax.axhline(100, color="gray", linestyle="--", linewidth=1)
    ax.set_ylim(0, 110)
    ax.set_title("Atingimento de metas por região (jan–mar/2025)")
    ax.set_xlabel("")
    ax.set_ylabel("% da meta")
    for p in ax.patches:
        ax.annotate(f"{p.get_height():.1f}%",
                    (p.get_x() + p.get_width() / 2,
                     p.get_height() + 2), ha="center")
    plt.tight_layout()
    plt.savefig(SAIDA / "q3_atingimento.png", dpi=150)
    plt.close()


def main():
    vendas = extrair_vendas()
    clientes = extrair_clientes()
    metas = extrair_metas()
    print(f"[extract] vendas={len(vendas)} "
          f"clientes={len(clientes)} metas={len(metas)}")
    vendas_cli, consolidado = transformar(vendas, clientes, metas)
    carregar(vendas_cli, consolidado)
    relatorios(vendas_cli, consolidado)


if __name__ == "__main__":
    main()
