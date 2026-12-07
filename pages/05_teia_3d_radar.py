import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
import networkx as nx
import sys
import types

# Shim preventivo robusto para pkg_resources (exigido por gravis em Python 3.11+)
try:
    import pkg_resources
except ImportError:
    pkg_resources = types.ModuleType('pkg_resources')
    pkg_resources.get_distribution = lambda package: types.SimpleNamespace(version="1.0.0")
    pkg_resources.resource_string = lambda package, resource_name: b""
    pkg_resources.resource_stream = lambda package, resource_name: None
    pkg_resources.resource_filename = lambda package, resource_name: ""
    pkg_resources.Requirement = lambda name: name
    sys.modules['pkg_resources'] = pkg_resources

import gravis as gv
import plotly.express as px
import plotly.graph_objects as go



from components.data_loader import load_table, load_category_colors, apply_editorial_plotly
from components.ui_blocks import (
    page_hero, section_header, how_to_read_card, insight_callout,
    methodology_expander, chapter_footer, fmt_int, fmt_pct, fmt_num
)

offers = load_table("offers_enriched")
merchants = load_table("merchants_dna")
pairs = load_table("merchant_pairs")
asym_long = load_table("asymmetric_long")
colors = load_category_colors()

page_hero(
    kicker="Rivalidade",
    title="Grafo Lojistas",
    subtitle=(
        "Para entender quem são os agentes responsáveis pela maior fatia de mercado "
        "analisamos o perfil estratégico de atuação "
        "de cada varejista em nosso ecossistema de dados."
    )
)

# ==============================================================================
# SEÇÃO 1: GRAFO 3D WEBGL (THREE.JS OFFLINE VIA GRAVIS) - LARGURA COMPLETA
# ==============================================================================
section_header(
    headline="Teia Competitiva dos Lojistas",
    why="Visualizar a projeção da rede bipartida Lojista ↔ Produto em 3D separa visualmente os blocos de concorrência direta e expõe os 'hubs' que conectam várias categorias.",
    interaction="Arraste para girar o espaço 3D, use o scroll para zoom e passe o mouse nos nós; deslize o filtro para isolar apenas rivalidades intensas."
)

g_c1, g_c2, g_c3 = st.columns([1.4, 1.3, 1.1])
with g_c1:
    min_shared_3d = st.slider(
        "Mínimo de produtos idênticos em disputa (aresta):",
        min_value=10, max_value=80, value=25, step=5
    )
with g_c2:
    color_mode_3d = st.radio(
        "Colorir esferas por:",
        ["Categoria Líder", "Comunidade Louvain"],
        horizontal=True
    )
with g_c3:
    max_nodes_3d = st.slider(
        "Máximo de lojistas (Top volume):",
        30, 140, 90, step=10
    )

top_m_ids = set(merchants.sort_values("n_ofertas", ascending=False).head(max_nodes_3d)["merchant_id"])
sub_edges = pairs[
    (pairs["shared_clusters"] >= min_shared_3d) &
    (pairs["merchant_a"].isin(top_m_ids)) &
    (pairs["merchant_b"].isin(top_m_ids))
].copy()

COMM_PALETTE = [
    "#38BDF8", "#F472B6", "#4ADE80", "#FACC15", "#C084FC",
    "#FB923C", "#2DD4BF", "#818CF8", "#FB7185", "#94A3B8"
]
comm_list = sorted(merchants["comunidade_louvain"].unique().tolist())
comm_colors = {c: COMM_PALETTE[i % len(COMM_PALETTE)] for i, c in enumerate(comm_list)}

if len(sub_edges) == 0:
    st.info("Nenhuma conexão atinge esse limiar de produtos em comum. Reduza o slider acima.")
