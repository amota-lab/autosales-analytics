import pandas as pd
import streamlit as st

from analytics import calcular_indicadores, preparar_colunas_calculadas
from charts import gerar_graficos_dashboard, grafico_circular_peso, grafico_cruzamento
from column_detector import OPCOES_VARIAVEIS, identificar_colunas_df
from cross_analysis import classificar_variaveis, executar_cruzamento, sugerir_cruzamentos
from data_quality import analisar_qualidade, aplicar_tratamento
from export_excel import gerar_excel_relatorio


def formatar_euros(valor):
    return f"{valor:,.0f} €".replace(",", " ")


def formatar_numero(valor, casas=0):
    return f"{valor:,.{casas}f}".replace(",", " ")


def aplicar_filtros_sidebar(df_base):
    """Cria filtros dinâmicos na barra lateral apenas para as variáveis existentes."""
    st.sidebar.header("Filtros")
    df_filt = df_base.copy()
    filtros_ativos = 0

    for col in ["Marca", "Modelo", "Combustível"]:
        if col in df_filt.columns:
            opcoes = sorted(df_filt[col].dropna().astype(str).unique())
            if opcoes:
                escolhidos = st.sidebar.multiselect(col, options=opcoes)
                if escolhidos:
                    df_filt = df_filt[df_filt[col].astype(str).isin(escolhidos)]
                    filtros_ativos += 1

    if "Ano do veículo" in df_base.columns:
        s_ano = df_base["Ano do veículo"].dropna()
        if len(s_ano) > 0:
            ano_min, ano_max = int(s_ano.min()), int(s_ano.max())
            if ano_min < ano_max:
                faixa_ano = st.sidebar.slider("Ano do veículo", ano_min, ano_max, (ano_min, ano_max))
                if faixa_ano != (ano_min, ano_max):
                    df_filt = df_filt[df_filt["Ano do veículo"].between(faixa_ano[0], faixa_ano[1])]
                    filtros_ativos += 1

    if "Data da venda" in df_base.columns:
        s_data = df_base["Data da venda"].dropna()
        if len(s_data) > 0:
            d_min, d_max = s_data.min().date(), s_data.max().date()
            if d_min < d_max:
                datas_sel = st.sidebar.date_input(
                    "Período de venda",
                    value=(d_min, d_max),
                    min_value=d_min,
                    max_value=d_max,
                )
                if isinstance(datas_sel, (tuple, list)) and len(datas_sel) == 2:
                    if (datas_sel[0], datas_sel[1]) != (d_min, d_max):
                        df_filt = df_filt[
                            df_filt["Data da venda"].dt.date.between(datas_sel[0], datas_sel[1])
                        ]
                        filtros_ativos += 1

    if "Preço de venda" in df_base.columns:
        s_preco = df_base["Preço de venda"].dropna()
        if len(s_preco) > 0:
            p_min, p_max = float(s_preco.min()), float(s_preco.max())
            if p_min < p_max:
                faixa_preco = st.sidebar.slider("Preço de venda (€)", p_min, p_max, (p_min, p_max))
                if faixa_preco != (p_min, p_max):
                    df_filt = df_filt[df_filt["Preço de venda"].between(faixa_preco[0], faixa_preco[1])]
                    filtros_ativos += 1

    if "Quilometragem" in df_base.columns:
        s_km = df_base["Quilometragem"].dropna()
        if len(s_km) > 0:
            km_min, km_max = float(s_km.min()), float(s_km.max())
            if km_min < km_max:
                faixa_km = st.sidebar.slider("Quilometragem (km)", km_min, km_max, (km_min, km_max))
                if faixa_km != (km_min, km_max):
                    df_filt = df_filt[df_filt["Quilometragem"].between(faixa_km[0], faixa_km[1])]
                    filtros_ativos += 1

    st.sidebar.divider()
    st.sidebar.metric("Vendas filtradas", f"{len(df_filt)} / {len(df_base)}")
    return df_filt, filtros_ativos


