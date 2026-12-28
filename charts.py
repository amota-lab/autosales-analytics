import plotly.express as px


def grafico_cruzamento(resultado):
    """Cria automaticamente o gráfico Plotly adequado ao resultado de executar_cruzamento()."""
    if "erro" in resultado:
        return None

    tipo = resultado["tipo_analise"]
    var_x = resultado["var_x"]
    var_y = resultado["var_y"]
    tabela = resultado["tabela"]
    dados = resultado["dados_plot"]

    # 1. Categórica (ou Ano) × Numérica -> Barras (ou Linha se for Ano)
    if tipo == "cat_num":
        if var_x == "Ano do veículo":
            fig = px.line(
                tabela,
                x=var_x,
                y="Média",
                markers=True,
                title=f"Média de {var_y} por {var_x}",
            )
        else:
            metrica = "Total" if "Peso (%)" in tabela.columns else "Média"
            fig = px.bar(
                tabela,
                x=var_x,
                y=metrica,
                text_auto=".0f",
                title=f"{metrica} de {var_y} por {var_x}",
                color=metrica,
            )
        fig.update_layout(height=420, xaxis_title=var_x)
        return fig

    # 2. Data × Numérica -> Gráfico de linhas temporal
    if tipo == "data_num":
        fig = px.line(
            tabela,
            x="Período",
            y="Total",
            markers=True,
            title=f"Evolução mensal de {var_y}",
        )
        fig.update_layout(height=420, xaxis_title="Mês", yaxis_title=f"Total de {var_y}")
        return fig

    # 3. Numérica × Numérica -> Gráfico de dispersão
    if tipo == "num_num":
        fig = px.scatter(
            dados,
            x=var_x,
            y=var_y,
            opacity=0.75,
            title=f"Relação entre {var_x} e {var_y} (r = {resultado['correlacao']:.2f})",
        )
        fig.update_layout(height=420)
        return fig

    # 4. Categórica × Categórica -> Barras agrupadas
    if tipo == "cat_cat":
        fig = px.histogram(
            dados,
            x=var_x,
            color=var_y,
            barmode="group",
            text_auto=True,
            title=f"Contagem por {var_x} e {var_y}",
        )
        fig.update_layout(height=420, yaxis_title="Nº de vendas")
        return fig

    return None


def grafico_circular_peso(resultado):
    """Cria um gráfico circular se houver até 8 categorias e peso percentual."""
    if resultado.get("tipo_analise") != "cat_num":
        return None
    tabela = resultado["tabela"]
    var_x = resultado["var_x"]
    if "Peso (%)" in tabela.columns and 2 <= len(tabela) <= 8:
        fig = px.pie(
            tabela,
            names=var_x,
            values="Total",
            hole=0.4,
            title=f"Peso de cada {var_x} no total de {resultado['var_y']}",
        )
        fig.update_layout(height=420)
        return fig
    return None


def gerar_graficos_dashboard(df_calc, tabela_mensal):
    """Gera automaticamente gráficos de negócio apenas para as variáveis disponíveis."""
    graficos = []

    # 1. Evolução mensal da faturação (Linha)
    if tabela_mensal is not None and "Faturação (€)" in tabela_mensal.columns:
        fig = px.line(
            tabela_mensal,
            x="Período",
            y="Faturação (€)",
            markers=True,
            title="Evolução mensal da faturação (€)",
        )
        fig.update_layout(height=380)
        graficos.append(fig)

    # 2. Faturação por Marca (Barras)
    if "Marca" in df_calc.columns and "Preço de venda" in df_calc.columns:
        df_m = df_calc.dropna(subset=["Marca", "Preço de venda"])
        if len(df_m) > 0:
            res = df_m.groupby("Marca")["Preço de venda"].sum().sort_values(ascending=False).reset_index()
            fig = px.bar(
                res,
                x="Marca",
                y="Preço de venda",
                text_auto=".0f",
                title="Faturação total por Marca (€)",
                color="Preço de venda",
            )
            fig.update_layout(height=380, yaxis_title="Faturação (€)")
            graficos.append(fig)

    # 3. Lucro por Marca (Barras — só se Lucro existir!)
    if "Marca" in df_calc.columns and "Lucro" in df_calc.columns:
        df_l = df_calc.dropna(subset=["Marca", "Lucro"])
        if len(df_l) > 0:
            res = df_l.groupby("Marca")["Lucro"].sum().sort_values(ascending=False).reset_index()
            fig = px.bar(
                res,
                x="Marca",
                y="Lucro",
                text_auto=".0f",
                title="Lucro total por Marca (€)",
                color="Lucro",
            )
            fig.update_layout(height=380, yaxis_title="Lucro (€)")
            graficos.append(fig)

    # 4. Distribuição por Combustível (Circular)
    if "Combustível" in df_calc.columns:
        cont = df_calc["Combustível"].dropna().value_counts().reset_index()
        cont.columns = ["Combustível", "Vendas"]
        if 2 <= len(cont) <= 8:
            fig = px.pie(
                cont,
                names="Combustível",
                values="Vendas",
                hole=0.4,
                title="Distribuição das vendas por Combustível",
            )
            fig.update_layout(height=380)
            graficos.append(fig)

    # 5. Quilometragem × Preço (Dispersão)
    if "Quilometragem" in df_calc.columns and "Preço de venda" in df_calc.columns:
        df_km = df_calc.dropna(subset=["Quilometragem", "Preço de venda"])
        if len(df_km) >= 3:
            cor = "Combustível" if "Combustível" in df_km.columns else None
            fig = px.scatter(
                df_km,
                x="Quilometragem",
                y="Preço de venda",
                color=cor,
                opacity=0.75,
                title="Relação Quilometragem × Preço de venda",
            )
            fig.update_layout(height=380)
            graficos.append(fig)

    # 6. Distribuição dos Preços de venda (Histograma)
    if "Preço de venda" in df_calc.columns:
        df_p = df_calc.dropna(subset=["Preço de venda"])
        if len(df_p) >= 4:
            fig = px.histogram(
                df_p,
                x="Preço de venda",
                nbins=15,
                title="Distribuição dos Preços de venda (€)",
            )
            fig.update_layout(height=380, yaxis_title="Nº de automóveis")
            graficos.append(fig)

    return graficos