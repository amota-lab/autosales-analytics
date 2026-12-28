#  AutoSales Analytics
https://autosales-analytics-7aq6qbzjvcsoyxtvzn2ojj.streamlit.app/

Aplicação web interativa em Python para análise empresarial de vendas de automóveis, desenvolvida com **Pandas**, **Streamlit**, **Plotly** e **OpenPyXL**.

##  Funcionalidades

- **Carregamento flexível** de ficheiros Excel (`.xlsx`) e CSV (`.csv`, detetando `,` ou `;`).
- **Identificação automática de colunas** em português e inglês (normalização de nomes, dicionário de sinónimos, análise de valores, nível de confiança e deteção de ambiguidades) com confirmação/correção manual.
- **Auditoria de qualidade dos dados** (vazios, duplicados, categorias inconsistentes, números como texto, negativos inválidos, datas inválidas, outliers IQR e colunas sem informação útil) — sem alterações silenciosas.
- **Indicadores empresariais dinâmicos** (faturação, preço médio/máx./mín., lucro e margem apenas quando há custo, quilometragem média, idade média e evolução mensal).
- **Análise e cruzamento dinâmico** com sugestões automáticas, modo manual, correlação de Pearson (com aviso de correlação ≠ causalidade) e tabelas cruzadas.
- **Gráficos interativos** com Plotly (barras, circular, linhas, dispersão e histograma).
- **Filtros dinâmicos** na barra lateral (Marca, Modelo dependente, Combustível, Ano, Período, Preço e Quilometragem).
- **Exportação para Excel** (`.xlsx`) em memória, com múltiplas folhas organizadas.

##  Estrutura do Projeto

- `app.py` — interface principal Streamlit e pipeline de dados
- `column_detector.py` — deteção automática de variáveis PT/EN
- `data_quality.py` — análise de qualidade e limpeza autorizada
- `analytics.py` — cálculo de indicadores e evolução mensal
- `cross_analysis.py` — classificação de variáveis e cruzamentos dinâmicos
- `charts.py` — gráficos interativos Plotly
- `export_excel.py` — exportação multi-folha para Excel
- `gerar_exemplo.py` — gerador de ficheiro Excel fictício de teste
- `test_autosales.py` — testes automáticos e validação matemática

##  Executar localmente

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python gerar_exemplo.py
streamlit run app.py
```

Para correr os testes automáticos:

```powershell
python test_autosales.py
```

##  Privacidade e Segurança

- Aceita apenas `.xlsx` e `.csv` (não aceita macros `.xlsm`).
- Os ficheiros são processados em memória e não ficam guardados.
- **Nota para versão online:** quando alojada na cloud, os ficheiros carregados são processados no servidor de alojamento — não carregues dados confidenciais sem autorização.
