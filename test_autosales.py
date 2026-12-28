from io import BytesIO
import pandas as pd

from analytics import calcular_indicadores, preparar_colunas_calculadas
from column_detector import identificar_colunas_df
from cross_analysis import classificar_variaveis, sugerir_cruzamentos
from data_quality import analisar_qualidade, aplicar_tratamento
from export_excel import gerar_excel_relatorio

print("=== TESTE 1: Ficheiro PT completo + validação matemática ===")
df_pt = pd.read_excel("vendas_automoveis_exemplo.xlsx", engine="openpyxl")
det_pt = identificar_colunas_df(df_pt)
assert (det_pt["Confiança"] == "Alta").all(), "Todas as 9 colunas PT deviam ter confiança Alta!"

mapa_pt = dict(zip(det_pt["Coluna original"], det_pt["Variável identificada"]))
df_pt_map = df_pt.rename(columns=mapa_pt)

rel_pt = analisar_qualidade(df_pt_map)
assert "Valores duplicados" in rel_pt["Problema"].values, "Devia detetar a linha duplicada!"
assert "Categorias inconsistentes" in rel_pt["Problema"].values, "Devia detetar grafia diferente!"

df_pt_limpo, _ = aplicar_tratamento(df_pt_map, remover_duplicados=True, padronizar_categorias=True)
assert len(df_pt_limpo) == 80, f"Esperava 80 linhas após remover duplicado, obtive {len(df_pt_limpo)}"

df_pt_calc = preparar_colunas_calculadas(df_pt_limpo)
kpis_pt, mensal_pt = calcular_indicadores(df_pt_calc)

# Validar fórmulas matematicamente
assert abs(kpis_pt["faturacao_total"] - df_pt_calc["Preço de venda"].sum()) < 0.01
linhas_validas = df_pt_calc.dropna(subset=["Preço de venda", "Custo de aquisição"])
lucro_esperado = (linhas_validas["Preço de venda"] - linhas_validas["Custo de aquisição"]).sum()
assert abs(kpis_pt["lucro_total"] - lucro_esperado) < 0.01
print("OK! Cálculos matemáticos e deteção PT corretos.")

print("=== TESTE 2: Ficheiro EN sem custo + coluna extra ===")
df_en = pd.DataFrame({
    "Brand": ["Audi", "BMW", "Toyota", "Audi"],
    "Car Model": ["A3", "X1", "Yaris", "A4"],
    "Selling Price": [28000, 35000, 19500, 32000],
    "Sale Date": ["2024-03-10", "2024-04-12", "2024-05-01", "2024-06-20"],
    "Mileage": [42000, 30000, 15000, 51000],
    "Fuel Type": ["Diesel", "Gasolina", "Híbrido", "Diesel"],
    "Gearbox": ["Automática", "Automática", "Automática", "Manual"],
    "Salesperson": ["Ana", "Bruno", "Ana", "Carla"],
})
df_en.to_csv("vendas_ingles_teste.csv", index=False, sep=";")

det_en = identificar_colunas_df(df_en)
mapa_en = dict(zip(det_en["Coluna original"], det_en["Variável identificada"]))
assert mapa_en["Brand"] == "Marca"
assert mapa_en["Selling Price"] == "Preço de venda"
assert mapa_en["Mileage"] == "Quilometragem"
assert mapa_en["Gearbox"] == "Transmissão"
assert mapa_en["Salesperson"] == "Não identificada"

df_en_map = df_en.rename(columns={k: v for k, v in mapa_en.items() if v != "Não identificada"})
df_en_calc = preparar_colunas_calculadas(df_en_map)
kpis_en, _ = calcular_indicadores(df_en_calc)
assert "lucro_total" not in kpis_en, "Não deve calcular lucro sem custo!"
assert "margem_media" not in kpis_en, "Não deve calcular margem sem custo!"

tipos_en = classificar_variaveis(df_en_calc)
titulos_sug = [s["titulo"] for s in sugerir_cruzamentos(df_en_calc, tipos_en)]
assert "Marca × Lucro" not in titulos_sug, "Não deve sugerir Marca × Lucro sem custo!"
print("OK! Ficheiro EN reconhecido e sem lucro inventado.")

print("=== TESTE 3: Dados sujos (texto em preço, negativo, data inválida, vazia) ===")
df_sujo = pd.DataFrame({
    "Preço de venda": ["22.500,50 €", "18000", "20 000 €", "20 000 €"],
    "Quilometragem": [50000, -100, 30000, 30000],
    "Data da venda": ["10/05/2024", "data_errada", "15/06/2024", "15/06/2024"],
    "Coluna vazia": [None, None, None, None],
})
rel_sujo = analisar_qualidade(df_sujo)
problemas = set(rel_sujo["Problema"].values)
assert "Números como texto / formato misto" in problemas
assert "Valores negativos inválidos" in problemas
assert "Datas inválidas" in problemas
assert "Coluna sem informação útil" in problemas
assert "Valores duplicados" in problemas

df_sujo_limpo, acoes = aplicar_tratamento(
    df_sujo,
    remover_duplicados=True,
    converter_numeros=True,
    converter_datas=True,
    remover_negativos=True,
)
assert abs(df_sujo_limpo["Preço de venda"].iloc[0] - 22500.50) < 0.01
assert pd.isna(df_sujo_limpo["Quilometragem"].iloc[1])
assert len(df_sujo_limpo) == 3
print("OK! Qualidade e limpeza explícita validadas.")

print("=== TESTE 4: Proteção contra divisão por zero ===")
df_zero = pd.DataFrame({
    "Preço de venda": [0, 20000],
    "Custo de aquisição": [0, 15000],
})
df_zero_calc = preparar_colunas_calculadas(df_zero)
kpis_zero, _ = calcular_indicadores(df_zero_calc)
assert pd.isna(df_zero_calc.loc[0, "Margem (%)"]), "Preço zero deve resultar em margem vazia!"
assert abs(kpis_zero["margem_media"] - 25.0) < 0.01
print("OK! Divisão por zero tratada com segurança.")

print("=== TESTE 5: Exportação Excel em memória ===")
excel_bytes, folhas = gerar_excel_relatorio(
    df_pt, df_pt_limpo, df_pt_calc, kpis_pt, tabela_mensal=mensal_pt
)
assert len(excel_bytes) > 0
assert "Indicadores" in folhas and "Dados originais" in folhas
wb = pd.ExcelFile(BytesIO(excel_bytes))
assert len(wb.sheet_names) == len(folhas)
print(f"OK! Excel gerado em memória com {len(folhas)} folhas: {', '.join(folhas)}")

print("\nTODOS OS TESTES PASSARAM COM SUCESSO!")