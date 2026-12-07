# 🛰️ PriceRunner Dataset Analysis: Estatística Aplicada a Negócios

> **🌐 Acesso Direto à Aplicação Web (Streamlit Cloud):** [Clique aqui para acessar o app ao vivo](https://pricerunner-dataset-analysis-u7sjmxzg4wtgbzztl9skhw.streamlit.app/?utm_source=chatgpt.com)



Uma aplicação analítica de Data Science e MLOps desenvolvida em Streamlit para explorar um dataset tabular enxuto de e-commerce por meio de ferramentas de **Data Visualization** e **Análise Exploratória de Dados (EDA) de última geração**, entregando um produto dinâmico, interativo e autônomo.

---

## 🎯 Objetivo do Projeto

O objetivo central deste projeto foi provar que uma base tabular aparentemente simples — composta por **7 colunas** e sem variáveis clássicas de negócio (como preço ou data) — esconde estruturas profundas de mercado quando investigada sob múltiplas lentes analíticas.

O projeto foi concebido com dois propósitos complementares:
1. **Extrair inteligência estratégica a partir de dados mínimos:** revelar concentração de mercado, impérios de marca, tribos de varejistas, redes de clonagem de anúncios e assimetrias competitivas.
2. **Explorar o estado da arte em DataViz e EDA Interativa:** ir além de gráficos estáticos, construindo uma plataforma web editorial dinâmica capaz de se explicar sozinha — unindo rigor analítico e UX de alto padrão.

---

## 📦 O Conjunto de Dados

* **Fonte:** L. Akritidis, *"Product Classification and Clustering"*, UCI Machine Learning Repository (2020) — DOI: `10.24432/C5M91Z`.
* **Escala:** **35.311 ofertas reais**, **13.233 produtos canônicos**, **306 lojistas** e **10 categorias** de eletrônicos e linha branca do PriceRunner (UK).
* **Colunas originais:** `Product ID`, `Product Title`, `Merchant ID`, `Cluster ID`, `Cluster Label`, `Category ID` e `Category Label`.

---

## 🎨 Explorando Ferramentas Modernas de DataViz & EDA

Cada pergunta de negócio foi pareada com uma técnica visual desenhada especificamente para a geometria dos dados:
* **WebGL de Alta Densidade (`Plotly Scattergl` & `DataMapPlot`):** projeção estelar de todos os 35.311 títulos com busca luminosa interativa.
* **Redes Interativas com Física (`PyVis` / Vis.js):** grafos de rivalidade entre lojistas com simulação física de molas (arraste e solte vértices dinamicamente).
* **Componentes Forenses Customizados:** anatomista sintático *inline* e comparador estilo *GitHub Diff* para auditoria de anúncios clonados.
* **Gráficos Modernos e Alternativos:** UpSet Plots, Sunburst/Treemap com *drill-down*, Diagramas de Sankey em 3 camadas e Curvas de Lorenz com Índice de Gini.
* **UX Autônoma (*Progressive Disclosure*):** layout editorial em tema escuro, glossário interativo em modal (`@st.dialog`) e leitura assistida em camadas.

---

## 🗺️ Estrutura da Aplicação (Multipage Streamlit)

| Capítulo / Seção | Foco Analítico | Destaques Visuais |
| :--- | :--- | :--- |
| **PriceRunner Dataset** | Saúde do catálogo e auditoria de gabarito | KPIs interativos, panorama das 10 categorias e detector de colisões. |
| **Análise de Marketplace** | Concentração e *Brand Equity* | Sunburst, Curva de Lorenz + Gini e Sankey de capilaridade. |
| **Análise Setorial** | *Market Basket Analysis* de lojistas | Heatmap de Lift, UpSet Plot de tribos e ranking de pontes (*Betweenness*). |
| **Análise Textual de Vendas** | Maturidade linguística e qualidade | Barras divergentes e Anatomista de Títulos colorido. |
| **Análise de Clones** | Redes sindicadas e estilometria de ERP | Grafo de ilhas de clonagem e comparador *GitHub Diff*. |
| **Grafo Lojistas** | Rivalidade em rede e assimetria | Grafo interativo com física (PyVis) e Radar *Davi vs. Golias*. |
| **Análise Semântica** | Espaço semântico neural e falhas | Mapa estelar WebGL com busca luminosa e diagnóstico de estresse. |

---

## 🛠️ Stack Tecnológico

* **Aplicação Web:** `Streamlit`, HTML5/CSS3.
* **Visualização:** `Plotly`, `PyVis` (Vis.js), `DataMapPlot`.
* **NLP & ML:** `Sentence-Transformers` (`paraphrase-multilingual-MiniLM-L12-v2`), `PyTorch`, `UMAP-learn`, `scikit-learn`.
* **Grafos & Dados:** `NetworkX`, `Pandas`, `NumPy`, `PyArrow` (`.parquet`), `RapidFuzz`.

---

## 🏗️ Estrutura do Repositório

```text
pricerunner-dataset-analysis/
├── .streamlit/
│   └── config.toml                 # Tema escuro editorial
├── data/
│   ├── raw/
│   │   └── pricerunner_aggregate.csv
│   └── processed/                  # Artefatos otimizados (.parquet, .npy, .json)
├── pipeline/
│   ├── 01_build_core_tables.py     # Limpeza, marcas, sintaxe e Gini
│   ├── 02_build_forensics_net.py   # Clones, diff, Louvain e Lift
│   └── 03_build_nlp_galaxy.py      # Embeddings MiniLM, UMAP e estresse
├── components/
│   ├── data_loader.py              # Cache de dados e padronização Plotly
│   ├── ui_blocks.py                # Gramática visual e blocos de UI
│   ├── syntax_highlighter.py       # Renderizador sintático e GitHub Diff
│   └── glossary.py                 # Modal de glossário técnico
├── pages/
│   ├── 00_visao_geral.py
│   ├── 01_hierarquia_marcas.py
│   ├── 02_geografia_tribos.py
│   ├── 03_raio_x_sintatico.py
│   ├── 04_forense_clones.py
│   ├── 05_teia_3d_radar.py
│   ├── 06_galaxia_estresse.py
│   └── 07_laboratorio_simulador.py
├── app.py                          # Entrypoint multipage (st.navigation)
├── requirements.txt
├── runtime.txt
└── README.md
```

---

## 💻 Instruções de Instalação e Execução Local

1. **Clone o repositório:**
   ```bash
   git clone https://github.com/AlexandreFerreiraa/PriceRunner-Dataset-Analysis.git
   cd PriceRunner-Dataset-Analysis
   ```

2. **Crie e ative um ambiente virtual:**
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS/Linux:
   source .venv/bin/activate
   ```

3. **Instale as dependências:**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. **Execute a aplicação Streamlit:**
   ```bash
   streamlit run app.py
   ```
