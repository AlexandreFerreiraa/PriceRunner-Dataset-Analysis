import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from components.data_loader import load_table, load_category_colors, apply_editorial_plotly
from components.syntax_highlighter import (
    render_syntax_legend_html, render_annotated_title_html
)
from components.ui_blocks import (
    page_hero, section_header, how_to_read_card, insight_callout,
    methodology_expander, chapter_footer, fmt_int, fmt_pct, fmt_num
)

offers = load_table("offers_enriched")
clusters = load_table("clusters_enriched")
colors = load_category_colors()

page_hero(
    kicker="Avaliação Qualitativa",
    title="Análise Textual de Vendas",
    subtitle=(
        "Queremos saber por que dois lojistas vendendo o <b>exato mesmo produto</b> escrevem anúncios tão diferentes. "
        "Veremos os <b>35.311 títulos</b> contra seu rótulo em <b>5 classes sintáticas</b>: "
        "Identidade Preservada, Omissão Crítica, Enriquecimento Técnico, Códigos SKU/MPN e Ruído de SEO/Idioma Estrangeiro."
    )
)

# KPIs sintáticos globais
pct_com_omissao = (offers["tok_omissao"] > 0).mean()
pct_com_sku = (offers["tok_sku"] > 0).mean()
pct_com_ruido = (offers["tok_ruido"] > 0).mean()
pct_estrangeiro = (offers["tok_estrangeiro"] > 0).mean()

k1, k2, k3, k4 = st.columns(4)
k1.metric("Ofertas c/ Omissão Crítica", fmt_pct(pct_com_omissao), help="Anúncios que esquecem ao menos 1 termo presente no nome oficial do produto.")
k2.metric("Ofertas c/ Código SKU/MPN", fmt_pct(pct_com_sku), help="Anúncios que expõem códigos alfanuméricos técnicos de fabricante (ex.: mq8n2b/a).")
k3.metric("Ofertas c/ Ruído SEO/Estoque", fmt_pct(pct_com_ruido), help="Anúncios poluídos com termos operacionais ('in stock', 'uk spec', 'free delivery') ou idioma estrangeiro.")
k4.metric("Sinais Cross-Border (Idioma)", fmt_pct(pct_estrangeiro, 2), help="Títulos contendo termos em alemão, francês, italiano ou espanhol dentro de um catálogo britânico (ex.: 'spacegrau').")

# ==============================================================================
# SEÇÃO 1: COMPOSIÇÃO SINTÁTICA POR CATEGORIA
# ==============================================================================
section_header(
    headline="Assinatura Linguística",
    why="Comparar a anatomia média dos títulos revela onde há maior risco de perda de informação (omissão) e onde os lojistas inflam os textos com atributos extras ou códigos de fábrica.",
    interaction="Passe o mouse nos segmentos das barras para ver a média exata de tokens por título em cada categoria."
)

col_bar, col_bar_guide = st.columns([2.25, 1.05])

cat_syn = (
    offers.groupby("category_label", as_index=False)
    .agg(
        identidade=("tok_identidade", "mean"),
        spec_extra=("tok_spec_extra", "mean"),
        sku=("tok_sku", "mean"),
        ruido=("tok_ruido", "mean"),
        omissao=("tok_omissao", "mean")
    )
)
cat_syn["total_pos"] = cat_syn["identidade"] + cat_syn["spec_extra"] + cat_syn["sku"] + cat_syn["ruido"]
cat_syn = cat_syn.sort_values("total_pos", ascending=True)

with col_bar:
    fig_s = go.Figure()
    series_def = [
        ("identidade", "Identidade Oficial", "#10B981"),
        ("spec_extra", "Enriquecimento Técnico", "#38BDF8"),
        ("sku", "Código SKU / MPN", "#FACC15"),
        ("ruido", "Ruído SEO / Estrangeiro", "#C084FC"),
    ]
    for col_name, lbl, hex_c in series_def:
        fig_s.add_trace(go.Bar(
            y=cat_syn["category_label"],
            x=cat_syn[col_name],
            name=lbl,
            orientation="h",
            marker_color=hex_c,
            hovertemplate=f"<b>%{{y}}</b><br>{lbl}: %{{x:.2f}} tokens/título<extra></extra>"
        ))
    # Omissão crítica plotada como barra negativa à esquerda para impacto visual imediato
    fig_s.add_trace(go.Bar(
        y=cat_syn["category_label"],
        x=-cat_syn["omissao"],
        name="Omissão Crítica (faltando)",
        orientation="h",
        marker_color="#FB7185",
        customdata=cat_syn["omissao"],
        hovertemplate="<b>%{y}</b><br>Termos oficiais esquecidos: %{customdata:.2f} tokens/título<extra></extra>"
    ))

    fig_s.update_layout(barmode="relative")
    apply_editorial_plotly(fig_s, height=450, showlegend=True, margin=dict(l=15, r=15, t=20, b=20))
    fig_s.update_xaxes(title="← Tokens Oficiais Omitidos  |  Tokens Presentes no Título →")
    fig_s.update_yaxes(title="")
    st.plotly_chart(fig_s, use_container_width=True)

