import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from components.data_loader import load_table, load_category_colors, apply_editorial_plotly
from components.ui_blocks import (
    page_hero, section_header, how_to_read_card, insight_callout,
    methodology_expander, chapter_footer, fmt_int, fmt_pct, fmt_num
)

offers = load_table("offers_enriched")
clusters = load_table("clusters_enriched")
merchants = load_table("merchants_dna")
brands = load_table("brands_summary")
lorenz = load_table("lorenz_curves")
gini_df = load_table("category_gini")
colors = load_category_colors()

page_hero(
    kicker="Mercado & Estrutura",
    title="Análise de Marketplace",
    subtitle=("Analisamos a distribuição de categorias dos produtos no e-commerce e seus principais modelos, obtemos uma medida da acumulação dessas categorias via curva de Lorentz e finalizamos com um mapeamento geral de marcas, categorias e perfil de logista"
    )
)

# ==============================================================================
# SEÇÃO 1: MERGULHO HIERÁRQUICO (SUNBURST / TREEMAP)
# ==============================================================================
section_header(
    headline="Produtos mais disputados",
    why="Entender o peso relativo de cada categoria e identificar instantaneamente quais modelos físicos dominam o volume de anúncios.",
    interaction="Alterne entre Sunburst e Treemap; clique em qualquer categoria para dar zoom (clique no centro/topo para voltar)."
)

ctrl1, ctrl2, ctrl3 = st.columns([1.2, 1.3, 1.5])
with ctrl1:
    chart_mode = st.radio("Formato visual:", ["Sunburst (Radial)", "Treemap (Proporcional)"], horizontal=True)
with ctrl2:
    top_n_cat = st.slider("Top produtos por categoria:", min_value=5, max_value=20, value=10, step=1)
with ctrl3:
    include_tail = st.checkbox(
        "Incluir fatia agregada da Cauda Longa",
        value=False,
        help="Adiciona um bloco representando todos os demais produtos fora do Top N para evidenciar o peso da cauda longa."
    )

top_rows = []
for cat, grp in clusters.groupby("category_label"):
    g_sorted = grp.sort_values("n_ofertas", ascending=False)
    top_part = g_sorted.head(top_n_cat)[["category_label", "cluster_label", "n_ofertas", "n_lojistas"]].copy()
    top_rows.append(top_part)
    if include_tail and len(g_sorted) > top_n_cat:
        tail = g_sorted.iloc[top_n_cat:]
        top_rows.append(pd.DataFrame([{
            "category_label": cat,
            "cluster_label": f"Demais {len(tail):,} produtos (cauda longa)",
            "n_ofertas": int(tail["n_ofertas"].sum()),
            "n_lojistas": float(tail["n_lojistas"].mean())
        }]))

hier_df = pd.concat(top_rows, ignore_index=True)

if chart_mode.startswith("Sunburst"):
    fig_h = px.sunburst(
        hier_df,
        path=["category_label", "cluster_label"],
        values="n_ofertas",
        color="category_label",
        color_discrete_map=colors,
        hover_data={"n_lojistas": ":.1f"}
    )
else:
    fig_h = px.treemap(
        hier_df,
        path=["category_label", "cluster_label"],
        values="n_ofertas",
        color="category_label",
        color_discrete_map=colors,
        hover_data={"n_lojistas": ":.1f"}
    )

fig_h.update_traces(
    hovertemplate="<b>%{label}</b><br>Ofertas: %{value:,}<br>% do bloco pai: %{percentParent:.1%}<extra></extra>"
)
apply_editorial_plotly(fig_h, height=540, showlegend=False, margin=dict(l=10, r=10, t=20, b=10))
st.plotly_chart(fig_h, use_container_width=True)

# ==============================================================================
# SEÇÃO 2: CURVA DE LORENZ & ÍNDICE DE GINI (Ajustado para ocupar toda a largura)
# ==============================================================================
section_header(
    headline="Curva de Lorenz",
    why="A Curva de Lorenz mede se as ofertas de uma categoria se acumulam em poucos produtos populares ou se espalham em uma longa cauda de itens exclusivos.",
    interaction="Clique nas categorias na legenda para isolar ou comparar curvas; passe o mouse para inspecionar o ponto acumulado."
)