else:
    G3 = nx.Graph()
    G3.graph["background_color"] = "#050811"
    G3.graph["node_label_color"] = "#E2E8F0"
    G3.graph["edge_opacity"] = 0.42

    m_idx = merchants.set_index("merchant_id").to_dict("index")
    active_nodes = set(sub_edges["merchant_a"]).union(set(sub_edges["merchant_b"]))

    for nid in active_nodes:
        info = m_idx.get(int(nid), {})
        cat = info.get("cat_principal", "Outros")
        comm = info.get("comunidade_louvain", "Isolado")
        nof = int(info.get("n_ofertas", 1))
        ent = float(info.get("entropia_shannon", 0.0))
        perf = info.get("perfil_estrategico", "")
        cor = colors.get(cat, "#38BDF8") if color_mode_3d == "Categoria Líder" else comm_colors.get(comm, "#38BDF8")

        G3.add_node(
            str(nid),
            label=f"#{nid}",
            color=cor,
            size=float(np.log1p(nof) * 2.4),
            hover=(
                f"<b>Lojista #{nid}</b><br>"
                f"Perfil: {perf}<br>"
                f"Categoria Líder: {cat}<br>"
                f"Comunidade: {comm}<br>"
                f"Ofertas: {fmt_int(nof)} | Entropia: {ent:.2f}"
            )
        )

    for _, er in sub_edges.iterrows():
        G3.add_edge(
            str(int(er["merchant_a"])),
            str(int(er["merchant_b"])),
            size=float(np.log1p(er["shared_clusters"])),
            color="#475569",
            hover=f"Disputam {int(er['shared_clusters'])} produtos exatos (Jaccard {er['jaccard']:.2%})"
        )

    # Renderização de Rede Interativa com Física em Tempo Real (PyVis / Vis.js)
    # Permite arrastar os vértices e ver o restante se mover dinamicamente como molas.
    try:
        from pyvis.network import Network
        net = Network(height="600px", width="100%", bgcolor="#050811", font_color="#E2E8F0", directed=False)
        net.barnes_hut(gravity=-3500, central_gravity=0.3, spring_length=110, spring_constant=0.04, damping=0.09, avoid_overlap=0.1)
        
        for node, data in G3.nodes(data=True):
            net.add_node(
                node,
                label=data.get("label", node),
                color=data.get("color", "#38BDF8"),
                size=float(data.get("size", 10)) * 2.2,
                title=data.get("hover", "")
            )
            
        for u, v, data in G3.edges(data=True):
            net.add_edge(
                u, v,
                value=float(data.get("size", 1)),
                color="#334155",
                title=data.get("hover", "")
            )
            
        html_content = net.generate_html()
        components.html(html_content, height=620, scrolling=False)
    except Exception as e:
        st.info(f"Renderizando rede interativa (Fallback): {e}")
        # Fallback de segurança se pyvis falhar
        pos3 = nx.spring_layout(G3, dim=3, seed=42, k=0.45, iterations=120)
        ex, ey, ez = [], [], []
        for u, v in G3.edges():
            ex += [pos3[u][0], pos3[v][0], None]
            ey += [pos3[u][1], pos3[v][1], None]
            ez += [pos3[u][2], pos3[v][2], None]
        fig_3d = go.Figure()
        fig_3d.add_trace(go.Scatter3d(x=ex, y=ey, z=ez, mode="lines", line=dict(color="rgba(56, 189, 248, 0.22)", width=1.5), hoverinfo="skip"))
        fig_3d.add_trace(go.Scatter3d(
            x=[pos3[n][0] for n in G3.nodes()],
            y=[pos3[n][1] for n in G3.nodes()],
            z=[pos3[n][2] for n in G3.nodes()],
            mode="markers+text",
            marker=dict(size=[max(8, G3.nodes[n]["size"] * 2.2) for n in G3.nodes()], color=[G3.nodes[n]["color"] for n in G3.nodes()], opacity=0.92),
            text=[G3.nodes[n]["label"] for n in G3.nodes()],
            textposition="top center",
            textfont=dict(color="#E2E8F0", size=10),
            hovertext=[G3.nodes[n]["hover"] for n in G3.nodes()],
            hovertemplate="%{hovertext}<extra></extra>"
        ))
        fig_3d.update_layout(
            scene=dict(xaxis=dict(showbackground=False, showgrid=False, zeroline=False, showticklabels=False), yaxis=dict(showbackground=False, showgrid=False, zeroline=False, showticklabels=False), zaxis=dict(showbackground=False, showgrid=False, zeroline=False, showticklabels=False), bgcolor="#050811"),
            paper_bgcolor="#050811", plot_bgcolor="#050811", margin=dict(l=0, r=0, t=0, b=0), height=620, showlegend=False
        )
        st.plotly_chart(fig_3d, use_container_width=True)

    st.caption(f"Grafo 3D ativo: {G3.number_of_nodes()} lojistas conectados por {G3.number_of_edges()} arestas de disputa direta (≥ {min_shared_3d} produtos em comum).")