with col_bar_guide:
    how_to_read_card("Descrição", [
        "<b>À direita do zero:</b> o que o lojista efetivamente escreveu no título (verde = núcleo oficial; azul = atributos extras; amarelo = SKU; roxo = ruído).",
        "<b>À esquerda do zero (vermelho):</b> o que estava no nome canônico oficial, mas o lojista <b>esqueceu de informar</b>.",
        "<b>Insight prático:</b> categorias com barras azuis longas exigem parser de atributos; barras vermelhas longas indicam títulos incompletos."
    ])

# ==============================================================================
# SEÇÃO 2: AUDITORIA TABULAR DE PRODUTOS MAIS RUÍDOSOS / DIVERSOS
# ==============================================================================
section_header(
    headline="Ranking de Ruído e Divergência Textual por Produto",
    why="Permite filtrar rapidamente quais produtos apresentam a maior fragmentação de escrita entre lojistas.",
    interaction="Use os filtros de categoria e busca por palavra para auditar qualquer fluxo."
)

fc1, fc2 = st.columns([1.2, 1.8])
with fc1:
    cat_f = st.selectbox("Categoria:", ["Todas"] + sorted(clusters["category_label"].unique().tolist()), key="syn_cat_f")
with fc2:
    busca_cl = st.text_input("Buscar produto ou marca:", placeholder="Ex.: iPhone, Bosch, Canon, Samsung...")

tab_cl = clusters[clusters["n_ofertas"] >= 5].copy()
if cat_f != "Todas":
    tab_cl = tab_cl[tab_cl["category_label"] == cat_f]
if busca_cl:
    tab_cl = tab_cl[tab_cl["cluster_label"].str.contains(busca_cl, case=False, na=False)]

tab_cl = tab_cl.sort_values("sim_media", ascending=True).head(60)
st.dataframe(
    tab_cl[["cluster_label", "category_label", "n_ofertas", "n_titulos_uniq", "sim_media", "taxa_omissao_media", "taxa_ruido_media"]].rename(columns={
        "cluster_label": "Produto",
        "category_label": "Categoria",
        "n_ofertas": "Ofertas",
        "n_titulos_uniq": "Títulos Únicos",
        "sim_media": "Fidelidade (JW)",
        "taxa_omissao_media": "Taxa Omissão",
        "taxa_ruido_media": "Taxa Ruído"
    }).style.format({
        "Fidelidade (JW)": "{:.1%}",
        "Taxa Omissão": "{:.1%}",
        "Taxa Ruído": "{:.1%}"
    }),
    use_container_width=True,
    hide_index=True,
    height=300
)

methodology_expander(
    "Regras do Classificador Sintático de Tokens",
    """
    Para cada oferta, comparamos o conjunto de tokens de `product_title` contra o gabarito `cluster_label`:
    1. **Identidade Oficial:** token presente no `cluster_label`.
    2. **Idioma Estrangeiro:** termos não-ingleses mapeados em vocabulário europeu de varejo (ex.: *spacegrau, schwarz, silber, neu, livraison, spedizione*).
    3. **Ruído SEO/Estoque:** jargão operacional que não descreve o produto físico (*in stock, uk spec, free delivery, next day, warranty, clearance*).
    4. **Código SKU/MPN:** token alfanumérico longo (≥ 5 caracteres com letras e dígitos) que não representa unidade de medida padrão (`64gb`, `5.5in`, `4k`).
    5. **Enriquecimento Técnico:** atributos adicionais potencialmente úteis não presentes no nome oficial (cor, polegadas, câmera, conectividade).
    6. **Omissão Crítica:** token presente no `cluster_label` que o lojista deixou de fora do anúncio.
    """
)

chapter_footer(
    takeaway=(
        "A anatomia sintática prova que o caos textual não é aleatório: ele mistura omissões graves de especificação, "
        "poluição operacional de estoque e padrões rígidos de ERP — pista direta para a investigação de clones do próximo capítulo."
    ),
    next_label="Análise de Clones",
    next_page_path="pages/04_forense_clones.py"
)