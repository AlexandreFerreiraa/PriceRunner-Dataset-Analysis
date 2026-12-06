import html
import streamlit as st

def inject_global_css():
    st.markdown("""
    <style>
    @import url("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@600;700&family=JetBrains+Mono:wght@400;600&display=swap");

    html, body, [class*="css"] {
        font-family: "Inter", -apple-system, BlinkMacSystemFont, sans-serif;
    }
    h1, h2, h3, .editorial-title {
        font-family: "Space Grotesk", "Inter", sans-serif !important;
        letter-spacing: -0.02em;
    }
    .block-container {
        padding-top: 1.8rem;
        padding-bottom: 3rem;
        max-width: 1280px;
    }

    /* Hero de capítulo */
    .chapter-hero {
        background: radial-gradient(circle at top right, #1E293B 0%, #0F172A 55%, #0B0F19 100%);
        border: 1px solid #1E293B;
        border-left: 4px solid #38BDF8;
        border-radius: 14px;
        padding: 1.5rem 1.8rem;
        margin-bottom: 1.5rem;
    }
    .chapter-kicker {
        font-size: 0.74rem;
        text-transform: uppercase;
        letter-spacing: 0.12em;
        color: #38BDF8;
        font-weight: 700;
        margin-bottom: 0.35rem;
    }
    .chapter-title {
        font-family: "Space Grotesk", sans-serif;
        font-size: 1.9rem;
        font-weight: 700;
        color: #F8FAFC;
        line-height: 1.2;
        margin: 0 0 0.55rem 0;
    }
    .chapter-subtitle {
        color: #CBD5E1;
        font-size: 0.98rem;
        line-height: 1.55;
        margin: 0;
    }

    /* Cabeçalho de seção com manchete + barra de interação */
    .section-block {
        margin-top: 2rem;
        margin-bottom: 0.9rem;
        border-bottom: 1px solid #1E293B;
        padding-bottom: 0.65rem;
    }
    .section-headline {
        font-family: "Space Grotesk", sans-serif;
        font-size: 1.32rem;
        font-weight: 700;
        color: #F8FAFC;
        margin: 0 0 0.3rem 0;
    }
    .section-why {
        color: #94A3B8;
        font-size: 0.92rem;
        margin: 0 0 0.45rem 0;
        line-height: 1.5;
    }
    .interaction-hint {
        display: inline-block;
        background: #111827;
        border: 1px solid #334155;
        color: #93C5FD;
        font-size: 0.76rem;
        padding: 0.22rem 0.65rem;
        border-radius: 6px;
        font-family: "JetBrains Mono", monospace;
    }

    /* Cartão "Descrição" */
    .read-guide {
        background: #111827;
        border: 1px solid #1F2937;
        border-top: 3px solid #818CF8;
        border-radius: 12px;
        padding: 1.1rem 1.2rem;
        font-size: 0.87rem;
        color: #CBD5E1;
        line-height: 1.55;
    }
    .read-guide-title {
        font-family: "Space Grotesk", sans-serif;
        font-size: 0.92rem;
        font-weight: 700;
        color: #C7D2FE;
        text-transform: uppercase; margin-bottom: 0.65rem;
    }
    .read-guide ul {
        padding-left: 1.1rem;
        margin: 0;
    }
    .read-guide li {
        margin-bottom: 0.5rem;
    }

    /* Callout de insight */
    .insight-box {
        background: rgba(56, 189, 248, 0.08);
        border: 1px solid rgba(56, 189, 248, 0.22);
        border-left: 4px solid #38BDF8;
        border-radius: 0 10px 10px 0;
        padding: 0.9rem 1.15rem;
        margin: 1rem 0;
        color: #E2E8F0;
        font-size: 0.92rem;
        line-height: 1.55;
    }
    .insight-box.warn {
        background: rgba(251, 146, 60, 0.08);
        border-color: rgba(251, 146, 60, 0.25);
        border-left-color: #FB923C;
    }

    /* Cartões de jornada na Home */
    .journey-card {
        background: #111827;
        border: 1px solid #1F2937;
        border-radius: 12px;
        padding: 1rem 1.15rem;
        min-height: 145px;
        margin-bottom: 0.4rem;
    }
    .journey-num {
        font-family: "JetBrains Mono", monospace;
        font-size: 0.72rem;
        color: #38BDF8;
        font-weight: 600;
        text-transform: uppercase;
    }
    .journey-title {
        font-family: "Space Grotesk", sans-serif;
        font-size: 1.05rem;
        font-weight: 700;
        color: #F8FAFC;
        margin: 0.2rem 0 0.4rem 0;
    }
    .journey-desc {
        font-size: 0.84rem;
        color: #94A3B8;
        line-height: 1.45;
    }

    /* Rodapé de transição */
    .chapter-footer-box {
        margin-top: 2.5rem;
        padding: 1.2rem 1.5rem;
    }
    .footer-label {
        font-size: 0.72rem;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        color: #38BDF8;
        font-weight: 700;
        margin-bottom: 0.3rem;
    }

    /* Métricas Streamlit */
    div[data-testid="stMetric"] {
        background: #111827;
        border: 1px solid #1F2937;
        border-top: 3px solid #38BDF8;
        border-radius: 12px;
        padding: 0.85rem 1rem;
    }
    div[data-testid="stMetricValue"] {
        font-family: "Space Grotesk", sans-serif;
        color: #F8FAFC;
    }
    </style>
    """, unsafe_allow_html=True)

