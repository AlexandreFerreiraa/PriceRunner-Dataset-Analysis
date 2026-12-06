import os
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from components.data_loader import load_table, load_json, load_category_colors, apply_editorial_plotly
from components.ui_blocks import (
    page_hero, section_header, how_to_read_card, insight_callout,
    methodology_expander, chapter_footer, fmt_int, fmt_pct, fmt_num
)

galaxy = load_table("galaxy_umap")
stress = load_table("stress_map")
offers = load_table("offers_enriched")
meta = load_json("simulator_meta")
colors = load_category_colors()

page_hero(
    kicker="Semântica",
    title="Análise Semântica",
    subtitle=(
        "Projetamos <b>todos os 35.311 títulos</b> através da rede neural multilíngue <code>MiniLM-L12</code> e do <b>UMAP</b>, "
        "aprofundando a análise semântica do banco de dados."
    )
)

# ==============================================================================
# SEÇÃO 1: A GALÁXIA SEMÂNTICA DOS 35.311 PRODUTOS
# ==============================================================================
section_header(
    headline="Constelação Semântica",
    why="Os embeddings neurais olham apenas para o texto do anúncio. Onde as nuvens se tocam, a própria linguagem humana do e-commerce gera ambiguidade.",
    interaction="Explore o Mapa Estelar interativo (DataMapPlot) na Aba 1 ou use a busca luminosa e recortes de fronteira na Aba 2."
)

tab_dmp, tab_gl = st.tabs([
    "🌌 Mapa Estelar WebGL Completo (DataMapPlot)",
    "🔭 Explorador de Fronteiras & Busca Luminosa (Plotly WebGL)"
])

with tab_dmp:
    dmp_path = "data/processed/galaxy_datamap.html"
    if os.path.exists(dmp_path):
        st.caption("Dica: use o scroll para dar zoom profundo nas constelações, arraste para navegar e digite palavras (ex.: 'bosch', 'iphone', 'spacegrau', 'frost') na barra de busca integrada.")
        with open(dmp_path, "r", encoding="utf-8") as f:
            dmp_html = f.read()
        components.html(dmp_html, height=680, scrolling=False)
    else:
        st.info("O arquivo DataMapPlot não foi encontrado; utilize o Explorador WebGL na aba ao lado.")

with tab_gl:
    gc1, gc2 = st.columns([1.3, 1.7])
    with gc1:
        preset_view = st.selectbox(
            "Recorte estratégico do universo:",
            [
                "Universo Completo (10 categorias — 35.311 pontos)",
                "Zona de Fronteira: Fridges × Freezers × Fridge Freezers",
                "Eletrônicos: Mobile Phones × TVs × Digital Cameras × CPUs",
                "Lavanderia & Cozinha: Washing Machines × Dishwashers × Microwaves"
            ]
        )
    with gc2:
        termo_luz = st.text_input(
            "Busca Luminosa (acende em dourado todos os títulos contendo o termo):",
            placeholder="Ex.: spacegrau, unlocked, 4k, frost free, bosch, canon..."
        ).strip()

    if preset_view.startswith("Zona de Fronteira"):
        g_view = galaxy[galaxy["category_label"].isin(["Fridges", "Freezers", "Fridge Freezers"])].copy()
    elif preset_view.startswith("Eletrônicos"):
        g_view = galaxy[galaxy["category_label"].isin(["Mobile Phones", "TVs", "Digital Cameras", "CPUs"])].copy()
    elif preset_view.startswith("Lavanderia"):
        g_view = galaxy[galaxy["category_label"].isin(["Washing Machines", "Dishwashers", "Microwaves"])].copy()
    else:
        g_view = galaxy

    fig_gl = go.Figure()

    if termo_luz:
        mask_hit = g_view["product_title"].str.contains(termo_luz, case=False, na=False)
        bg_pts = g_view[~mask_hit]
        hit_pts = g_view[mask_hit]

        fig_gl.add_trace(go.Scattergl(
            x=bg_pts["umap_x"], y=bg_pts["umap_y"],
            mode="markers", name="Demais ofertas",
            marker=dict(size=3, color="#334155", opacity=0.25),
            hoverinfo="skip"
        ))
        fig_gl.add_trace(go.Scattergl(
            x=hit_pts["umap_x"], y=hit_pts["umap_y"],
            mode="markers", name=f"Contém '{termo_luz}' ({len(hit_pts):,})",
            marker=dict(size=6, color="#FACC15", opacity=0.95, line=dict(width=0.5, color="#FEF08A")),
            customdata=np.stack([hit_pts["category_label"], hit_pts["product_title"], hit_pts["cluster_label"]], axis=-1),
            hovertemplate="<b>[%{customdata[0]}]</b><br>%{customdata[1]}<br><i>Cluster: %{customdata[2]}</i><extra></extra>"
        ))
        st.caption(f"Busca luminosa encontrou **{fmt_int(len(hit_pts))}** ofertas contendo `{termo_luz}` neste recorte.")
    else:
        for cat in meta["categories_ordered"]:
            sub = g_view[g_view["category_label"] == cat]
            if len(sub) == 0:
                continue
            fig_gl.add_trace(go.Scattergl(
                x=sub["umap_x"], y=sub["umap_y"],
                mode="markers", name=cat,
                marker=dict(size=3.2, color=colors.get(cat, "#38BDF8"), opacity=0.72),
                customdata=np.stack([sub["product_title"], sub["cluster_label"], sub["merchant_id"]], axis=-1),
                hovertemplate=f"<b>[{cat}]</b><br>%{{customdata[0]}}<br><i>Cluster: %{{customdata[1]}} • Lojista #%{{customdata[2]}}</i><extra></extra>"
            ))

    apply_editorial_plotly(fig_gl, height=560, showlegend=True, margin=dict(l=10, r=10, t=20, b=10))
    fig_gl.update_xaxes(visible=False)
    fig_gl.update_yaxes(visible=False)
    fig_gl.update_layout(plot_bgcolor="#050811", legend=dict(itemsizing="constant"))
    st.plotly_chart(fig_gl, use_container_width=True)