st.set_page_config(
    page_title="AutoSales Analytics",
    page_icon="🚗",
    layout="wide",
)

st.title("🚗 AutoSales Analytics")
st.subheader("Análise inteligente de vendas de automóveis")
st.caption(
    "Privacidade: os ficheiros são processados localmente em memória e não ficam guardados. "
    "Ficheiros com macros (.xlsm) não são aceites."
)

ficheiro_carregado = st.file_uploader(
    label="Escolhe um ficheiro de vendas (Excel ou CSV)",
    type=["xlsx", "csv"],
)

if ficheiro_carregado is None:
    st.info("Carrega um ficheiro .xlsx ou .csv para começar.")
    st.stop()

nome_ficheiro = ficheiro_carregado.name.lower()

try:
    if nome_ficheiro.endswith(".csv"):
        df_original = pd.read_csv(ficheiro_carregado, sep=None, engine="python")
    elif nome_ficheiro.endswith(".xlsx"):
        df_original = pd.read_excel(ficheiro_carregado, engine="openpyxl")
    else:
        st.error("Formato não suportado. Usa apenas .xlsx ou .csv.")
        st.stop()
except Exception as erro:
    st.error(f"Não foi possível ler o ficheiro: {erro}")
    st.stop()

(
    tab_visao,
    tab_dados,
    tab_ident,
    tab_qualidade,
    tab_indicadores,
    tab_cruzamento,
    tab_graficos,
    tab_exportacao,
) = st.tabs([
    "Visão geral",
    "Dados carregados",
    "Identificação de variáveis",
    "Qualidade dos dados",
    "Indicadores",
    "Análise e cruzamento",
    "Gráficos",
    "Exportação",
])

# --- Separador 2: Dados carregados ---
with tab_dados:
    num_linhas, num_colunas = df_original.shape
    c1, c2, c3 = st.columns(3)
    c1.metric("Linhas (registos)", num_linhas)
    c2.metric("Colunas (variáveis)", num_colunas)
    c3.metric("Total de células", num_linhas * num_colunas)

    st.subheader("Dados originais (intactos)")
    st.dataframe(df_original)

# --- Separador 3: Identificação de variáveis ---
with tab_ident:
    st.write(
        "Revê a tabela abaixo. Podes **alterar** a variável identificada, marcar como "
        "**Variável adicional**, **Ignorar coluna** e **confirmar** cada linha."
    )

    tabela_detecao = identificar_colunas_df(df_original)
    tabela_detecao["Confirmar"] = tabela_detecao["Confiança"] == "Alta"

    opcoes_selecao = list(dict.fromkeys(
        OPCOES_VARIAVEIS + ["Não identificada", "Sem dados suficientes", "Ambígua — confirmar"]
    ))

    tabela_editada = st.data_editor(
        tabela_detecao,
        hide_index=True,
        disabled=["Coluna original", "Confiança", "Motivo", "Exemplos"],
        column_config={
            "Variável identificada": st.column_config.SelectboxColumn(
                label="Variável identificada",
                options=opcoes_selecao,
                required=True,
            ),
            "Confirmar": st.column_config.CheckboxColumn(
                label="Confirmada",
                default=False,
            ),
        },
        key=f"editor_{ficheiro_carregado.name}",
    )

    estados_especiais = {
        "Não identificada",
        "Sem dados suficientes",
        "Ambígua — confirmar",
        "Variável adicional",
        "Ignorar coluna",
    }

    por_confirmar = tabela_editada[tabela_editada["Confirmar"] == False]
    if len(por_confirmar) > 0:
        st.warning(f"Existem {len(por_confirmar)} coluna(s) por confirmar.")

    df_mapeado = df_original.copy()
    colunas_a_ignorar = []
    nomes_renomear = {}

    for _, linha in tabela_editada.iterrows():
        col_orig = linha["Coluna original"]
        var_dest = linha["Variável identificada"]
        if var_dest in {"Ignorar coluna", "Sem dados suficientes"}:
            colunas_a_ignorar.append(col_orig)
        elif var_dest not in estados_especiais:
            nomes_renomear[col_orig] = var_dest

    valores_destino = list(nomes_renomear.values())
    duplicadas = {v for v in valores_destino if valores_destino.count(v) > 1}
    if duplicadas:
        st.error(
            f"Conflito: mais de uma coluna está associada a {sorted(duplicadas)}. "
            "Altera uma delas antes de avançar."
        )
        st.stop()

    df_mapeado = df_mapeado.drop(columns=colunas_a_ignorar).rename(columns=nomes_renomear)
    st.success("Mapeamento aplicado (dados originais mantidos intactos).")

