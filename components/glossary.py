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
        st.markdown(
            """
            <a href="https://github.com/AlexandreFerreiraa/PriceRunner-Dataset-Analysis" target="_blank" style="display: flex; align-items: center; justify-content: center; gap: 8px; width: 100%; background-color: #161B22; color: #F0F6FC; border: 1px solid #30363D; padding: 0.5rem 1rem; border-radius: 0.375rem; font-weight: 500; font-size: 0.875rem; text-decoration: none; margin-bottom: 0.75rem; box-shadow: 0 1px 3px rgba(0,0,0,0.12); transition: all 0.2s ease;">
                <svg height="18" width="18" viewBox="0 0 16 16" version="1.1" aria-hidden="true" fill="currentColor">
                    <path d="M8 0c4.42 0 8 3.58 8 8a8.013 8.013 0 0 1-5.45 7.59c-.4.08-.55-.17-.55-.38 0-.27.01-1.13.01-2.2 0-.75-.25-1.23-.54-1.48 1.78-.2 3.65-.88 3.65-3.95 0-.88-.31-1.59-.82-2.15.08-.2.36-1.02-.08-2.12 0 0-.67-.22-2.2.82-.64-.18-1.32-.27-2-.27-.68 0-1.36.09-2 .27-1.53-1.03-2.2-.82-2.2-.82-.44 1.1-.16 1.92-.08 2.12-.51.56-.82 1.28-.82 2.15 0 3.06 1.86 3.75 3.64 3.95-.23.2-.44.55-.51 1.07-.46.21-1.61.55-2.33-.66-.15-.24-.6-.83-1.23-.82-.67.01-.27.38.01.53.34.19.73.9.82 1.13.16.45.68 1.31 2.69.94 0 .67.01 1.3.01 1.49 0 .21-.15.45-.55.38A7.995 7.995 0 0 1 0 8c0-4.42 3.58-8 8-8Z"></path>
                </svg>
                Repositório GitHub
            </a>
            """,
            unsafe_allow_html=True
        )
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