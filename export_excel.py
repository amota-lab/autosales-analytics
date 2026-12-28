from io import BytesIO
import pandas as pd


def _ajustar_largura_colunas(worksheet):
    """Ajusta a largura das colunas no Excel para facilitar a leitura."""
    for coluna in worksheet.columns:
        letra_col = coluna[0].column_letter
        maior = 10
        for celula in coluna:
            if celula.value is not None:
                maior = max(maior, len(str(celula.value)) + 2)
        worksheet.column_dimensions[letra_col].width = min(maior, 40)


def _remover_fuso_horario(df):
    """O Excel não aceita datas com fuso horário; remove apenas se existir."""
    df_copia = df.copy()
    for col in df_copia.columns:
        if pd.api.types.is_datetime64tz_dtype(df_copia[col]):
            df_copia[col] = df_copia[col].dt.tz_localize(None)
    return df_copia


def _tabela_resumo_kpis(kpis):
    nomes = {
        "total_vendas": "Automóveis vendidos",
        "faturacao_total": "Faturação total (€)",
        "preco_medio": "Preço médio de venda (€)",
        "preco_max": "Preço máximo (€)",
        "preco_min": "Preço mínimo (€)",
        "lucro_total": "Lucro total (€)",
        "lucro_medio": "Lucro médio por automóvel (€)",
        "margem_media": "Margem média (%)",
        "km_medio": "Quilometragem média (km)",
        "idade_media": "Idade média (anos)",
    }
    linhas = []
    for chave, rotulo in nomes.items():
        if chave in kpis:
            linhas.append({"Indicador": rotulo, "Valor": round(kpis[chave], 2)})
    return pd.DataFrame(linhas)


def _tabela_por_grupo(df, coluna_grupo):
    """Cria resumo de vendas, faturação e lucro (se existir) por Marca ou Modelo."""
    if coluna_grupo not in df.columns or "Preço de venda" not in df.columns:
        return None
    df_val = df.dropna(subset=[coluna_grupo, "Preço de venda"])
    if df_val.empty:
        return None

    res = df_val.groupby(coluna_grupo)["Preço de venda"].agg(["count", "sum", "mean"])
    res.columns = ["Nº Vendas", "Faturação (€)", "Preço médio (€)"]

    total_fat = res["Faturação (€)"].sum()
    if total_fat > 0:
        res["Peso faturação (%)"] = (res["Faturação (€)"] / total_fat) * 100

    if "Lucro" in df_val.columns:
        res["Lucro total (€)"] = df_val.groupby(coluna_grupo)["Lucro"].sum()
    if "Margem (%)" in df_val.columns:
        res["Margem média (%)"] = df_val.groupby(coluna_grupo)["Margem (%)"].mean()

    return res.sort_values(by="Faturação (€)", ascending=False).round(2).reset_index()


def gerar_excel_relatorio(
    df_original,
    df_tratado,
    df_filtrado,
    kpis,
    tabela_mensal=None,
    resultado_cruzamento=None,
    folhas_ativas=None,
):
    """Gera um ficheiro Excel (.xlsx) em memória com múltiplas folhas."""
    if folhas_ativas is None:
        folhas_ativas = {
            "indicadores", "marca_modelo", "cruzamento",
            "estatisticas", "originais", "tratados", "filtrados",
        }

    buffer = BytesIO()
    folhas_escritas = []

    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        def escrever(nome_folha, df_folha):
            if df_folha is None or df_folha.empty:
                return
            nome_limpo = nome_folha[:31]
            _remover_fuso_horario(df_folha).to_excel(writer, sheet_name=nome_limpo, index=False)
            _ajustar_largura_colunas(writer.sheets[nome_limpo])
            folhas_escritas.append(nome_limpo)

        if "indicadores" in folhas_ativas:
            escrever("Indicadores", _tabela_resumo_kpis(kpis))
            if tabela_mensal is not None:
                escrever("Evolução mensal", tabela_mensal.round(2))

        if "marca_modelo" in folhas_ativas:
            escrever("Análise Marca", _tabela_por_grupo(df_filtrado, "Marca"))
            escrever("Análise Modelo", _tabela_por_grupo(df_filtrado, "Modelo"))

        if "cruzamento" in folhas_ativas and resultado_cruzamento and "tabela" in resultado_cruzamento:
            escrever("Cruzamento atual", resultado_cruzamento["tabela"].round(2))

        if "estatisticas" in folhas_ativas:
            df_num = df_filtrado.select_dtypes(include="number")
            if not df_num.empty:
                est = df_num.describe().round(2).reset_index(names="Estatística")
                escrever("Estatísticas", est)

        if "originais" in folhas_ativas:
            escrever("Dados originais", df_original)

        if "tratados" in folhas_ativas:
            escrever("Dados tratados", df_tratado)

        if "filtrados" in folhas_ativas:
            escrever("Dados filtrados", df_filtrado)

    buffer.seek(0)
    return buffer.getvalue(), folhas_escritas