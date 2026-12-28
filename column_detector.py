import re
import unicodedata
import pandas as pd

# Dicionário de variáveis padrão e os seus sinónimos/abreviaturas (PT e EN)
DICIONARIO_SINONIMOS = {
    "Marca": [
        "marca", "brand", "make", "fabricante", "manufacturer",
    ],
    "Modelo": [
        "modelo", "modelo do veiculo", "model", "car model", "vehicle model", "versao", "version",
    ],
    "Preço de venda": [
        "preco de venda", "preco venda", "valor negocio", "valor de venda", "valor venda",
        "preco", "price", "selling price", "sale price", "sold price",
        "faturacao", "revenue", "pvp", "vlr venda",
    ],
    "Custo de aquisição": [
        "custo de aquisicao", "custo aquisicao", "custo compra", "custo de compra",
        "custo", "cost", "purchase cost", "purchase price", "buy price",
        "buying cost", "preco compra", "preco de compra",
    ],
    "Data da venda": [
        "data da venda", "data venda", "data negocio", "data",
        "sale date", "date", "sold date", "transaction date", "dt venda", "dt negocio",
    ],
    "Quilometragem": [
        "quilometragem", "km", "kms", "quilometros", "kilometers",
        "mileage", "odometer", "odometro", "milhas", "miles",
    ],
    "Combustível": [
        "combustivel", "tipo combustivel", "tipo de combustivel",
        "fuel", "fuel type", "energia", "energy",
    ],
    "Transmissão": [
        "transmissao", "caixa", "caixa velocidades", "caixa de velocidades",
        "gearbox", "transmission", "tipo caixa",
    ],
    "Ano do veículo": [
        "ano", "ano matricula", "ano do veiculo", "ano fabrico",
        "year", "model year", "reg year", "registration year",
    ],
    "Lucro": [
        "lucro", "profit", "ganho",
    ],
    "Margem (%)": [
        "margem", "margin", "profit margin", "margem percentagem",
    ],
}

# Listas de valores típicos para ajudar quando o nome da coluna não chega
VALORES_COMBUSTIVEL = {
    "gasolina", "diesel", "gasoleo", "hibrido", "eletrico",
    "petrol", "hybrid", "electric", "gpl", "lpg",
}
VALORES_TRANSMISSAO = {
    "manual", "automatica", "automatic", "auto", "cvt",
}

# Opções que vamos usar na Etapa 2 para o utilizador poder corrigir manualmente
OPCOES_VARIAVEIS = list(DICIONARIO_SINONIMOS.keys()) + [
    "Variável adicional",
    "Ignorar coluna",
]


