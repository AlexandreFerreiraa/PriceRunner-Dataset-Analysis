import streamlit as st
import pandas as pd
import plotly.express as px

from components.data_loader import load_table, load_category_colors, apply_editorial_plotly
from components.ui_blocks import (
    page_hero, section_header, how_to_read_card, insight_callout,
    methodology_expander, chapter_footer, fmt_int, fmt_pct
)

offers = load_table("offers_enriched")
clusters = load_table("clusters_enriched")
merchants = load_table("merchants_dna")
brands = load_table("brands_summary")
colors = load_category_colors()

page_hero(
    kicker="Análise de Dados - Estatística para Negócios",
    title="PriceRunner Dataset",
    subtitle=(
        "<b style='color:#7DD3FC;'>Banco de Dados:</b> O dataset <i>Product Classification and Clustering</i> "
        "(L. Akritidis, 2020 — UCI Machine Learning Repository) reúne <b>35.311 ofertas reais</b> do comparador de preços "
        "britânico <b>PriceRunner</b>, sem valores ausentes, distribuídas em <b>10 categorias</b> de eletrônicos e linha branca, "
        "<b>306 lojistas</b> e <b>13.233 produtos canônicos</b>. Em sua forma bruta, possui apenas <b>7 variáveis</b> "
        "(<code>Product ID</code>, <code>Product Title</code>, <code>Merchant ID</code>, <code>Cluster ID</code>, "
        "<code>Cluster Label</code>, <code>Category ID</code> e <code>Category Label</code>) — sem preços, datas ou vendas. "
        "Criada originalmente como referência para <i>classificação de produtos</i> e <i>resolução de entidades (Product Matching)</i>, "
        "a base retrata um desafio clássico do varejo digital: dezenas de lojistas descrevendo o mesmo produto físico com "
        "abreviações, códigos SKU, jargões de estoque e até termos em outros idiomas."
        "<br><br>"
        "<b style='color:#C7D2FE;'>Objetivos: "
        "Esta aplicação transforma essas 7 variáveis em análises e monitores de métricas estratégicos por meio de engenharia de atributos "
        "estruturados em quatro frentes:"
        "<br>"
        "• <b>Estrutura de Mercado:</b> concentração entre produtos <i>blockbusters</i> e cauda longa (Gini/Lorenz), impérios de marca e cesta de categorias dos varejistas.<br>"
        "• <b>Avaliação Qualitativa:</b> anatomia sintática dos títulos, templates rígidos de ERP e detecção de anúncios clonados.<br>"
        "• <b>Rivalidade:</b> comunidades de rivalidade em 3D (Three.js) e mapa de vulnerabilidade assimétrica.<br>"
        "• <b>Semântica:</b> Constelação vetorial dos 35.311 títulos, diagnóstico de onde algoritmos falham e simulador neural em tempo real."
        "<br><br>"
        "⚠️ <b style='color:#FB923C;'>Aviso de Carregamento:</b> Este aplicativo processa modelos neurais, projeções espaciais e grafos interativos em tempo real. "
        "Ao abrir ou alternar entre os capítulos, <b>aguarde alguns instantes</b> até que todas as visualizações e ferramentas sejam completamente renderizadas."
    )
)

# 1. KPIs de Saúde do Catálogo
n_ofertas = len(offers)
n_clusters = len(clusters)
n_labels = clusters["cluster_label"].nunique()
n_colisoes = n_clusters - n_labels
n_lojistas = len(merchants)
n_marcas = len(brands)
taxa_tit_dup = 1 - (offers["title_clean"].nunique() / n_ofertas)
pct_monopolio = (clusters["n_lojistas"] == 1).mean()

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Ofertas Reais", fmt_int(n_ofertas), help="Total de anúncios de produtos coletados no comparador PriceRunner.")
c2.metric("Produtos Canônicos", fmt_int(n_clusters), help="Quantidade de Cluster IDs únicos.")
c3.metric("Lojistas Ativos", fmt_int(n_lojistas), help="Varejistas distintos anunciando ofertas na plataforma.")
c4.metric("Marcas Extraídas", fmt_int(n_marcas), help="Marcas identificadas via engenharia de atributos.")
c5.metric("IDs c/ Rótulo Repetido", fmt_int(n_colisoes), help="Produtos distintos com exatamente o mesmo nome oficial.")
c6.metric("Títulos Repetidos", fmt_pct(taxa_tit_dup), help="Percentual de ofertas cujo texto repete literalmente outra oferta.")


# 2. Panorama das 10 Categorias + Auditoria de Colisões
section_header(
    headline="Categoria em ofertas vs. produtos distintos",
    why="Esta visão estabelece o peso real de cada categoria em ofertas versus produtos distintos do catálogo.",
    interaction="Passe o mouse nas barras para comparar ofertas, produtos únicos e média de lojistas por produto."
)