# 1. Gráfico em largura total (100% largura do app)
fig_l = px.line(
    lorenz,
    x="cum_clusters",
    y="cum_ofertas",
    color="category_label",
    color_discrete_map=colors,
    custom_data=["gini"]
)
fig_l.add_shape(
    type="line", x0=0, y0=0, x1=1, y1=1,
    line=dict(color="#64748B", width=1.5, dash="dash")
)
fig_l.add_annotation(
    x=0.38, y=0.45, text="Igualdade perfeita (Gini = 0)",
    showarrow=False, font=dict(color="#94A3B8", size=11), textangle=-38
)
fig_l.update_traces(
    line=dict(width=2.3),
    hovertemplate=(
        "<b>%{fullData.name}</b><br>"
        "Top base de produtos: %{x:.1%}<br>"
        "Ofertas acumuladas: %{y:.1%}<br>"
        "Índice de Gini: %{customdata[0]:.3f}<extra></extra>"
    )
)
apply_editorial_plotly(fig_l, height=480, showlegend=True, margin=dict(l=20, r=20, t=20, b=25))
fig_l.update_xaxes(title="% Acumulado de Produtos (do menos ao mais ofertado)", tickformat=".0%")
fig_l.update_yaxes(title="% Acumulado de Ofertas", tickformat=".0%")
st.plotly_chart(fig_l, use_container_width=True)

# 2. Descrição e Tabela de Gini dispostos LADO A LADO abaixo do gráfico
col_lor_guide, col_lor_table = st.columns([1.5, 2.0])

with col_lor_guide:
    how_to_read_card("Descrição", [
        "<b>Linha diagonal tracejada:</b> cenário hipotético em que todo produto teria o mesmo número de ofertas.",
        "<b>Curva mais 'afundada' para a direita:</b> maior concentração em poucos blockbusters (Gini mais alto).",
        "<b>Leitura prática:</b> se em X = 80% a curva está em Y = 40%, significa que os <b>20% produtos mais populares concentram 60%</b> de todas as ofertas."
    ])

with col_lor_table:
    st.dataframe(
        gini_df[["category_label", "gini", "pct_monopolio_1_loja"]].rename(columns={
            "category_label": "Categoria",
            "gini": "Gini",
            "pct_monopolio_1_loja": "1 Lojista"
        }).style.format({"Gini": "{:.3f}", "1 Lojista": "{:.1%}"}),
        use_container_width=True,
        hide_index=True,
        height=220
    )

# ==============================================================================
# SEÇÃO 3: IMPÉRIOS DE MARCA (SANKEY + MATRIZ CAPILARIDADE VS PORTFÓLIO)
# ==============================================================================
section_header(
    headline="Conglomerados multiverticais vs. marcas blockbuster",
    why="Embora a base original não possua coluna de Marca, extraí-la dos rótulos canônicos revela quais fabricantes dominam múltiplas verticais e quais estratégias de portfólio prevalecem.",
    interaction="Ajuste o número de marcas no Sankey e filtre por categoria na matriz de Capilaridade × Portfólio."
)

tab_sankey, tab_matrix = st.tabs(["🌊 Fluxo Marca → Categoria → Perfil de Lojista", "🎯 Matriz: Capilaridade vs. Portfólio"])

with tab_sankey:
    top_k_brands = st.slider("Quantidade de maiores marcas no fluxo:", 8, 22, 14, key="sankey_brands")
    top_brand_list = brands.sort_values("n_ofertas", ascending=False).head(top_k_brands)["brand"].tolist()

    sub_of = (
        offers[offers["brand"].isin(top_brand_list)]
        .merge(merchants[["merchant_id", "perfil_estrategico"]], on="merchant_id", how="left")
    )

    f1 = sub_of.groupby(["brand", "category_label"], as_index=False).size().rename(columns={"size": "val"})
    f2 = sub_of.groupby(["category_label", "perfil_estrategico"], as_index=False).size().rename(columns={"size": "val"})

    # Prefixos internos evitam colisão de nomes entre camadas
    b_nodes = [f"B::{b}" for b in sorted(f1["brand"].unique())]
    c_nodes = [f"C::{c}" for c in sorted(sub_of["category_label"].unique())]
    p_nodes = [f"P::{p}" for p in sorted(f2["perfil_estrategico"].unique())]
    all_nodes = b_nodes + c_nodes + p_nodes
    idx_map = {n: i for i, n in enumerate(all_nodes)}

    display_labels = [n.split("::", 1)[1] for n in all_nodes]
    node_colors = (
        ["#38BDF8"] * len(b_nodes)
        + [colors.get(n.split("::", 1)[1], "#818CF8") for n in c_nodes]
        + ["#FACC15", "#4ADE80", "#C084FC", "#FB7185"][:len(p_nodes)]
    )

    sources, targets, values, link_colors = [], [], [], []
    for _, r in f1.iterrows():
        sources.append(idx_map[f"B::{r['brand']}"])
        targets.append(idx_map[f"C::{r['category_label']}"])
        values.append(int(r["val"]))
        link_colors.append("rgba(56, 189, 248, 0.22)")
    for _, r in f2.iterrows():
        sources.append(idx_map[f"C::{r['category_label']}"])
        targets.append(idx_map[f"P::{r['perfil_estrategico']}"])
        values.append(int(r["val"]))
        link_colors.append("rgba(129, 140, 248, 0.22)")

    fig_sk = go.Figure(data=[go.Sankey(
        arrangement="snap",
        node=dict(
            pad=14, thickness=16,
            line=dict(color="#0B0F19", width=0.8),
            label=display_labels,
            color=node_colors
        ),
        link=dict(source=sources, target=targets, value=values, color=link_colors)
    )])
    apply_editorial_plotly(fig_sk, height=540, showlegend=False, margin=dict(l=15, r=15, t=20, b=20))
    st.plotly_chart(fig_sk, use_container_width=True)
    st.caption("Esquerda: Top Marcas por volume de ofertas • Centro: Categorias onde atuam • Direita: Perfil estratégico dos lojistas que as revendem.")