def normalizar_texto(texto):
    """Converte texto para minúsculas, sem acentos e sem símbolos desnecessários."""
    texto = str(texto).lower()
    # Separa letras dos acentos e descarta os acentos
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(letra for letra in texto if not unicodedata.combining(letra))
    # Troca separadores comuns por espaço e remove espaços repetidos
    texto = re.sub(r"[_\-/.,()€$]+", " ", texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


def obter_exemplos(serie, limite=3):
    """Devolve até 3 exemplos únicos (em texto) dos valores existentes na coluna."""
    valores_validos = serie.dropna().unique()[:limite]
    return ", ".join(str(valor) for valor in valores_validos)


def parece_data(serie_valida):
    """Verifica se a coluna contém datas (tipo data ou padrão textual como 2024-05-10)."""
    if pd.api.types.is_datetime64_any_dtype(serie_valida):
        return True
    amostra = serie_valida.astype(str).head(20)
    padrao_data = r"^\d{2,4}[-/]\d{1,2}[-/]\d{2,4}"
    correspondencias = amostra.str.match(padrao_data).sum()
    return correspondencias >= len(amostra) * 0.8


def analisar_bonus_valores(variavel, serie_valida):
    """Atribui pontos extra se os valores combinarem com a variável candidata."""
    eh_numerica = (
        pd.api.types.is_numeric_dtype(serie_valida)
        and not pd.api.types.is_bool_dtype(serie_valida)
    )

    if variavel == "Data da venda" and parece_data(serie_valida):
        return 30
    if variavel == "Ano do veículo" and eh_numerica:
        if serie_valida.between(1980, 2030).mean() >= 0.8:
            return 25
    if variavel == "Quilometragem" and eh_numerica:
        if (serie_valida >= 0).mean() >= 0.9 and 500 <= serie_valida.median() <= 500000:
            return 20
    if variavel in ["Preço de venda", "Custo de aquisição"] and eh_numerica:
        if (serie_valida > 0).mean() >= 0.9:
            return 20
    if variavel == "Combustível":
        unicos = {normalizar_texto(v) for v in serie_valida.unique()}
        if unicos and len(unicos.intersection(VALORES_COMBUSTIVEL)) / len(unicos) >= 0.5:
            return 25
    if variavel == "Transmissão":
        unicos = {normalizar_texto(v) for v in serie_valida.unique()}
        if unicos and len(unicos.intersection(VALORES_TRANSMISSAO)) / len(unicos) >= 0.5:
            return 25
    return 0


def identificar_coluna(nome_coluna, serie):
    """Analisa uma coluna e devolve (variavel, confianca, motivo, exemplos)."""
    serie_valida = serie.dropna()

    # Distinguir coluna sem dados suficientes de coluna não identificada
    if len(serie_valida) == 0:
        return "Sem dados suficientes", "Baixa", "Coluna vazia.", ""

    exemplos = obter_exemplos(serie_valida)
    nome_norm = normalizar_texto(nome_coluna)

    # Passo 1: Pontuar candidatas com base em correspondência exata ou parcial
    pontuacoes = {}
    for variavel, sinonimos in DICIONARIO_SINONIMOS.items():
        melhor_ponto = 0
        for sin in sinonimos:
            if nome_norm == sin:
                melhor_ponto = max(melhor_ponto, 100)
            elif len(sin) >= 3 and re.search(rf"\b{re.escape(sin)}\b", nome_norm):
                melhor_ponto = max(melhor_ponto, 70)
        if melhor_ponto > 0:
            pontuacoes[variavel] = melhor_ponto

    # Passo 2: Se houve candidatas pelo nome, reforçar com a análise dos valores
    if pontuacoes:
        for variavel in list(pontuacoes.keys()):
            pontuacoes[variavel] += analisar_bonus_valores(variavel, serie_valida)
        origem_motivo = "Nome da coluna + verificação dos valores"
    else:
        # Passo 3: Se o nome não ajudou, tentar descobrir apenas pelos valores
        if parece_data(serie_valida):
            return "Data da venda", "Média", "Padrão de datas detetado nos valores.", exemplos
        unicos = {normalizar_texto(v) for v in serie_valida.unique()}
        if unicos and len(unicos.intersection(VALORES_COMBUSTIVEL)) / len(unicos) >= 0.6:
            return "Combustível", "Média", "Valores típicos de combustível detetados.", exemplos
        if unicos and len(unicos.intersection(VALORES_TRANSMISSAO)) / len(unicos) >= 0.6:
            return "Transmissão", "Média", "Valores típicos de transmissão detetados.", exemplos

        return (
            "Não identificada",
            "Baixa",
            "Sem correspondência no dicionário nem padrão claro nos valores.",
            exemplos,
        )

    # Ordenar candidatas da maior para a menor pontuação
    ordenadas = sorted(pontuacoes.items(), key=lambda par: par[1], reverse=True)
    melhor_var, melhor_score = ordenadas[0]

    # Verificar ambiguidade (duas candidatas com pontuação muito próxima)
    if len(ordenadas) >= 2:
        segunda_var, segunda_score = ordenadas[1]
        if melhor_score - segunda_score <= 15:
            return (
                "Ambígua — confirmar",
                "Baixa",
                f"Pode ser '{melhor_var}' ou '{segunda_var}'. Escolhe manualmente.",
                exemplos,
            )

    if melhor_score >= 95:
        confianca = "Alta"
    elif melhor_score >= 65:
        confianca = "Média"
    else:
        confianca = "Baixa"

    return melhor_var, confianca, origem_motivo, exemplos


def identificar_colunas_df(df):
    """Analisa todas as colunas de um DataFrame e devolve uma tabela de resumo."""
    resultados = []
    for coluna in df.columns:
        variavel, confianca, motivo, exemplos = identificar_coluna(coluna, df[coluna])
        resultados.append({
            "Coluna original": coluna,
            "Variável identificada": variavel,
            "Confiança": confianca,
            "Motivo": motivo,
            "Exemplos": exemplos,
        })

    tabela = pd.DataFrame(resultados)

    # Comparar com variáveis já atribuídas para assinalar repetições
    ignorar = {"Não identificada", "Sem dados suficientes", "Ambígua — confirmar"}
    contagens = tabela["Variável identificada"].value_counts()
    for indice, linha in tabela.iterrows():
        var = linha["Variável identificada"]
        if var not in ignorar and contagens.get(var, 0) > 1:
            tabela.at[indice, "Confiança"] = "Baixa"
            tabela.at[indice, "Motivo"] = (
                f"Atenção: mais de uma coluna aponta para '{var}'. Confirma manualmente."
            )

    return tabela


# Este bloco só corre quando executamos diretamente: python column_detector.py
if __name__ == "__main__":
    df_teste = pd.read_excel("vendas_automoveis_exemplo.xlsx", engine="openpyxl")
    resumo = identificar_colunas_df(df_teste)
    print(resumo[["Coluna original", "Variável identificada", "Confiança", "Exemplos"]].to_string(index=False))