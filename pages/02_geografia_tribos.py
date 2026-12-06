import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from components.data_loader import load_table, load_category_colors, apply_editorial_plotly
from components.ui_blocks import (
    page_hero, section_header, how_to_read_card, insight_callout,
    methodology_expander, chapter_footer, fmt_int, fmt_pct, fmt_num
)

offers = load_table("offers_enriched")
merchants = load_table("merchants_dna")
lift_df = load_table("category_lift")
tribes_df = load_table("category_tribes")
colors = load_category_colors()

page_hero(
    kicker="Mercado & Estrutura",
    title="Análise Setorial",
    subtitle=(
        "Aplicamos <b>Análise de Cesta de Compras (Market Basket Analysis)</b> de forma invertida: "
        "em vez de carrinhos de consumidores, tratamos cada um dos <b>306 lojistas</b> como uma cesta de categorias. "
        "Mostrando assim os blocos naturais do varejo, e identificando os raros <b>lojistas-ponte</b> que quebram essas fronteiras."
    )
)

# ==============================================================================
# SEÇÃO 1: HEATMAP DE LIFT & SIMULADOR DE PROBABILIDADE CONDICIONAL
# ==============================================================================
section_header(
    headline="Setorização dos Produtos",
    why="Medir o Lift e a Probabilidade Condicional P(B | A) revela quais categorias formam ecossistemas inseparáveis.",
    interaction="Alterne entre Lift e Probabilidade Condicional no mapa de calor; use o seletor à direita para simular 'Se um lojista entra em X...'."
)

col_hm, col_sim = st.columns([1.85, 1.15])

with col_hm:
    metric_mode = st.radio(
        "Métrica do mapa de calor:",
        ["Lift", "Probabilidade Condicional"],
        horizontal=True
    )

    # Ordena categorias agrupando visualmente Linha Branca e Tech
    order_cats = [
        "Fridge Freezers", "Fridges", "Freezers", "Washing Machines", "Dishwashers", "Microwaves",
        "TVs", "Digital Cameras", "Mobile Phones", "CPUs"
    ]
    cats_present = [c for c in order_cats if c in lift_df["cat_origem"].unique()]

    val_col = "lift" if metric_mode.startswith("Lift") else "prob_condicional"
    piv = lift_df.pivot(index="cat_origem", columns="cat_destino", values=val_col).loc[cats_present, cats_present]
    piv_cnt = lift_df.pivot(index="cat_origem", columns="cat_destino", values="lojistas_ambas").loc[cats_present, cats_present]

    # Mascara a diagonal principal para não distorcer a escala de cores
    z_vals = piv.values.astype(float).copy()
    np.fill_diagonal(z_vals, np.nan)

    txt_vals = []
    for i in range(len(cats_present)):
        row_t = []
        for j in range(len(cats_present)):
            if i == j:
                row_t.append("—")
            elif val_col == "lift":
                row_t.append(f"{piv.values[i, j]:.2f}x")
            else:
                row_t.append(f"{piv.values[i, j]*100:.0f}%")
        txt_vals.append(row_t)

    colorscale = [[0.0, "#1E1B4B"], [0.35, "#1E293B"], [0.65, "#0284C7"], [1.0, "#38BDF8"]]
    fig_hm = go.Figure(data=go.Heatmap(
        z=z_vals,
        x=cats_present,
        y=cats_present,
        text=txt_vals,
        texttemplate="%{text}",
        textfont=dict(size=10, color="#F8FAFC"),
        customdata=piv_cnt.values,
        colorscale=colorscale,
        zmid=1.0 if val_col == "lift" else 0.5,
        hovertemplate=(
            "Se vende <b>%{y}</b> → também vende <b>%{x}</b><br>"
            f"{'Lift' if val_col=='lift' else 'Probabilidade'}: %{{text}}<br>"
            "Lojistas em comum: %{customdata}<extra></extra>"
        ),
        colorbar=dict(title="Lift" if val_col == "lift" else "P(B|A)", thickness=12)
    ))
    apply_editorial_plotly(fig_hm, height=490, showlegend=False, margin=dict(l=10, r=10, t=15, b=20))
    fig_hm.update_xaxes(tickangle=-35, side="bottom")
    fig_hm.update_yaxes(autorange="reversed")
    st.plotly_chart(fig_hm, use_container_width=True)