# --- Separador 4: Qualidade dos dados ---
with tab_qualidade:
    st.write(
        "Nenhum dado é alterado ou eliminado automaticamente. "
        "Analisa os problemas encontrados e escolhe o tratamento que pretendes aplicar."
    )

    relatorio = analisar_qualidade(df_mapeado)

    if relatorio.empty:
        st.success("Excelente! Não foram encontrados problemas de qualidade.")
    else:
        st.subheader("Problemas encontrados")
        st.dataframe(relatorio, hide_index=True)

    st.subheader("Opções de tratamento (escolhe o que queres aplicar)")
    col_a, col_b = st.columns(2)
    with col_a:
        opt_duplicados = st.checkbox("Remover linhas duplicadas", value=False)
        opt_categorias = st.checkbox("Padronizar categorias (maiúsculas/espaços)", value=False)
        opt_negativos = st.checkbox("Marcar valores negativos inválidos como vazios", value=False)
    with col_b:
        opt_numeros = st.checkbox("Converter números guardados como texto", value=False)
        opt_datas = st.checkbox("Converter textos em datas válidas", value=False)

    df_tratado, registo_acoes = aplicar_tratamento(
        df_mapeado,
        remover_duplicados=opt_duplicados,
        padronizar_categorias=opt_categorias,
        converter_numeros=opt_numeros,
        converter_datas=opt_datas,
        remover_negativos=opt_negativos,
    )

    c1, c2, c3 = st.columns(3)
    c1.metric("Linhas originais", len(df_mapeado))
    c2.metric("Linhas tratadas", len(df_tratado))
    c3.metric("Diferença", len(df_tratado) - len(df_mapeado))

    if registo_acoes:
        st.success("Alterações aplicadas:\n" + "\n".join(f"- {a}" for a in registo_acoes))
    else:
        st.info("Nenhuma alteração aplicada ainda — estás a ver os dados sem limpeza.")

    with st.expander("Ver dados tratados"):
        st.dataframe(df_tratado)

# --- Pipeline: Cálculos -> Filtros -> KPIs -> Gráficos ---
df_calc = preparar_colunas_calculadas(df_tratado)
df_filtrado, filtros_ativos = aplicar_filtros_sidebar(df_calc)
kpis, tabela_mensal = calcular_indicadores(df_filtrado)
graficos = gerar_graficos_dashboard(df_filtrado, tabela_mensal)

# --- Separador 1: Visão geral ---
with tab_visao:
    if filtros_ativos > 0:
        st.info(f"A mostrar dados com **{filtros_ativos} filtro(s) ativo(s)**.")

    if df_filtrado.empty:
        st.warning("Nenhum automóvel corresponde aos filtros selecionados.")
    else:
        v1, v2, v3, v4 = st.columns(4)
        v1.metric("Automóveis vendidos", kpis["total_vendas"])
        if "faturacao_total" in kpis:
            v2.metric("Faturação total", formatar_euros(kpis["faturacao_total"]))
        if "lucro_total" in kpis:
            v3.metric("Lucro total", formatar_euros(kpis["lucro_total"]))
        elif "preco_medio" in kpis:
            v3.metric("Preço médio", formatar_euros(kpis["preco_medio"]))
        if "margem_media" in kpis:
            v4.metric("Margem média", f"{kpis['margem_media']:.1f} %")
        elif "km_medio" in kpis:
            v4.metric("KM médio", f"{formatar_numero(kpis['km_medio'])} km")

        st.caption(
            f"Qualidade: {len(relatorio)} alerta(s) encontrado(s) "
            "(revê no separador 'Qualidade dos dados')."
        )

        if graficos:
            vg1, vg2 = st.columns(2)
            vg1.plotly_chart(graficos[0], key="visao_fig_0")
            if len(graficos) > 1:
                vg2.plotly_chart(graficos[1], key="visao_fig_1")

