import streamlit as st
import pandas as pd
import numpy as np
import networkx as nx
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
colors = load_category_colors()

page_hero(
    kicker="Avaliação Qualitativa",
    title="Análise de Clonagem",
    subtitle=(
        "Buscamos entender se os 306 lojistas são realmente concorrentes independentes cruzando anúncios dos mesmos produtos, "
        "encontramos pares de lojas publicando <b>títulos idênticos letra por letra, indicando "
        "possíveis grupos econômicos multimarca, feeds sindicados ou dropshipping compartilhado além de lojas com "
        "estilometria rígida de ERP (inserindo códigos SKU sempre na mesma posição)."
    )
)

# KPIs Forenses
pares_suspeitos = pairs[(pairs["n_near_clones"] >= 3) & (pairs["near_clone_rate"] >= 0.50)]
pares_exatos_100 = pairs[(pairs["shared_clusters"] >= 5) & (pairs["exact_clone_rate"] >= 0.90)]
lojas_envolvidas = len(set(pares_suspeitos["merchant_a"]).union(set(pares_suspeitos["merchant_b"])))
top_erp_cnt = int((merchants["erp_rigidez_score"] >= 0.65).sum())

k1, k2, k3, k4 = st.columns(4)
k1.metric("Pares c/ Clonagem ≥ 50%", fmt_int(len(pares_suspeitos)), help="Pares de lojistas que copiam (similaridade ≥ 95%) ao menos metade dos produtos em comum (mín. 3 clones).")
k2.metric("Pares Quase Espelhos (≥ 90%)", fmt_int(len(pares_exatos_100)), help="Pares com ≥ 5 produtos compartilhados onde 90%+ dos títulos são literalmente idênticos.")
k3.metric("Lojistas em Redes de Cópia", fmt_int(lojas_envolvidas), help="Quantidade de lojistas distintos conectados a pelo menos um par suspeito de clonagem.")
k4.metric("Lojistas c/ ERP Rígido", fmt_int(top_erp_cnt), help="Lojistas com Score de Rigidez de ERP ≥ 0,65 (uso sistemático de SKU em posição fixa e baixa variação de tamanho).")

# ==============================================================================
# SEÇÃO 1: GRAFO DE CLONAGEM TEXTUAL (REDES DE AFILIADOS / FEEDS SINDICADOS)
# ==============================================================================
section_header(
    headline="Rede de Clonagem",
    why="Em vez de olhar apenas quem vende os mesmos produtos, filtramos arestas apenas onde os títulos são copiados — isolando 'constelações' de lojas possivelmente ligadas ao mesmo feed.",
    interaction="Deslize os controles para endurecer os critérios de clonagem; passe o mouse nos nós e linhas para inspecionar os pares."
)

c_s1, c_s2 = st.columns(2)
with c_s1:
    min_clone_rate = st.slider("Taxa mínima de clonagem textual (%):", 30, 100, 60, step=5) / 100.0
with c_s2:
    min_n_clones = st.slider("Mínimo de anúncios clonados em comum:", 2, 25, 5, step=1)

edges_clone = pairs[
    (pairs["near_clone_rate"] >= min_clone_rate) &
    (pairs["n_near_clones"] >= min_n_clones)
].copy()

col_net, col_net_guide = st.columns([2.25, 1.05])

with col_net:
    if len(edges_clone) == 0:
        st.info("Nenhum par atende a critérios tão rígidos simultaneamente. Reduza um pouco os sliders acima para visualizar a rede.")
    else:
        Gc = nx.Graph()
        for _, r in edges_clone.iterrows():
            Gc.add_edge(
                int(r["merchant_a"]), int(r["merchant_b"]),
                rate=float(r["near_clone_rate"]),
                exact=int(r["n_exact_clones"]),
                near=int(r["n_near_clones"]),
                shared=int(r["shared_clusters"])
            )

        # Identifica componentes conexos ("Grupos Suspeitos")
        comps = sorted(nx.connected_components(Gc), key=len, reverse=True)
        comp_id_map = {}
        for idx, cset in enumerate(comps, start=1):
            for n in cset:
                comp_id_map[n] = f"Grupo #{idx} ({len(cset)} lojas)"

        pos = nx.spring_layout(Gc, seed=42, k=0.65)
        m_lookup = merchants.set_index("merchant_id").to_dict("index")

        # Traços de arestas
        edge_x, edge_y = [], []
        mid_x, mid_y, mid_txt = [], [], []
        for u, v, d in Gc.edges(data=True):
            x0, y0 = pos[u]
            x1, y1 = pos[v]
            edge_x.extend([x0, x1, None])
            edge_y.extend([y0, y1, None])
            mid_x.append((x0 + x1) / 2)
            mid_y.append((y0 + y1) / 2)
            mid_txt.append(
                f"<b>Lojista #{u} ↔ Lojista #{v}</b><br>"
                f"Taxa de clonagem: {d['rate']*100:.1f}%<br>"
                f"Clones exatos: {d['exact']} | Quase exatos: {d['near']}<br>"
                f"Produtos em comum: {d['shared']}"
            )

        fig_cn = go.Figure()
        fig_cn.add_trace(go.Scatter(
            x=edge_x, y=edge_y, mode="lines",
            line=dict(width=1.8, color="rgba(251, 113, 133, 0.55)"),
            hoverinfo="skip", showlegend=False
        ))
        # Pontos invisíveis no meio das arestas para tooltip rico da relação
        fig_cn.add_trace(go.Scatter(
            x=mid_x, y=mid_y, mode="markers",
            marker=dict(size=8, color="rgba(251,113,133,0.01)"),
            hovertemplate="%{text}<extra></extra>",
            text=mid_txt, showlegend=False
        ))

        # Nós coloridos por categoria principal
        node_x, node_y, node_c, node_sz, node_lbl, node_hover = [], [], [], [], [], []
        for n in Gc.nodes():
            x, y = pos[n]
            info = m_lookup.get(n, {})
            cat = info.get("cat_principal", "N/A")
            nof = info.get("n_ofertas", 10)
            node_x.append(x)
            node_y.append(y)
            node_c.append(colors.get(cat, "#38BDF8"))
            node_sz.append(12 + min(22, np.log1p(nof) * 2.5))
            node_lbl.append(f"#{n}")
            node_hover.append(
                f"<b>Lojista #{n}</b><br>"
                f"Sub-rede: {comp_id_map[n]}<br>"
                f"Categoria líder: {cat}<br>"
                f"Ofertas totais: {fmt_int(nof)}<br>"
                f"Conexões de clonagem: {Gc.degree(n)}"
            )

        fig_cn.add_trace(go.Scatter(
            x=node_x, y=node_y, mode="markers+text",
            text=node_lbl,
            textposition="top center",
            textfont=dict(size=9, color="#E2E8F0"),
            marker=dict(size=node_sz, color=node_c, line=dict(width=1.5, color="#F8FAFC")),
            hovertemplate="%{customdata}<extra></extra>",
            customdata=node_hover,
            showlegend=False
        ))

        apply_editorial_plotly(fig_cn, height=460, showlegend=False, margin=dict(l=10, r=10, t=20, b=10))
        fig_cn.update_xaxes(visible=False)
        fig_cn.update_yaxes(visible=False)
        st.plotly_chart(fig_cn, use_container_width=True)
        st.caption(f"Exibindo {Gc.number_of_nodes()} lojistas em {len(comps)} ilhas de clonagem ({Gc.number_of_edges()} conexões). Cor do nó = categoria líder do lojista.")