col_g, col_guide = st.columns([2.4, 1.1])
cat_sum = (
    clusters.groupby("category_label", as_index=False)
    .agg(
        ofertas=("n_ofertas", "sum"),
        clusters=("cluster_id", "count"),
        media_lojistas=("n_lojistas", "mean"),
        pct_monopolio=("n_lojistas", lambda s: (s == 1).mean())
    )
    .sort_values("ofertas", ascending=True)
)

with col_g:
    fig = px.bar(
        cat_sum,
        x="ofertas",
        y="category_label",
        orientation="h",
        color="category_label",
        color_discrete_map=colors,
        custom_data=["clusters", "media_lojistas", "pct_monopolio"],
        text=cat_sum["ofertas"].map(fmt_int)
    )
    fig.update_traces(
        textposition="outside",
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Ofertas totais: %{x:,}<br>"
            "Produtos canônicos (clusters): %{customdata[0]:,}<br>"
            "Média de lojistas/produto: %{customdata[1]:.2f}<br>"
            "Produtos c/ apenas 1 lojista: %{customdata[2]:.1%}<extra></extra>"
        )
    )
    apply_editorial_plotly(fig, height=410, showlegend=False, margin=dict(l=10, r=55, t=20, b=20))
    fig.update_xaxes(title="Volume Total de Ofertas")
    fig.update_yaxes(title="")
    st.plotly_chart(fig, use_container_width=True)

with col_guide:
    how_to_read_card("Descrição", [
        "<b>Cores fixas:</b> a cor de cada categoria aqui é exatamente a mesma em todos os capítulos — criando memória visual.",
        "<b>Linha Branca domina o volume:</b> <i>Fridge Freezers</i> e <i>Washing Machines</i> lideram junto com <i>Mobile Phones</i>.",
        "<b>Atenção à média de lojistas:</b> categorias com muitas ofertas e menos clusters indicam guerra intensa pelos mesmos modelos."
    ])

# 3. Inspetor rápido de Colisões de Rótulo
section_header(
    headline="Colisão de Rótulos",
    why="Quando dois Cluster IDs diferentes têm exatamente o mesmo Cluster Label, os sistemas de classificação recebem sinais contraditórios direto do gabarito.",
    interaction="Filtre por categoria abaixo para inspecionar exemplos reais de colisões de rótulo."
)

colisoes_df = (
    clusters[clusters["label_collision"]]
    .groupby(["cluster_label", "category_label"], as_index=False)
    .agg(
        cluster_ids_distintos=("cluster_id", "nunique"),
        ids_exemplo=("cluster_id", lambda s: ", ".join(map(str, sorted(s.unique())[:5]))),
        ofertas_somadas=("n_ofertas", "sum")
    )
    .sort_values(["cluster_ids_distintos", "ofertas_somadas"], ascending=False)
)

cat_col_sel = st.selectbox(
    "Filtrar colisões por categoria:",
    ["Todas as categorias"] + sorted(colisoes_df["category_label"].unique().tolist()),
    key="home_col_cat"
)
view_col = colisoes_df if cat_col_sel == "Todas as categorias" else colisoes_df[colisoes_df["category_label"] == cat_col_sel]

st.dataframe(
    view_col.head(30).rename(columns={
        "cluster_label": "Rótulo Canônico Repetido",
        "category_label": "Categoria",
        "cluster_ids_distintos": "Qtd. Cluster IDs",
        "ids_exemplo": "IDs Colidindo",
        "ofertas_somadas": "Ofertas Somadas"
    }),
    use_container_width=True,
    hide_index=True,
    height=260
)

methodology_expander(
    "Base Original e Engenharia de Atributos",
    """
    * **Dataset:** *Product Classification and Clustering* (Akritidis, 2020), extraído do comparador de preços britânico PriceRunner.
    * **Limpeza crítica na ingestão:** o CSV original contém espaços em branco antes dos cabeçalhos, padronizados no pipeline para `snake_case`.
    * **Enriquecimento:** a partir das 7 colunas originais, derivamos marcas, 5 classes sintáticas de tokens, entropia de Shannon por lojista, matrizes de clonagem textual, contenção assimétrica e embeddings neurais multilíngues (`paraphrase-multilingual-MiniLM-L12-v2`).
    """
)

chapter_footer(
    takeaway=(
        "Mesmo sem preços ou vendas, o PriceRunner já revela duas tensões estruturais logo na largada: "
        "uma cauda longa massiva de produtos com vendedor único convivendo com duplicação textual e colisões no próprio gabarito de clusters."
    ),
    next_label="Cap. 01 — Hierarquia & Marcas",
    next_page_path="pages/01_hierarquia_marcas.py"
)