with col_sim:
    how_to_read_card("Descrição", [
        "<b>Lift > 1,0x (azul brilhante):</b> as duas categorias andam juntas muito mais do que o acaso explicaria.",
        "<b>Lift < 1,0x (escuro):</b> categorias que raramente dividem o mesmo lojista.",
        "<b>Note o bloco no topo esquerdo:</b> os 6 eletrodomésticos de <i>Linha Branca</i> formam um cinturão altamente coeso."
    ])
    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
    st.markdown("##### 🧭 Simulador: *Se um lojista vende...*")
    cat_escolhida = st.selectbox("Categoria de entrada (A):", cats_present, index=0)

    sub_cond = (
        lift_df[(lift_df["cat_origem"] == cat_escolhida) & (lift_df["cat_destino"] != cat_escolhida)]
        .sort_values("prob_condicional", ascending=False)
    )
    for _, r in sub_cond.head(5).iterrows():
        p_val = float(r["prob_condicional"])
        cor_b = colors.get(r["cat_destino"], "#38BDF8")
        st.markdown(
            f'<div style="margin-bottom:8px;">'
            f'<div style="display:flex;justify-content:space-between;font-size:0.83rem;">'
            f'<span style="color:#E2E8F0;font-weight:600;">{r["cat_destino"]}</span>'
            f'<span style="color:#94A3B8;"><b>{p_val*100:.1f}%</b> (Lift {r["lift"]:.2f}x • {int(r["lojistas_ambas"])} lojas)</span>'
            f'</div>'
            f'<div style="background:#1E293B;height:7px;border-radius:4px;overflow:hidden;margin-top:3px;">'
            f'<div style="background:{cor_b};width:{min(p_val*100, 100):.1f}%;height:100%;"></div>'
            f'</div></div>',
            unsafe_allow_html=True
        )

# ==============================================================================
# SEÇÃO 2: UPSET PLOT INTERATIVO DAS TRIBOS DE VAREJO
# ==============================================================================
n_unicos_cat = int((merchants["n_categorias"] == 1).sum())
section_header(
    headline=f"Concentrações do Varejo",
    why="Um UpSet Plot mostra as assinaturas exatas de portfólio mais frequentes entre os varejistas.",
    interaction="Passe o mouse nas barras superiores para ver a assinatura completa de cada grupo de varejistas; ajuste quantos grupos exibir."
)

top_tribes_n = st.slider("Maiores grupos a exibir:", 8, 22, 14)
t_view = tribes_df.head(top_tribes_n).copy().reset_index(drop=True)
t_view["tribe_code"] = [f"T{i+1}" for i in range(len(t_view))]

fig_up = make_subplots(
    rows=2, cols=1,
    shared_xaxes=True,
    vertical_spacing=0.05,
    row_heights=[0.46, 0.54]
)

# Painel superior: contagem de lojistas por tribo
fig_up.add_trace(
    go.Bar(
        x=t_view["tribe_code"],
        y=t_view["n_lojistas"],
        text=t_view["n_lojistas"],
        textposition="outside",
        marker=dict(
            color=["#38BDF8" if q == 1 else ("#818CF8" if q <= 4 else "#FACC15") for q in t_view["qtd_categorias"]],
            line=dict(width=0)
        ),
        customdata=np.stack([t_view["tribo_categorias"], t_view["qtd_categorias"]], axis=-1),
        hovertemplate="<b>%{customdata[0]}</b><br>Lojistas nessa tribo: %{y}<br>Categorias combinadas: %{customdata[1]}<extra></extra>"
    ),
    row=1, col=1
)

# Painel inferior: matriz de pontos (UpSet)
bg_x, bg_y = [], []
act_x, act_y, act_c = [], [], []
for idx, r in t_view.iterrows():
    active_set = set(r["tribo_categorias"].split(" + "))
    active_y_indices = []
    for y_idx, cat in enumerate(cats_present):
        if cat in active_set:
            act_x.append(r["tribe_code"])
            act_y.append(cat)
            act_c.append(colors.get(cat, "#38BDF8"))
            active_y_indices.append(y_idx)
        else:
            bg_x.append(r["tribe_code"])
            bg_y.append(cat)
    # Linha conectando pontos ativos da mesma tribo
    if len(active_y_indices) >= 2:
        fig_up.add_trace(
            go.Scatter(
                x=[r["tribe_code"], r["tribe_code"]],
                y=[cats_present[min(active_y_indices)], cats_present[max(active_y_indices)]],
                mode="lines",
                line=dict(color="#CBD5E1", width=2.2),
                hoverinfo="skip",
                showlegend=False
            ),
            row=2, col=1
        )