with col_net_guide:
    how_to_read_card("Descrição", [
        "<b>Cada ilha isolada</b> representa um conjunto de lojas que publicam textos praticamente idênticos nos mesmos produtos.",
        "<b>Cliques (triângulos/estrelas):</b> quando 3 ou mais lojas se conectam entre si, o padrão aponta fortemente para um <b>mesmo feed de fornecedor ou grupo econômico</b>.",
        "<b>Passe o mouse no meio das linhas vermelhas</b> para ler a contagem exata de anúncios copiados entre o par."
    ])

# ==============================================================================
# SEÇÃO 2: ESTILOMETRIA DE FEED (ASSINATURA RÍGIDA DE ERP)
# ==============================================================================
section_header(
    headline="Estilo de Feed",
    why="Lojistas integrados diretamente a ERPs de fábrica seguem uma 'digital mecânica': inserem códigos SKU/MPN em quase todo anúncio, quase sempre na mesma posição e com comprimento padronizado.",
    interaction="Passe o mouse nas bolhas para ver as características de rigidez e tamanho do catálogo de cada lojista."
)

erp_df = merchants[merchants["n_ofertas"] >= 20].copy()

fig_erp = px.scatter(
    erp_df,
    x="taxa_uso_sku",
    y="erp_rigidez_score",
    size="n_ofertas",
    color="cat_principal",
    color_discrete_map=colors,
    hover_name=erp_df["merchant_id"].map(lambda x: f"Lojista #{x}"),
    custom_data=["n_ofertas", "sku_pos_media", "cv_comprimento"]
)
fig_erp.update_traces(
    hovertemplate=(
        "<b>%{hovertext}</b><br>"
        "Ofertas com SKU/MPN: %{x:.1%}<br>"
        "Score de Rigidez ERP: %{y:.2f}<br>"
        "Ofertas totais: %{customdata[0]:,}<br>"
        "Posição média do SKU no título: token #%{customdata[1]:.1f}<br>"
        "Variação de comprimento (CV): %{customdata[2]:.2f}<extra></extra>"
    )
)
apply_editorial_plotly(fig_erp, height=480, showlegend=True)
fig_erp.update_xaxes(title="% de Anúncios contendo Código SKU / MPN", tickformat=".0%")
fig_erp.update_yaxes(title="Score de Rigidez de ERP (0 a 1)")
st.plotly_chart(fig_erp, use_container_width=True)

methodology_expander(
    "Taxa de Clonagem e Score de Rigidez de ERP",
    """
    * **Taxa de Clonagem Textual:** sobre o conjunto de clusters compartilhados por dois lojistas $(A, B)$, mede a fração de produtos cuja similaridade de Levenshtein (`rapidfuzz.fuzz.ratio`) entre os títulos normalizados é $\\ge 95\\%$.
    * **Score de Rigidez de ERP:** índice composto entre 0 e 1 combinando frequência de tokens SKU (peso 55%), constância posicional do SKU no título (peso 25%) e baixa dispersão no número de palavras (peso 20%).
    * **Limitação importante:** alta clonagem textual é um forte indício estatístico de feed compartilhado ou grupo econômico, mas também pode ocorrer quando duas lojas independentes adotam exatamente o título padrão fornecido pelo fabricante.
    """,
    formula_latex=r"\text{CloneRate}(A,B) = \frac{|\{c \in C_A \cap C_B : \text{sim}(t_{A,c}, t_{B,c}) \ge 0.95\}|}{|C_A \cap C_B|}"
)

chapter_footer(
    takeaway=(
        "A forense textual desfaz a ilusão de 306 competidores totalmente independentes: existem redes claras de anúncios espelhados "
        "e assinaturas mecânicas de ERP que revelam a infraestrutura invisível de distribuição por trás do comparador."
    ),
    next_label="Grafo Lojistas",
    next_page_path="pages/05_teia_3d_radar.py"
)