# Descrição posicionada abaixo do gráfico em largura total
how_to_read_card("Descrição", [
    "<b>Tamanho da esfera:</b> proporcional ao volume total de ofertas do lojista.",
    "<b>Arestas conectando esferas:</b> dois lojistas vendendo exatamente os mesmos produtos canônicos.",
    "<b>Passe o mouse em uma esfera:</b> o motor Three.js ilumina instantaneamente toda a vizinhança competitiva direta daquele lojista.",
    "<b>Experimente subir o slider para 50+:</b> sobram apenas os grandes titãs que brigam frente a frente."
])

# ==============================================================================
# SEÇÃO 2: MAPA ESTRATÉGICO AMPLIADO (ENTROPIA × FIDELIDADE)
# ==============================================================================
section_header(
    headline="Entropia vs. Fidelidade Textual",
    why="Cruza a amplitude de categorias do lojista com a qualidade semântica de seus títulos de forma ampliada.",
    interaction="Passe o mouse sobre as bolhas para conferir o perfil e as métricas operacionais de cada lojista."
)

fig_ent = px.scatter(
    merchants,
    x="entropia_shannon",
    y="sim_media_jw",
    size="n_ofertas",
    color="cat_principal",
    color_discrete_map=colors,
    hover_name=merchants["merchant_id"].map(lambda x: f"Lojista #{x}"),
    custom_data=["perfil_estrategico", "n_ofertas", "n_categorias", "taxa_ruido_media"]
)
fig_ent.update_traces(
    hovertemplate=(
        "<b>%{hovertext}</b> (%{customdata[0]})<br>"
        "Entropia de Shannon: %{x:.2f}<br>"
        "Fidelidade Textual (JW): %{y:.1%}<br>"
        "Ofertas: %{customdata[1]:,} | Categorias: %{customdata[2]}<br>"
        "Taxa de ruído SEO: %{customdata[3]:.1%}<extra></extra>"
    )
)
apply_editorial_plotly(fig_ent, height=520, showlegend=True)
fig_ent.update_xaxes(title="Entropia de Shannon (0 = Hiperespecialista | >2,2 = Mega-Generalista)")
fig_ent.update_yaxes(title="Fidelidade Textual Média (Jaro-Winkler)", tickformat=".0%")

st.plotly_chart(fig_ent, use_container_width=True)

methodology_expander(
    "Louvain e Modularidade de Grafos",
    """
    * **Detecção de Comunidades (Louvain):** maximiza a modularidade da rede de competição ponderada pelo Índice de Jaccard, agrupando lojistas que disputam o mesmo ecossistema de produtos.
    * **Grafo Bipartido Ponderado:** as conexões entre lojistas são induzidas pelo compartilhamento de produtos físicos canônicos na base.
    """
)

chapter_footer(
    takeaway=(
        "A análise de redes e comunidades competitivas nos permite isolar visualmente as frentes de concorrência direta "
        "e mapear de forma pragmática quais varejistas são de nicho versus os que atuam com portfólio generalista."
    ),
    next_label="Cap. 06 — Galáxia & Estresse da IA",
    next_page_path="pages/06_galaxia_estresse.py"
)