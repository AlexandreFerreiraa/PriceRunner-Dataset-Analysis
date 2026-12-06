import streamlit as st
from components.ui_blocks import inject_global_css
from components.glossary import render_sidebar_utilities

st.set_page_config(
    page_title="Análise Banco de dados PriceRunner",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded"
)

inject_global_css()

pages = {
    "Início": [
        st.Page("pages/00_visao_geral.py", title="PriceRunner Dataset", icon="🛰️", default=True),
    ],
    "Mercado & Estrutura": [
        st.Page("pages/01_hierarquia_marcas.py", title="Análise de Marketplace", icon="🏛️"),
        st.Page("pages/02_geografia_tribos.py", title="Análise Setorial", icon="🧭"),
    ],
    "Avaliação Qualitativa": [
        st.Page("pages/03_raio_x_sintatico.py", title="Análise Textual de Vendas", icon="🔬"),
        st.Page("pages/04_forense_clones.py", title="Análise de Clones", icon="🧬"),
    ],
    "Rivalidade": [
        st.Page("pages/05_teia_3d_radar.py", title="Grafo Lojistas", icon="🕸️"),
    ],
    "Semântica": [
        st.Page("pages/06_galaxia_estresse.py", title="Análise Semântica", icon="🌌"),
    ],
}

pg = st.navigation(pages)
render_sidebar_utilities()
pg.run()