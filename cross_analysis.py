import pandas as pd


def classificar_variaveis(df):
    """Classifica cada coluna em 'data', 'numerica', 'categorica' ou 'outra'."""
    tipos = {}
    for col in df.columns:
        serie = df[col].dropna()
        if len(serie) == 0:
            continue

        if pd.api.types.is_datetime64_any_dtype(serie):
            tipos[col] = "data"
        elif pd.api.types.is_numeric_dtype(serie) and not pd.api.types.is_bool_dtype(serie):
            tipos[col] = "numerica"
        elif serie.nunique() <= 40 or col in {"Marca", "Modelo", "Combustível", "Transmissão"}:
            tipos[col] = "categorica"
        else:
            tipos[col] = "outra"

    return tipos


def sugerir_cruzamentos(df, tipos):
    """Gera sugestões de análises úteis apenas com variáveis que existem no ficheiro."""
    regras = [
        ("Marca", "Preço de venda", "Marca × Faturação", "Que marcas geram mais faturação e qual é o peso de cada uma?"),
        ("Marca", "Lucro", "Marca × Lucro", "Que marcas geram mais lucro e melhores margens?"),
        ("Modelo", "Preço de venda", "Modelo × Preço", "Qual é o preço médio por modelo e quais são os mais caros?"),
        ("Quilometragem", "Preço de venda", "Quilometragem × Preço", "Existe relação entre quilometragem e preço?"),
        ("Data da venda", "Preço de venda", "Data × Faturação", "Como evolui a faturação ao longo do tempo?"),
        ("Combustível", "Preço de venda", "Combustível × Vendas", "Que tipos de combustível representam mais vendas e qual o preço médio?"),
        ("Combustível", "Lucro", "Combustível × Lucro", "Que tipos de combustível geram mais lucro?"),
        ("Ano do veículo", "Preço de venda", "Ano do veículo × Preço", "Como varia o preço consoante o ano de matrícula?"),
        ("Transmissão", "Preço de venda", "Transmissão × Preço", "Como se comparam os veículos manuais e automáticos?"),
    ]

    sugestoes = []
    for var_x, var_y, titulo, pergunta in regras:
        if var_x in tipos and var_y in tipos:
            sugestoes.append({
                "titulo": titulo,
                "var_x": var_x,
                "var_y": var_y,
                "pergunta": pergunta,
            })

    return sugestoes


def _descrever_correlacao(r):
    abs_r = abs(r)
    if abs_r >= 0.7:
        forca = "forte"
    elif abs_r >= 0.4:
        forca = "moderada"
    elif abs_r >= 0.2:
        forca = "fraca"
    else:
        return "muito fraca ou quase inexistente"

    direcao = "positiva (sobem juntas)" if r > 0 else "negativa (quando uma sobe, a outra desce)"
    return f"{forca} e {direcao}"