with tab_matrix:
    col_bm, col_bm_guide = st.columns([2.2, 1.1])
    min_cl = st.slider("Mínimo de modelos (clusters) para exibir a marca:", 5, 60, 15, key="brand_min_cl")
    b_filt = brands[brands["n_clusters"] >= min_cl].copy()

    med_cl = float(b_filt["n_clusters"].median()) if len(b_filt) else 30.0
    med_disputa = float(b_filt["ofertas_por_cluster"].median()) if len(b_filt) else 3.0

    with col_bm:
        fig_bm = px.scatter(
            b_filt,
            x="n_clusters",
            y="ofertas_por_cluster",
            size="n_ofertas",
            color="cat_principal",
            color_discrete_map=colors,
            hover_name="brand",
            text=b_filt.apply(lambda r: r["brand"] if r["n_ofertas"] >= b_filt["n_ofertas"].quantile(0.82) else "", axis=1),
            custom_data=["n_ofertas", "n_lojistas", "n_categorias", "capilaridade_global"],
            log_x=True
        )
        fig_bm.add_vline(x=med_cl, line_dash="dot", line_color="#475569")
        fig_bm.add_hline(y=med_disputa, line_dash="dot", line_color="#475569")
        fig_bm.update_traces(
            textposition="top center",
            textfont=dict(size=10, color="#E2E8F0"),
            hovertemplate=(
                "<b>%{hovertext}</b><br>"
                "Modelos distintos (clusters): %{x:,}<br>"
                "Intensidade de disputa (ofertas/modelo): %{y:.2f}<br>"
                "Ofertas totais: %{customdata[0]:,}<br>"
                "Lojistas vendendo a marca: %{customdata[1]} (%{customdata[3]:.1%} da base)<br>"
                "Categorias atendidas: %{customdata[2]}<extra></extra>"
            )
        )
        apply_editorial_plotly(fig_bm, height=470, showlegend=True)
        fig_bm.update_xaxes(title="Amplitude de Portfólio — Qtd. de Modelos Únicos (escala log)")
        fig_bm.update_yaxes(title="Disputa Média por Modelo (Ofertas / Cluster)")
        st.plotly_chart(fig_bm, use_container_width=True)

    with col_bm_guide:
        how_to_read_card("Descrição", [
            "<b>Alto-Esquerda (Blockbusters):</b> poucos modelos, mas altíssima disputa entre lojistas (ex.: estratégia estilo <i>Apple</i>).",
            "<b>Alto-Direita (Titãs de Mercado):</b> portfólio gigante <b>e</b> alta disputa em cada modelo (ex.: <i>Samsung, Bosch, Sony</i>).",
            "<b>Baixo-Direita (Cauda Longa Industrial):</b> centenas de variações técnicas pulverizadas entre poucos revendedores.",
            "<b>Baixo-Esquerda (Nicho):</b> portfólio enxuto com baixa sobreposição de lojistas."
        ])

methodology_expander(
    "Extração de Marcas e Índice de Gini",
    """
    * **Extração de Marca:** heurística padronizada sobre o prefixo de `cluster_label` com tratamento explícito de marcas compostas (*Western Digital, Russell Hobbs, Fisher & Paykel*), siglas (*LG, HP, AEG, AMD*) e sinônimos de linha (*iPhone → Apple, Galaxy → Samsung*).
    * **Índice de Gini:** calculado por integração numérica (regra do trapézio) sobre a Curva de Lorenz de `n_ofertas` por `cluster_id` dentro de cada categoria.
    """,
    formula_latex=r"G = 1 - 2 	ext{L}(p)" # Evitado o caractere \i para evitar erros de renderização
)

chapter_footer(
    takeaway=(
        "O mercado PriceRunner combina duas geometrias opostas: marcas de tecnologia disputadas por dezenas de lojas "
        "em poucos modelos-estrela convivem com fabricantes de linha branca que operam em centenas de SKUs pulverizados."
    ),
    next_label="Análise Setorial",
    next_page_path="pages/02_geografia_tribos.py"
)