fig_up.add_trace(
    go.Scatter(
        x=bg_x, y=bg_y, mode="markers",
        marker=dict(color="#1E293B", size=9),
        hoverinfo="skip", showlegend=False
    ),
    row=2, col=1
)
fig_up.add_trace(
    go.Scatter(
        x=act_x, y=act_y, mode="markers",
        marker=dict(color=act_c, size=12, line=dict(color="#F8FAFC", width=1)),
        hovertemplate="Tribo %{x} inclui <b>%{y}</b><extra></extra>",
        showlegend=False
    ),
    row=2, col=1
)

apply_editorial_plotly(fig_up, height=560, showlegend=False, margin=dict(l=20, r=20, t=25, b=20))
fig_up.update_yaxes(title="Nº de Lojistas", row=1, col=1)
fig_up.update_yaxes(categoryorder="array", categoryarray=list(reversed(cats_present)), row=2, col=1, title="")
fig_up.update_xaxes(showgrid=False, row=2, col=1)
st.plotly_chart(fig_up, use_container_width=True)
st.caption("Cores das barras: Azul ciano = especialista puro (1 categoria) • Índigo = combinação intermediária (2–4 categorias) • Amarelo = mega-varejista (5+ categorias).")

# ==============================================================================
# SEÇÃO 3: LOJISTAS-PONTE (QUEM QUEBRA AS BARREIRAS)
# ==============================================================================
section_header(
    headline="Lojistas-Ponte",
    why="Lojistas com alta Entropia de Shannon e alta Centralidade de Intermediação (Betweenness) funcionam como pontes entre mundos isolados — ex.: conectando CPUs/Câmeras ao universo de Linha Branca.",
    interaction="Ordene qualquer coluna clicando no cabeçalho para inspecionar os maiores conectores do mercado."
)

pontes = (
    merchants.sort_values(["betweenness", "entropia_shannon"], ascending=False)
    .head(15)[["merchant_id", "perfil_estrategico", "cat_principal", "n_categorias", "n_ofertas", "entropia_shannon", "betweenness", "comunidade_louvain"]]
    .rename(columns={
        "merchant_id": "Lojista ID",
        "perfil_estrategico": "Perfil",
        "cat_principal": "Categoria Líder",
        "n_categorias": "Categorias",
        "n_ofertas": "Ofertas",
        "entropia_shannon": "Entropia",
        "betweenness": "Intermediação (Ponte)",
        "comunidade_louvain": "Comunidade"
    })
)
st.dataframe(
    pontes.style.format({"Entropia": "{:.2f}", "Intermediação (Ponte)": "{:.4f}"}),
    use_container_width=True,
    hide_index=True
)

methodology_expander(
    "Lift, Probabilidade Condicional e Entropia de Shannon",
    """
    * **Probabilidade Condicional:** fração dos lojistas presentes na categoria $A$ que também operam em $B$.
    * **Lift:** razão entre a coocorrência observada e o que seria esperado caso as decisões de entrada nas categorias fossem estatisticamente independentes.
    * **Entropia de Shannon:** mede a incerteza (diversidade) da distribuição de ofertas de um lojista entre as 10 categorias. O teto teórico para 10 categorias perfeitamente equilibradas é $\\log_2(10) \\approx 3{,}32$.
    """,
    formula_latex=r"\text{Lift}(A,B) = \frac{P(A \cap B)}{P(A)\,P(B)} \qquad | \qquad H(m) = -\sum_{c=1}^{k} p_{m,c}\log_2(p_{m,c})"
)

chapter_footer(
    takeaway=(
        "O ecossistema de varejistas é altamente segmentado: especialistas puros de 1 categoria formam a maioria, "
        "enquanto a Linha Branca opera como um bloco indivisível conectado por um pequeno grupo de mega-varejistas ponte."
    ),
    next_label="Análise Textual de Vendas",
    next_page_path="pages/03_raio_x_sintatico.py"
)