def executar_cruzamento(df, var_x, var_y, tipos):
    """Escolhe o método adequado para cruzar var_x com var_y e devolve tabela + conclusão."""
    if var_x == var_y:
        return {"erro": "Escolhe duas variáveis diferentes para cruzar."}

    tipo_x = tipos.get(var_x, "outra")
    tipo_y = tipos.get(var_y, "outra")

    # Ajustar ordem automaticamente (ex.: Numérica × Categórica -> Categórica × Numérica)
    if tipo_x == "numerica" and tipo_y in {"categorica", "data"}:
        var_x, var_y = var_y, var_x
        tipo_x, tipo_y = tipo_y, tipo_x

    # Caso especial: Ano do veículo é mais útil agrupado por ano no eixo X
    tratar_x_como_grupo = tipo_x == "categorica" or (var_x == "Ano do veículo" and tipo_y == "numerica")

    # 1. Categórica (ou Ano) × Numérica
    if tratar_x_como_grupo and tipo_y == "numerica":
        df_val = df.dropna(subset=[var_x, var_y]).copy()
        if df_val.empty:
            return {"erro": "Não existem registos válidos suficientes para este cruzamento."}

        grupo = df_val.groupby(var_x)[var_y].agg(["count", "sum", "mean", "min", "max"])
        grupo.columns = ["Nº Vendas", "Total", "Média", "Mínimo", "Máximo"]

        # Peso (%) no total apenas quando a soma faz sentido de negócio
        total_geral = grupo["Total"].sum()
        if total_geral != 0 and var_y in {"Preço de venda", "Custo de aquisição", "Lucro"}:
            grupo["Peso (%)"] = (grupo["Total"] / total_geral) * 100

        # Se for Lucro, acrescenta a Margem média por categoria
        if var_y == "Lucro" and "Margem (%)" in df_val.columns:
            grupo["Margem média (%)"] = df_val.groupby(var_x)["Margem (%)"].mean()

        if var_x == "Ano do veículo":
            grupo = grupo.sort_index()
            lider_media = grupo["Média"].idxmax()
            resumo = (
                f"O ano com maior média de '{var_y}' é **{lider_media}** "
                f"({grupo.loc[lider_media, 'Média']:,.0f}).".replace(",", " ")
            )
        else:
            ordenar_por = "Total" if "Peso (%)" in grupo.columns else "Média"
            grupo = grupo.sort_values(by=ordenar_por, ascending=False)
            lider = grupo.index[0]
            if "Peso (%)" in grupo.columns:
                resumo = (
                    f"**{lider}** lidera em '{var_y}', com **{grupo.loc[lider, 'Total']:,.0f}** "
                    f"(**{grupo.loc[lider, 'Peso (%)']:.1f}%** do total) e média de "
                    f"**{grupo.loc[lider, 'Média']:,.0f}**.".replace(",", " ")
                )
            else:
                resumo = (
                    f"**{lider}** tem a maior média de '{var_y}' "
                    f"(**{grupo.loc[lider, 'Média']:,.1f}**).".replace(",", " ")
                )

        return {
            "tipo_analise": "cat_num",
            "var_x": var_x,
            "var_y": var_y,
            "tabela": grupo.reset_index(),
            "resumo": resumo,
            "aviso": None,
            "dados_plot": df_val[[var_x, var_y]],
        }

    # 2. Data × Numérica
    if tipo_x == "data" and tipo_y == "numerica":
        df_val = df.dropna(subset=[var_x, var_y]).copy()
        if df_val.empty:
            return {"erro": "Não existem datas e valores válidos suficientes."}

        df_val["Período"] = df_val[var_x].dt.to_period("M").astype(str)
        grupo = df_val.groupby("Período")[var_y].agg(["count", "sum", "mean"]).sort_index()
        grupo.columns = ["Nº Vendas", "Total", "Média"]
        melhor_mes = grupo["Total"].idxmax()
        resumo = (
            f"O mês com maior total de '{var_y}' foi **{melhor_mes}** "
            f"(**{grupo.loc[melhor_mes, 'Total']:,.0f}** em "
            f"{int(grupo.loc[melhor_mes, 'Nº Vendas'])} vendas).".replace(",", " ")
        )

        return {
            "tipo_analise": "data_num",
            "var_x": "Período",
            "var_y": var_y,
            "tabela": grupo.reset_index(),
            "resumo": resumo,
            "aviso": None,
            "dados_plot": grupo.reset_index(),
        }

    # 3. Numérica × Numérica (Correlação de Pearson)
    if tipo_x == "numerica" and tipo_y == "numerica":
        df_val = df.dropna(subset=[var_x, var_y]).copy()
        if len(df_val) < 3:
            return {"erro": "São necessários pelo menos 3 pares válidos para calcular correlação."}

        if df_val[var_x].std() == 0 or df_val[var_y].std() == 0:
            return {"erro": "Uma das variáveis é constante — não é possível calcular correlação."}

        r = float(df_val[var_x].corr(df_val[var_y]))
        descricao = _descrever_correlacao(r)
        resumo = (
            f"A correlação entre **{var_x}** e **{var_y}** é **r = {r:.2f}**, "
            f"indicando uma relação **{descricao}** (em {len(df_val)} registos)."
        )
        estatisticas = df_val[[var_x, var_y]].describe().loc[["count", "mean", "min", "50%", "max"]]
        estatisticas.index = ["Contagem", "Média", "Mínimo", "Mediana", "Máximo"]

        return {
            "tipo_analise": "num_num",
            "var_x": var_x,
            "var_y": var_y,
            "correlacao": r,
            "tabela": estatisticas.reset_index(names="Estatística"),
            "resumo": resumo,
            "aviso": "Nota importante: correlação não significa causalidade!",
            "dados_plot": df_val[[var_x, var_y]],
        }

    # 4. Categórica × Categórica (Tabela cruzada)
    if tipo_x == "categorica" and tipo_y == "categorica":
        df_val = df.dropna(subset=[var_x, var_y]).copy()
        if df_val.empty:
            return {"erro": "Não existem pares válidos suficientes."}

        tabela = pd.crosstab(df_val[var_x], df_val[var_y], margins=True, margins_name="Total")
        pares = df_val.groupby([var_x, var_y]).size()
        top_par = pares.idxmax()
        resumo = (
            f"A combinação mais frequente é **{top_par[0]} × {top_par[1]}**, "
            f"com **{int(pares.max())}** registo(s)."
        )

        return {
            "tipo_analise": "cat_cat",
            "var_x": var_x,
            "var_y": var_y,
            "tabela": tabela.reset_index(),
            "resumo": resumo,
            "aviso": None,
            "dados_plot": df_val[[var_x, var_y]],
        }

    return {"erro": "Esta combinação de variáveis não produz uma análise útil."}