import re
import pandas as pd

# Colunas onde valores negativos não fazem sentido num negócio automóvel
COLUNAS_NAO_NEGATIVAS = {
    "Preço de venda",
    "Custo de aquisição",
    "Quilometragem",
    "Ano do veículo",
}

COLUNAS_NUMERICAS_ESPERADAS = {
    "Preço de venda",
    "Custo de aquisição",
    "Quilometragem",
    "Ano do veículo",
    "Lucro",
    "Margem (%)",
}

COLUNAS_CATEGORICAS_CONHECIDAS = {"Marca", "Modelo", "Combustível", "Transmissão"}


def converter_numero_flexivel(valor):
    """Converte textos como '22 500 €' ou '22.500,50' para número (float)."""
    if pd.isna(valor):
        return None
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return float(valor)

    texto = str(valor).strip()
    # Remove moeda, percentagem e espaços
    texto = re.sub(r"[€$\s\u00a0%]", "", texto)
    if texto == "":
        return None

    # Distinguir formato europeu (22.500,50) de formato inglês (22,500.50)
    if "," in texto and "." in texto:
        if texto.rfind(",") > texto.rfind("."):
            texto = texto.replace(".", "").replace(",", ".")
        else:
            texto = texto.replace(",", "")
    elif "," in texto:
        texto = texto.replace(",", ".")

    try:
        return float(texto)
    except ValueError:
        return None


def eh_numerica(serie):
    return pd.api.types.is_numeric_dtype(serie) and not pd.api.types.is_bool_dtype(serie)


def analisar_qualidade(df):
    """Analisa o DataFrame sem o alterar e devolve um relatório de problemas."""
    problemas = []

    # 1. Linhas duplicadas
    num_duplicados = int(df.duplicated().sum())
    if num_duplicados > 0:
        problemas.append({
            "Problema": "Valores duplicados",
            "Coluna": "(Todas)",
            "Quantidade": num_duplicados,
            "Detalhe": "Linhas completamente iguais a outra venda já registada.",
        })

    for col in df.columns:
        serie = df[col]
        validas = serie.dropna()

        # 2. Colunas sem informação útil
        if len(validas) == 0:
            problemas.append({
                "Problema": "Coluna sem informação útil",
                "Coluna": col,
                "Quantidade": len(df),
                "Detalhe": "Coluna completamente vazia.",
            })
            continue

        if validas.nunique() == 1 and len(df) > 1:
            problemas.append({
                "Problema": "Coluna sem informação útil",
                "Coluna": col,
                "Quantidade": 1,
                "Detalhe": f"Todos os registos têm o mesmo valor ('{validas.iloc[0]}').",
            })

        # 3. Células vazias
        vazios = int(serie.isna().sum())
        if vazios > 0:
            problemas.append({
                "Problema": "Células vazias",
                "Coluna": col,
                "Quantidade": vazios,
                "Detalhe": f"{vazios / len(df) * 100:.1f}% da coluna está vazia.",
            })

        # 4. Números guardados como texto / formatos diferentes
        if col in COLUNAS_NUMERICAS_ESPERADAS and not eh_numerica(serie):
            convertidos = validas.apply(converter_numero_flexivel)
            qtd_convertiveis = int(convertidos.notna().sum())
            qtd_invalidos = int(convertidos.isna().sum())
            problemas.append({
                "Problema": "Números como texto / formato misto",
                "Coluna": col,
                "Quantidade": qtd_convertiveis,
                "Detalhe": f"{qtd_convertiveis} valor(es) convertíveis para número ({qtd_invalidos} inválidos).",
            })

        # 5. Valores negativos onde não fazem sentido
        if col in COLUNAS_NAO_NEGATIVAS and eh_numerica(serie):
            negativos = int((validas < 0).sum())
            if negativos > 0:
                problemas.append({
                    "Problema": "Valores negativos inválidos",
                    "Coluna": col,
                    "Quantidade": negativos,
                    "Detalhe": f"Valores abaixo de zero não fazem sentido em '{col}'.",
                })

        # 6. Datas inválidas
        if col == "Data da venda" and not pd.api.types.is_datetime64_any_dtype(serie):
            datas = pd.to_datetime(validas, errors="coerce", dayfirst=True)
            invalidas = int(datas.isna().sum())
            if invalidas > 0:
                problemas.append({
                    "Problema": "Datas inválidas",
                    "Coluna": col,
                    "Quantidade": invalidas,
                    "Detalhe": "Registos que não puderam ser interpretados como data.",
                })

        # 7. Categorias escritas de formas diferentes (ex.: 'Gasolina' vs 'gasolina')
        eh_texto = pd.api.types.is_object_dtype(serie) or pd.api.types.is_string_dtype(serie)
        if eh_texto and (col in COLUNAS_CATEGORICAS_CONHECIDAS or validas.nunique() <= 30):
            unicos_orig = validas.astype(str).unique()
            grupos = {}
            for valor in unicos_orig:
                chave = valor.strip().lower()
                grupos.setdefault(chave, []).append(valor)

            inconsistentes = [variantes for variantes in grupos.values() if len(variantes) > 1]
            if inconsistentes:
                exemplos = "; ".join(" / ".join(repr(x) for x in g) for g in inconsistentes[:3])
                problemas.append({
                    "Problema": "Categorias inconsistentes",
                    "Coluna": col,
                    "Quantidade": len(inconsistentes),
                    "Detalhe": f"Grafias diferentes para a mesma categoria: {exemplos}",
                })

        # 8. Valores extremos (outliers) pelo método IQR
        if eh_numerica(serie) and col != "Ano do veículo" and len(validas) >= 4:
            q1 = validas.quantile(0.25)
            q3 = validas.quantile(0.75)
            iqr = q3 - q1
            if iqr > 0:
                lim_inf = q1 - 1.5 * iqr
                lim_sup = q3 + 1.5 * iqr
                qtd_outliers = int(((validas < lim_inf) | (validas > lim_sup)).sum())
                if qtd_outliers > 0:
                    problemas.append({
                        "Problema": "Valores extremos (outliers)",
                        "Coluna": col,
                        "Quantidade": qtd_outliers,
                        "Detalhe": f"Fora do intervalo esperado [{lim_inf:.0f}, {lim_sup:.0f}]. Não são eliminados automaticamente.",
                    })

    return pd.DataFrame(problemas)


