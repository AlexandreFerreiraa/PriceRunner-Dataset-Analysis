# 🛰️ Anatomia Forense do E-Commerce: Inteligência Competitiva e Descoberta de Catálogo no PriceRunner

Uma aplicação analítica de MLOps e Data Science desenvolvida em Streamlit para auditoria profunda de catálogos de e-commerce, detecção de clones de ofertas, análise sintática de especificações técnicas e mapeamento espacial de embeddings de produtos.

## 🚀 Sobre o Projeto
O projeto **Anatomia Forense do E-Commerce** analisa o dataset do agregador PriceRunner, aplicando técnicas avançadas de Processamento de Linguagem Natural (NLP), Embeddings com `sentence-transformers`, Redução de Dimensionalidade com UMAP, Redes Complexas (NetworkX) e visualizações interativas em Streamlit e Gravis.

## 🛠️ Estrutura do Repositório
- `app.py`: Entrypoint principal da aplicação Streamlit.
- `pages/`: Módulos de páginas multipage do Streamlit (Visão Geral, Hierarquia de Marcas, Geografia de Tribos, Raio-X Sintático, Forense de Clones, Teia 3D Radar e Galáxia de Estresse).
- `components/`: Módulos utilitários (carregamento de dados, blocos de UI, glossário, syntax highlighter).
- `pipeline/`: Scripts de engenharia de dados (01_build_core_tables, 02_build_forensics_net, 03_build_nlp_galaxy).
- `data/processed/`: Tabelas parquet e arquivos de dados processados.
- `data/raw/`: Dados brutos (`pricerunner_aggregate.csv`).

## 💻 Instruções de Execução Local

1. **Clone o repositório:**
   ```bash
   git clone https://github.com/SEU_USUARIO/SEU_REPOSITORIO.git
   cd SEU_REPOSITORIO
   ```

2. **Crie e ative um ambiente virtual:**
   ```bash
   python -m venv .venv
   # No Windows:
   .venv\Scripts\activate
   # No macOS/Linux:
   source .venv/bin/activate
   ```

3. **Instale as dependências:**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. **Execute o pipeline de dados (caso necessário reconstruir os arquivos processados):**
   ```bash
   python pipeline/01_build_core_tables.py
   python pipeline/02_build_forensics_net.py
   python pipeline/03_build_nlp_galaxy.py
   ```

5. **Inicie a aplicação Streamlit:**
   ```bash
   streamlit run app.py
   ```