def fmt_int(n) -> str:
    return f"{int(round(n)):,}".replace(",", ".")

def fmt_pct(x, dec: int = 1) -> str:
    return f"{x * 100:.{dec}f}%".replace(".", ",")

def fmt_num(x, dec: int = 2) -> str:
    return f"{x:.{dec}f}".replace(".", ",")

def page_hero(kicker: str, title: str, subtitle: str, scope: str = None):
    st.markdown(f"""
    <div class="chapter-hero">
        <div class="chapter-kicker">{html.escape(kicker)}</div>
        <div class="chapter-title">{html.escape(title)}</div>
        <p class="chapter-subtitle">{subtitle}</p>
    </div>
    """, unsafe_allow_html=True)

def section_header(headline: str, why: str, interaction: str):
    st.markdown(f"""
    <div class="section-block">
        <div class="section-headline">{headline}</div>
        <p class="section-why">{why}</p>
        <span class="interaction-hint">Interação: {html.escape(interaction)}</span>
    </div>
    """, unsafe_allow_html=True)

def how_to_read_card(title: str, bullets: list):
    items = "".join(f"<li>{b}</li>" for b in bullets)
    st.markdown(f"""
    <div class="read-guide">
        <div class="read-guide-title">{html.escape(title)}</div>
        <ul>{items}</ul>
    </div>
    """, unsafe_allow_html=True)

def insight_callout(text: str, tone: str = "info"):
    cls = "insight-box warn" if tone == "warn" else "insight-box"
    st.markdown(f'<div class="{cls}">{text}</div>', unsafe_allow_html=True)

def methodology_expander(title: str, body_md: str, formula_latex: str = None):
    with st.expander(f"📐 Metodologia — {title}", expanded=True):
        st.markdown(body_md)
        if formula_latex:
            st.latex(formula_latex)

def chapter_footer(takeaway: str, next_label: str = None, next_page_path: str = None):
    st.markdown("""<div style="margin-top: 2rem;"></div>""", unsafe_allow_html=True)
    if next_label and next_page_path:
        col_sp, col_btn = st.columns([3, 1.5])
        with col_btn:
            st.write("")
            if st.button(f"Próximo: {next_label} →", type="primary", use_container_width=True):
                st.switch_page(next_page_path)