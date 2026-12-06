import streamlit as st

GLOSSARY_TERMS = [
    ("Cluster ID vs. Cluster Label",
     "O <b>Cluster ID</b> é o identificador numérico único do produto no PriceRunner. O <b>Cluster Label</b> é o nome oficial em texto. Quando dois Cluster IDs diferentes dividem o mesmo Cluster Label, há uma <i>colisão de rótulo</i>."),
    ("Índice de Gini & Curva de Lorenz",
     "Mede a desigualdade de distribuição das ofertas dentro de uma categoria (0 = todas as ofertas distribuídas igualmente; próximo de 1 = poucos produtos 'blockbusters' concentram quase todas as ofertas)."),
    ("Entropia de Shannon (Perfil do Lojista)",
     "Mede a diversificação de categorias de um lojista. Valor <b>0</b> indica um hiperespecialista que atua em apenas 1 categoria; valores acima de <b>2,2</b> indicam mega-varejistas generalistas."),
    ("Lift (Cesta de Categorias)",
     "Mede o quanto duas categorias aparecem juntas nos mesmos lojistas além do esperado ao acaso. <b>Lift > 1</b> indica afinidade estratégica (ex.: linha branca); <b>Lift < 1</b> indica mundos separados."),
    ("Similaridade Jaro-Winkler (JW)",
     "Métrica lexical entre 0% e 100% que compara o título anunciado pelo lojista com o nome oficial do cluster, dando peso extra à concordância no início do texto (geralmente marca e modelo)."),
    ("Taxa de Clonagem Textual",
     "Proporção de produtos em comum nos quais dois lojistas distintos publicam títulos idênticos ou quase idênticos (similaridade ≥ 95%), indicando possível feed sindicado, dropshipping ou grupo econômico comum."),
    ("Contenção Direcional — C(A → B)",
     "Fração do catálogo do lojista B que também é vendida pelo lojista A. Ao contrário do Jaccard (simétrico), revela assimetrias reais de poder competitivo (<i>Davi vs. Golias</i>)."),
    ("Embeddings Neurais + UMAP",
     "Transformação dos 35.311 títulos em vetores semânticos densos via rede neural multilíngue (MiniLM-L12) projetados em 2D pelo UMAP — aproximando textos com o mesmo significado mesmo em idiomas diferentes."),
    ("Mapa de Estresse (Camaleão vs. Gêmeo)",
     "<b>Cluster Camaleão</b>: alta dispersão interna (títulos muito diferentes para o mesmo produto → risco de Falso Negativo). <b>Gêmeo Confundível</b>: cluster distinto extremamente próximo no espaço semântico (→ risco de Falso Positivo).")
]

@st.dialog("📖 Glossário Técnico & Guia de Métricas", width="large")
def show_glossary_modal():
    st.caption("Consulte rapidamente qualquer métrica usada nesta investigação sem sair da página atual.")
    busca = st.text_input("Filtrar termo:", placeholder="Ex.: Gini, Entropia, Lift, Gêmeo...")
    for termo, desc in GLOSSARY_TERMS:
        if not busca or busca.lower() in termo.lower() or busca.lower() in desc.lower():
            st.markdown(
                f'<div style="background:#111827;border:1px solid #1F2937;border-left:3px solid #38BDF8;'
                f'border-radius:8px;padding:10px 12px;margin-bottom:8px;">'
                f'<div style="font-weight:700;color:#F8FAFC;font-size:0.92rem;">{termo}</div>'
                f'<div style="color:#CBD5E1;font-size:0.84rem;margin-top:3px;line-height:1.5;">{desc}</div>'
                f'</div>',
                unsafe_allow_html=True
            )

def render_sidebar_utilities():
    with st.sidebar:
        st.markdown("---")
        st.markdown("**Ferramentas de Leitura**")
        if st.button("📖 Abrir Glossário de Métricas", use_container_width=True):
            show_glossary_modal()
        st.markdown(
            """
            <div style="font-size:0.75rem;color:#94A3B8;line-height:1.5;margin-top:0.8rem;
                        background:#0F172A;border:1px solid #1E293B;border-radius:8px;padding:10px;">
            <b>Fonte dos Dados</b><br>
            L. Akritidis (2020) — <i>Product Classification and Clustering</i> (PriceRunner / UCI ML Repository).<br><br>
            <b>Motor Analítico</b><br>
            35.311 ofertas • 13.233 clusters • 306 lojistas • 10 categorias • Embeddings MiniLM-L12.
            </div>
            """,
            unsafe_allow_html=True
        )