def aplicar_tratamento(
    df,
    remover_duplicados=False,
    padronizar_categorias=False,
    converter_numeros=False,
    converter_datas=False,
    remover_negativos=False,
):
    """Aplica apenas as limpezas escolhidas pelo utilizador e devolve (df_tratado, registo)."""
    df_tratado = df.copy()
    registo = []

    if remover_duplicados:
        antes = len(df_tratado)
        df_tratado = df_tratado.drop_duplicates().reset_index(drop=True)
        removidas = antes - len(df_tratado)
        if removidas > 0:
            registo.append(f"Removida(s) {removidas} linha(s) duplicada(s).")

    if converter_numeros:
        for col in df_tratado.columns:
            if col in COLUNAS_NUMERICAS_ESPERADAS and not eh_numerica(df_tratado[col]):
                df_tratado[col] = df_tratado[col].apply(converter_numero_flexivel)
                registo.append(f"Coluna '{col}' convertida para valores numéricos.")

    if converter_datas and "Data da venda" in df_tratado.columns:
        if not pd.api.types.is_datetime64_any_dtype(df_tratado["Data da venda"]):
            antes_nulos = int(df_tratado["Data da venda"].isna().sum())
            df_tratado["Data da venda"] = pd.to_datetime(
                df_tratado["Data da venda"], errors="coerce", dayfirst=True
            )
            novos_nulos = int(df_tratado["Data da venda"].isna().sum()) - antes_nulos
            registo.append(
                f"Coluna 'Data da venda' convertida para datas ({novos_nulos} inválida(s) marcada(s) como vazia)."
            )

    if padronizar_categorias:
        for col in df_tratado.columns:
            serie = df_tratado[col]
            eh_texto = pd.api.types.is_object_dtype(serie) or pd.api.types.is_string_dtype(serie)
            if eh_texto and (col in COLUNAS_CATEGORICAS_CONHECIDAS or serie.dropna().nunique() <= 30):
                # Escolhe a grafia mais frequente para cada grupo (mantém 'BMW' em maiúsculas!)
                mapa_frequente = {}
                contagens = serie.dropna().astype(str).value_counts()
                for texto_orig in contagens.index:
                    chave = texto_orig.strip().lower()
                    if chave not in mapa_frequente:
                        mapa_frequente[chave] = texto_orig.strip()

                alterados = 0
                novos_valores = []
                for v in serie:
                    if pd.isna(v):
                        novos_valores.append(v)
                    else:
                        v_str = str(v)
                        v_padrao = mapa_frequente[v_str.strip().lower()]
                        if v_padrao != v_str:
                            alterados += 1
                        novos_valores.append(v_padrao)

                if alterados > 0:
                    df_tratado[col] = novos_valores
                    registo.append(f"Padronizada(s) {alterados} célula(s) na coluna '{col}'.")

    if remover_negativos:
        for col in df_tratado.columns:
            if col in COLUNAS_NAO_NEGATIVAS and eh_numerica(df_tratado[col]):
                mascara_neg = df_tratado[col] < 0
                qtd = int(mascara_neg.sum())
                if qtd > 0:
                    df_tratado.loc[mascara_neg, col] = None
                    registo.append(f"{qtd} valor(es) negativo(s) em '{col}' marcados como vazios.")

    return df_tratado, registo


if __name__ == "__main__":
    from column_detector import identificar_colunas_df

    df_ex = pd.read_excel("vendas_automoveis_exemplo.xlsx", engine="openpyxl")
    detecao = identificar_colunas_df(df_ex)
    mapa = dict(zip(detecao["Coluna original"], detecao["Variável identificada"]))
    df_ex = df_ex.rename(columns=mapa)

    relatorio = analisar_qualidade(df_ex)
    print(relatorio.to_string(index=False))