# --- Separador 5: Indicadores empresariais ---
with tab_indicadores:
    if df_filtrado.empty:
        st.warning("Nenhum automóvel corresponde aos filtros selecionados.")
    else:
        st.subheader("Resumo de vendas e faturação")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Automóveis vendidos", kpis["total_vendas"])

        if "faturacao_total" in kpis:
            c2.metric("Faturação total", formatar_euros(kpis["faturacao_total"]))
            c3.metric("Preço médio de venda", formatar_euros(kpis["preco_medio"]))
            c4.metric(
                "Preço máx. / mín.",
                f"{formatar_euros(kpis['preco_max'])} / {formatar_euros(kpis['preco_min'])}",
            )
        else:
            st.info("Sem coluna 'Preço de venda' — indicadores de faturação indisponíveis.")

        if "lucro_total" in kpis:
            st.subheader("Rentabilidade")
            l1, l2, l3 = st.columns(3)
            l1.metric("Lucro total", formatar_euros(kpis["lucro_total"]))
            l2.metric("Lucro médio por automóvel", formatar_euros(kpis["lucro_medio"]))
            if "margem_media" in kpis:
                l3.metric("Margem média", f"{kpis['margem_media']:.1f} %")
            if kpis["qtd_com_lucro"] < kpis["total_vendas"]:
                st.caption(
                    f"Nota: lucro calculado em {kpis['qtd_com_lucro']} de {kpis['total_vendas']} "
                    "vendas (as restantes não têm custo de aquisição ou preço válido)."
                )
        else:
            st.info("Sem coluna 'Custo de aquisição' (ou 'Lucro') — rentabilidade não calculada.")

        if "km_medio" in kpis or "idade_media" in kpis:
            st.subheader("Perfil dos veículos vendidos")
            p1, p2 = st.columns(2)
            if "km_medio" in kpis:
                p1.metric("Quilometragem média", f"{formatar_numero(kpis['km_medio'])} km")
            if "idade_media" in kpis:
                p2.metric("Idade média dos veículos", f"{kpis['idade_media']:.1f} anos")

        if tabela_mensal is not None:
            st.subheader("Evolução mensal")
            st.dataframe(tabela_mensal, hide_index=True)
        else:
            st.info("Sem coluna 'Data da venda' válida — evolução mensal indisponível.")

