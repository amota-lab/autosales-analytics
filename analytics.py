from datetime import date
import pandas as pd


def preparar_colunas_calculadas(df):
    """Cria uma cópia do DataFrame com colunas numéricas seguras, Lucro, Margem e Idade."""
    df_calc = df.copy()

    # Garantir tipos numéricos sem falhar se houver texto misturado
    for col in ["Preço de venda", "Custo de aquisição", "Quilometragem", "Ano do veículo", "Lucro", "Margem (%)"]:
        if col in df_calc.columns:
            df_calc[col] = pd.to_numeric(df_calc[col], errors="coerce")

    # Garantir tipo data se existir
    if "Data da venda" in df_calc.columns:
        df_calc["Data da venda"] = pd.to_datetime(
            df_calc["Data da venda"], errors="coerce", dayfirst=True
        )

    # Lucro = Preço de venda - Custo de aquisição (só quando ambas existem)
    if "Preço de venda" in df_calc.columns and "Custo de aquisição" in df_calc.columns:
        df_calc["Lucro"] = df_calc["Preço de venda"] - df_calc["Custo de aquisição"]

        # Margem (%) = (Lucro / Preço de venda) * 100 — evita divisão por zero!
        df_calc["Margem (%)"] = None
        mascara_valida = df_calc["Preço de venda"] > 0
        df_calc.loc[mascara_valida, "Margem (%)"] = (
            df_calc.loc[mascara_valida, "Lucro"] / df_calc.loc[mascara_valida, "Preço de venda"]
        ) * 100
        df_calc["Margem (%)"] = pd.to_numeric(df_calc["Margem (%)"], errors="coerce")

    # Idade do veículo (usa o ano da venda se existir; senão o ano atual)
    if "Ano do veículo" in df_calc.columns:
        if "Data da venda" in df_calc.columns:
            ano_ref = df_calc["Data da venda"].dt.year.fillna(date.today().year)
        else:
            ano_ref = date.today().year
        idade = ano_ref - df_calc["Ano do veículo"]
        # Ignora idades negativas inválidas (ex.: ano futuro)
        df_calc["Idade do veículo"] = idade.where(idade >= 0)

    return df_calc


def calcular_indicadores(df_calc):
    """Calcula KPIs empresariais apenas quando existem dados suficientes."""
    kpis = {
        "total_vendas": int(len(df_calc)),
    }

    # Indicadores de faturação e preço
    if "Preço de venda" in df_calc.columns:
        s_preco = df_calc["Preço de venda"].dropna()
        if len(s_preco) > 0:
            kpis["qtd_com_preco"] = int(len(s_preco))
            kpis["faturacao_total"] = float(s_preco.sum())
            kpis["preco_medio"] = float(s_preco.mean())
            kpis["preco_max"] = float(s_preco.max())
            kpis["preco_min"] = float(s_preco.min())

    # Indicadores de lucro e margem (só se existirem!)
    if "Lucro" in df_calc.columns:
        s_lucro = df_calc["Lucro"].dropna()
        if len(s_lucro) > 0:
            kpis["qtd_com_lucro"] = int(len(s_lucro))
            kpis["lucro_total"] = float(s_lucro.sum())
            kpis["lucro_medio"] = float(s_lucro.mean())

    if "Margem (%)" in df_calc.columns:
        s_margem = df_calc["Margem (%)"].dropna()
        if len(s_margem) > 0:
            kpis["margem_media"] = float(s_margem.mean())

    # Quilometragem média
    if "Quilometragem" in df_calc.columns:
        s_km = df_calc["Quilometragem"].dropna()
        if len(s_km) > 0:
            kpis["km_medio"] = float(s_km.mean())

    # Idade média dos veículos
    if "Idade do veículo" in df_calc.columns:
        s_idade = df_calc["Idade do veículo"].dropna()
        if len(s_idade) > 0:
            kpis["idade_media"] = float(s_idade.mean())

    # Evolução mensal (número de vendas, faturação e lucro por período)
    tabela_mensal = None
    if "Data da venda" in df_calc.columns:
        df_datas = df_calc.dropna(subset=["Data da venda"]).copy()
        if len(df_datas) > 0:
            df_datas["Período"] = df_datas["Data da venda"].dt.to_period("M").astype(str)

            agregacoes = {"Período": "size"}
            tabela_mensal = df_datas.groupby("Período").size().rename("Nº Vendas").to_frame()

            if "Preço de venda" in df_datas.columns:
                tabela_mensal["Faturação (€)"] = df_datas.groupby("Período")["Preço de venda"].sum()
                tabela_mensal["Variação (%)"] = (
                    tabela_mensal["Faturação (€)"].pct_change() * 100
                ).replace([float("inf"), float("-inf")], pd.NA)

            if "Lucro" in df_datas.columns:
                tabela_mensal["Lucro (€)"] = df_datas.groupby("Período")["Lucro"].sum()

            tabela_mensal = tabela_mensal.sort_index().reset_index()

    return kpis, tabela_mensal