# ==============================================================================
# SEÇÃO 2: MAPA DE ESTRESSE DE ENTITY RESOLUTION (CAMALEÕES VS GÊMEOS)
# ==============================================================================
stress_multi = stress[stress["n_ofertas"] >= 2].copy()
n_cross_twins = int(stress["cross_category_twin"].sum())
n_camaleoes = int((stress_multi["zona_estresse"] == "Cluster Camaleão (Risco Falso Negativo)").sum())
n_critica = int((stress_multi["zona_estresse"] == "Zona Crítica Dupla").sum())

section_header(
    headline=f"Mapa de Estresse",
    why="Este gráfico explica por que modelos de Product Matching erram na vida real: alta dispersão interna faz a IA separar o mesmo produto (Falso Negativo); alta similaridade com outro cluster faz a IA fundir produtos distintos (Falso Positivo).",
    interaction="Filtre por categoria, passe o mouse nos pontos extremos e leia as definições de risco logo abaixo do gráfico."
)

cat_st_sel = st.selectbox(
    "Filtrar Mapa de Estresse por categoria:",
    ["Todas as categorias"] + meta["categories_ordered"],
    key="stress_cat_sel"
)
st_view = stress_multi if cat_st_sel == "Todas as categorias" else stress_multi[stress_multi["category_label"] == cat_st_sel]

STRESS_COLORS = {
    "Zona Segura": "#38BDF8",
    "Cluster Camaleão (Risco Falso Negativo)": "#FACC15",
    "Gêmeo Confundível (Risco Falso Positivo)": "#C084FC",
    "Zona Crítica Dupla": "#FB7185"
}

fig_st = px.scatter(
    st_view,
    x="intra_dispersion",
    y="nn_similarity",
    color="zona_estresse",
    color_discrete_map=STRESS_COLORS,
    size="n_ofertas",
    size_max=18,
    opacity=0.72,
    hover_name="cluster_label",
    custom_data=["category_label", "n_ofertas", "nn_cluster_label", "nn_category_label"]
)
fig_st.add_vline(x=meta["disp_threshold_q75"], line_dash="dot", line_color="#64748B")
fig_st.add_hline(y=meta["sim_threshold_q75"], line_dash="dot", line_color="#64748B")

fig_st.update_traces(
    hovertemplate=(
        "<b>%{hovertext}</b> (%{customdata[0]})<br>"
        "Dispersão interna (Camaleão): %{x:.3f}<br>"
        "Similaridade c/ gêmeo mais próximo: %{y:.1%}<br>"
        "Gêmeo mais próximo: <b>%{customdata[2]}</b> (%{customdata[3]})<br>"
        "Ofertas neste cluster: %{customdata[1]}<extra></extra>"
    )
)
apply_editorial_plotly(fig_st, height=520, showlegend=True, margin=dict(l=15, r=15, t=15, b=25))
fig_st.update_xaxes(title="Dispersão Semântica Intra-Cluster → (Risco de Falso Negativo)")
fig_st.update_yaxes(title="Similaridade c/ Outro Cluster Mais Próximo ↑ (Risco de Falso Positivo)", tickformat=".0%")

# Gráfico ocupando toda a largura da página
st.plotly_chart(fig_st, use_container_width=True)

# Descrição renderizada abaixo do gráfico ocupando toda a largura
how_to_read_card("Descrição", [
    "<b>Alto-Direita (Rosa — Zona Crítica Dupla):</b> o produto é escrito de mil jeitos diferentes <b>e</b> ainda tem um gêmeo quase idêntico colado nele. Pesadelo máximo para IA.",
    "<b>Baixo-Direita (Amarelo — Camaleões):</b> anúncios muito heterogêneos para o mesmo produto (risco de separar o que deveria estar junto).",
    "<b>Alto-Esquerda (Roxo — Gêmeos Confundíveis):</b> dois produtos distintos (ex.: 64GB vs 256GB) com nomes quase iguais (risco de fusão errada).",
    "<b>Linhas pontilhadas:</b> percentil 75 de cada risco representados pelos limiares estatísticos da base."
])

methodology_expander(
    "Embeddings Neurais, UMAP e Métricas de Estresse",
    """
    * **Representação Semântica:** todos os 35.311 títulos foram codificados com `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (384 dimensões normalizadas em norma $L_2$).
    * **Dispersão Intra-Cluster:** média de $(1 - \cos(v_i, \mu_c))$ para todos os anúncios $v_i$ pertencentes ao cluster $c$ de centróide $\mu_c$.
    * **Similaridade do Gêmeo Mais Próximo:** maior similaridade de cosseno $\cos(\mu_c, \mu_{c'})$ entre o centróide do cluster $c$ e qualquer outro cluster distinto $c' \neq c$.
    """,
    formula_latex=r"\text{Disp}(c) = 1 - \frac{1}{|c|}\sum_{i \in c} v_i \cdot \mu_c \qquad | \qquad \text{TwinSim}(c) = \max_{c' \neq c} (\mu_c \cdot \mu_{c'})"
)

chapter_footer(
    takeaway=(
        "A Galáxia Semântica mostra que modelos neurais separam bem a maior parte do varejo, mas esbarram em fronteiras reais "
        "(refrigeração e variações numéricas de modelo). Encerramos aqui nossa jornada analítica de ponta a ponta sobre o ecossistema PriceRunner."
    ),
    next_label="Voltar ao Início",
    next_page_path="pages/00_visao_geral.py"
)