# --- Separador 6: Análise e cruzamento ---
resultado_cruz = None
with tab_cruzamento:
    if df_filtrado.empty:
        st.warning("Nenhum automóvel corresponde aos filtros selecionados.")
    else:
        tipos_var = classificar_variaveis(df_filtrado)
        vars_analisaveis = [c for c, t in tipos_var.items() if t in {"data", "numerica", "categorica"}]

        if len(vars_analisaveis) < 2:
            st.info("São necessárias pelo menos 2 variáveis válidas para cruzar dados.")
        else:
            sugestoes = sugerir_cruzamentos(df_filtrado, tipos_var)

            modo = st.radio(
                "Como queres escolher a análise?",
                ["Sugestões automáticas", "Escolha manual"],
                horizontal=True,
            )

            var_x, var_y, pergunta = None, None, None

            if modo == "Sugestões automáticas" and sugestoes:
                titulos = [s["titulo"] for s in sugestoes]
                escolhido = st.selectbox("Escolhe uma análise sugerida", titulos)
                sug = next(s for s in sugestoes if s["titulo"] == escolhido)
                var_x, var_y, pergunta = sug["var_x"], sug["var_y"], sug["pergunta"]
                st.caption(f"Pergunta de negócio: {pergunta}")
            else:
                if modo == "Sugestões automáticas" and not sugestoes:
                    st.info("Sem sugestões automáticas para estas colunas — usa a escolha manual.")
                cx, cy = st.columns(2)
                var_x = cx.selectbox("Variável 1", vars_analisaveis, index=0)
                var_y = cy.selectbox("Variável 2", vars_analisaveis, index=1)

            resultado_cruz = executar_cruzamento(df_filtrado, var_x, var_y, tipos_var)

            if "erro" in resultado_cruz:
                st.warning(resultado_cruz["erro"])
            else:
                st.success(resultado_cruz["resumo"])
                if resultado_cruz["aviso"]:
                    st.info(resultado_cruz["aviso"])

                fig_principal = grafico_cruzamento(resultado_cruz)
                fig_pie = grafico_circular_peso(resultado_cruz)

                if fig_principal and fig_pie:
                    cg1, cg2 = st.columns(2)
                    cg1.plotly_chart(fig_principal, key="cruz_fig_main")
                    cg2.plotly_chart(fig_pie, key="cruz_fig_pie")
                elif fig_principal:
                    st.plotly_chart(fig_principal, key="cruz_fig_single")

                st.dataframe(resultado_cruz["tabela"], hide_index=True)

# --- Separador 7: Gráficos automáticos ---
with tab_graficos:
    if df_filtrado.empty:
        st.warning("Nenhum automóvel corresponde aos filtros selecionados.")
    elif not graficos:
        st.info("Não existem variáveis suficientes para gerar gráficos automáticos.")
    else:
        for i in range(0, len(graficos), 2):
            col1, col2 = st.columns(2)
            col1.plotly_chart(graficos[i], key=f"graf_fig_{i}")
            if i + 1 < len(graficos):
                col2.plotly_chart(graficos[i + 1], key=f"graf_fig_{i + 1}")

# --- Separador 8: Exportação para Excel ---
with tab_exportacao:
    st.write("Escolhe as folhas que queres incluir no relatório Excel (.xlsx).")

    e1, e2 = st.columns(2)
    with e1:
        exp_indicadores = st.checkbox("Indicadores e evolução mensal", value=True)
        exp_marca_modelo = st.checkbox("Análises por Marca e Modelo", value=True)
        exp_cruzamento = st.checkbox("Cruzamento selecionado", value=True)
        exp_estatisticas = st.checkbox("Resultados estatísticos", value=True)
    with e2:
        exp_originais = st.checkbox("Dados originais", value=True)
        exp_tratados = st.checkbox("Dados tratados", value=True)
        exp_filtrados = st.checkbox("Dados filtrados", value=True)

    folhas_ativas = set()
    if exp_indicadores:
        folhas_ativas.add("indicadores")
    if exp_marca_modelo:
        folhas_ativas.add("marca_modelo")
    if exp_cruzamento:
        folhas_ativas.add("cruzamento")
    if exp_estatisticas:
        folhas_ativas.add("estatisticas")
    if exp_originais:
        folhas_ativas.add("originais")
    if exp_tratados:
        folhas_ativas.add("tratados")
    if exp_filtrados:
        folhas_ativas.add("filtrados")

    if not folhas_ativas:
        st.warning("Seleciona pelo menos uma folha para exportar.")
    else:
        bytes_excel, folhas_geradas = gerar_excel_relatorio(
            df_original=df_original,
            df_tratado=df_tratado,
            df_filtrado=df_filtrado,
            kpis=kpis,
            tabela_mensal=tabela_mensal,
            resultado_cruzamento=resultado_cruz,
            folhas_ativas=folhas_ativas,
        )

        st.caption("Folhas incluídas: " + ", ".join(folhas_geradas))
        st.download_button(
            label="📥 Descarregar relatório Excel (.xlsx)",
            data=bytes_excel,
            file_name="relatorio_autosales_analytics.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )