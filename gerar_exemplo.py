import random
from datetime import date, timedelta
import pandas as pd

# Semente fixa: faz com que o resultado aleatório seja sempre o mesmo
random.seed(42)

# Lista de dicionários: cada dicionário representa um modelo de automóvel
catalogo = [
    {"marca": "Toyota", "modelo": "Corolla", "preco_base": 25000, "combustivel": "Híbrido", "caixa": "Automática"},
    {"marca": "Toyota", "modelo": "Yaris", "preco_base": 19000, "combustivel": "Híbrido", "caixa": "Automática"},
    {"marca": "Renault", "modelo": "Clio", "preco_base": 16500, "combustivel": "Gasolina", "caixa": "Manual"},
    {"marca": "Renault", "modelo": "Megane", "preco_base": 21500, "combustivel": "Diesel", "caixa": "Manual"},
    {"marca": "Peugeot", "modelo": "208", "preco_base": 18000, "combustivel": "Gasolina", "caixa": "Manual"},
    {"marca": "Peugeot", "modelo": "3008", "preco_base": 29500, "combustivel": "Diesel", "caixa": "Automática"},
    {"marca": "Volkswagen", "modelo": "Golf", "preco_base": 25500, "combustivel": "Gasolina", "caixa": "Automática"},
    {"marca": "BMW", "modelo": "Série 3", "preco_base": 39000, "combustivel": "Diesel", "caixa": "Automática"},
    {"marca": "Mercedes", "modelo": "Classe A", "preco_base": 34000, "combustivel": "Gasolina", "caixa": "Automática"},
    {"marca": "Tesla", "modelo": "Model 3", "preco_base": 41000, "combustivel": "Elétrico", "caixa": "Automática"},
]

# Lista vazia onde vamos guardar cada venda gerada
registos = []
data_inicial = date(2024, 1, 1)

# Ciclo "for": repete o bloco abaixo 80 vezes
for _ in range(80):
    carro = random.choice(catalogo)

    # Data aleatória nos 540 dias seguintes a 01/01/2024
    dias_depois = random.randint(0, 540)
    data_venda = data_inicial + timedelta(days=dias_depois)

    # Ano de matrícula realista e idade do veículo
    ano_matricula = random.randint(2017, data_venda.year)
    idade = data_venda.year - ano_matricula

    # Quilometragem coerente com a idade do carro
    if idade == 0:
        km = random.randint(500, 8000)
    else:
        km = idade * random.randint(11000, 18000) + random.randint(500, 5000)

    # Preço desce com a idade e varia um pouco aleatoriamente
    fator_idade = max(0.55, 1 - idade * 0.065)
    preco_venda = int(round(carro["preco_base"] * fator_idade * random.uniform(0.92, 1.08), -2))

    # Custo de compra entre 78% e 88% do preço de venda
    custo_compra = int(round(preco_venda * random.uniform(0.78, 0.88), -2))

    # Dicionário com uma venda (nomes de colunas variados, como num Excel real)
    venda = {
        "Marca": carro["marca"],
        "Modelo do veículo": carro["modelo"],
        "Valor negócio": preco_venda,
        "Custo compra": custo_compra,
        "Data negócio": data_venda,
        "KM": km,
        "Tipo combustível": carro["combustivel"],
        "Ano matrícula": ano_matricula,
        "Caixa velocidades": carro["caixa"],
    }
    registos.append(venda)

# Pequenos "defeitos" realistas para testarmos a qualidade dos dados mais à frente
registos[5]["KM"] = None
registos[18]["Custo compra"] = None
registos[12]["Tipo combustível"] = registos[12]["Tipo combustível"].lower()
registos.append(registos[3])  # linha duplicada

# Convertemos a lista de dicionários num DataFrame e guardamos em Excel
df = pd.DataFrame(registos)
nome_ficheiro = "vendas_automoveis_exemplo.xlsx"
df.to_excel(nome_ficheiro, index=False, engine="openpyxl")

print(f"Ficheiro '{nome_ficheiro}' criado com sucesso ({len(df)} vendas)!")