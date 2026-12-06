import difflib
import html
import re

UNIT_PATTERN = re.compile(
    r"^(\d+(\.\d+)?(gb|tb|mb|kb|mp|ghz|mhz|hz|mm|cm|m|in|inch|kg|g|l|w|kw|v|rpm|db|mah|k|p|g|fps|x)|"
    r"[345]g|a\+{1,3}|ddr[2345]|usb[23]|i[3579]|cat[56]|s\d|g\d)$"
)
NOISE_STOCK = {
    "stock", "instock", "uk", "spec", "specs", "free", "delivery", "shipping",
    "dispatch", "next", "day", "new", "brand", "warranty", "guarantee", "sale",
    "deal", "offer", "vat", "inc", "grade", "refurbished", "used", "genuine",
    "official", "sealed", "boxed", "import", "eu", "price", "cheap", "best",
    "order", "buy", "online", "limited", "edition", "promo", "clearance"
}
FOREIGN_WORDS = {
    "spacegrau", "schwarz", "silber", "weiss", "weiß", "grau", "blau", "rot",
    "goldfarben", "roségold", "rosegold", "mit", "und", "ohne", "für", "fur",
    "fuer", "sofort", "lieferbar", "versand", "neu", "ovp", "garantie", "zoll",
    "noir", "blanc", "gris", "argent", "avec", "pour", "sans", "neuf", "livraison",
    "nero", "bianco", "grigio", "argento", "nuovo", "spedizione", "negro", "blanco"
}

TOKEN_STYLES = {
    "identidade": ("#10B981", "rgba(16,185,129,0.16)", "Identidade Oficial"),
    "spec_extra": ("#38BDF8", "rgba(56,189,248,0.16)", "Enriquecimento Técnico"),
    "sku":        ("#FACC15", "rgba(250,204,21,0.16)", "Código SKU / MPN"),
    "ruido":      ("#C084FC", "rgba(192,132,252,0.18)", "Ruído SEO / Estoque"),
    "estrangeiro":("#F472B6", "rgba(244,114,182,0.20)", "Idioma Estrangeiro"),
    "omissao":    ("#FB7185", "rgba(251,113,133,0.16)", "Omissão Crítica")
}

def tokenize(text: str):
    return re.findall(r"[a-z0-9\+\./-]+", str(text).lower())

def is_sku_token(tok: str) -> bool:
    if len(tok) < 5 or UNIT_PATTERN.match(tok):
        return False
    has_alpha = any(c.isalpha() for c in tok)
    has_digit = any(c.isdigit() for c in tok)
    if not (has_alpha and has_digit):
        return False
    if "/" in tok or "-" in tok or sum(c.isdigit() for c in tok) >= 2:
        return True
    return len(tok) >= 6

def dissect_title(title: str, cluster_label: str = None):
    """Classifica cada token do título e identifica termos oficiais omitidos."""
    t_toks = tokenize(title)
    c_toks = tokenize(cluster_label) if cluster_label else []
    c_set = set(c_toks)
    t_set = set(t_toks)

    annotated = []
    counts = {k: 0 for k in TOKEN_STYLES}

    for tok in t_toks:
        if c_set and tok in c_set:
            cls = "identidade"
        elif tok in FOREIGN_WORDS:
            cls = "estrangeiro"
        elif tok in NOISE_STOCK:
            cls = "ruido"
        elif is_sku_token(tok):
            cls = "sku"
        else:
            cls = "spec_extra"
        annotated.append((tok, cls))
        counts[cls] += 1

    omitted = [tok for tok in c_toks if tok not in t_set]
    counts["omissao"] = len(omitted)
    return annotated, omitted, counts

def render_syntax_legend_html() -> str:
    chips = []
    for key, (fg, bg, label) in TOKEN_STYLES.items():
        strike = "text-decoration:line-through;" if key == "omissao" else ""
        chips.append(
            f'<span style="display:inline-block;margin:0 8px 6px 0;padding:3px 9px;'
            f'border-radius:6px;background:{bg};border:1px solid {fg}55;color:{fg};'
            f'font-size:0.76rem;font-weight:600;{strike}">{label}</span>'
        )
    return f'<div style="margin:6px 0 12px 0;">{"".join(chips)}</div>'

def render_annotated_title_html(title: str, cluster_label: str = None, merchant_id=None) -> str:
    annotated, omitted, _ = dissect_title(title, cluster_label)
    spans = []
    for tok, cls in annotated:
        fg, bg, lbl = TOKEN_STYLES[cls]
        spans.append(
            f'<span title="{lbl}" style="display:inline-block;margin:2px 4px 2px 0;padding:2px 7px;'
            f'border-radius:6px;background:{bg};border:1px solid {fg}55;color:{fg};'
            f'font-family:JetBrains Mono,monospace;font-size:0.84rem;">{html.escape(tok)}</span>'
        )

    omitted_html = ""
    if omitted:
        fg, bg, _ = TOKEN_STYLES["omissao"]
        om_spans = "".join(
            f'<span title="Presente no nome canônico, mas esquecido pelo lojista" '
            f'style="display:inline-block;margin:2px 4px 2px 0;padding:2px 7px;border-radius:6px;'
            f'background:{bg};border:1px dashed {fg};color:{fg};text-decoration:line-through;'
            f'font-family:JetBrains Mono,monospace;font-size:0.82rem;">{html.escape(tok)}</span>'
            for tok in omitted
        )
        omitted_html = (
            f'<div style="margin-top:8px;font-size:0.78rem;color:#FDA4AF;">'
            f'<b>Omissões críticas detectadas:</b> {om_spans}</div>'
        )

    header = ""
    if merchant_id is not None:
        header = f'<div style="font-size:0.76rem;color:#94A3B8;margin-bottom:6px;">Lojista <b>#{merchant_id}</b> • Original: <i>{html.escape(str(title))}</i></div>'

    return (
        f'<div style="background:#0F172A;border:1px solid #1E293B;border-radius:10px;padding:12px 14px;margin-bottom:8px;">'
        f'{header}<div>{"".join(spans)}</div>{omitted_html}</div>'
    )

def render_github_diff_html(title_a: str, title_b: str, label_a: str, label_b: str) -> str:
    """Renderiza comparação lado a lado estilo GitHub Diff destacando texto idêntico vs divergente."""
    toks_a = str(title_a).split()
    toks_b = str(title_b).split()
    sm = difflib.SequenceMatcher(None, [t.lower() for t in toks_a], [t.lower() for t in toks_b])

    out_a, out_b = [], []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        seg_a = html.escape(" ".join(toks_a[i1:i2]))
        seg_b = html.escape(" ".join(toks_b[j1:j2]))
        if tag == "equal":
            out_a.append(f'<span style="background:rgba(16,185,129,0.22);color:#6EE7B7;padding:1px 4px;border-radius:4px;">{seg_a}</span>')
            out_b.append(f'<span style="background:rgba(16,185,129,0.22);color:#6EE7B7;padding:1px 4px;border-radius:4px;">{seg_b}</span>')
        else:
            if seg_a:
                out_a.append(f'<span style="background:rgba(251,113,133,0.22);color:#FDA4AF;padding:1px 4px;border-radius:4px;">{seg_a}</span>')
            if seg_b:
                out_b.append(f'<span style="background:rgba(56,189,248,0.22);color:#7DD3FC;padding:1px 4px;border-radius:4px;">{seg_b}</span>')

    return f"""
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:6px 0 12px 0;">
      <div style="background:#0F172A;border:1px solid #1E293B;border-radius:8px;padding:10px 12px;">
        <div style="font-size:0.74rem;color:#94A3B8;margin-bottom:5px;font-weight:600;">{html.escape(label_a)}</div>
        <div style="font-family:JetBrains Mono,monospace;font-size:0.82rem;line-height:1.6;">{" ".join(out_a)}</div>
      </div>
      <div style="background:#0F172A;border:1px solid #1E293B;border-radius:8px;padding:10px 12px;">
        <div style="font-size:0.74rem;color:#94A3B8;margin-bottom:5px;font-weight:600;">{html.escape(label_b)}</div>
        <div style="font-family:JetBrains Mono,monospace;font-size:0.82rem;line-height:1.6;">{" ".join(out_b)}</div>
      </div>
    </div>
    """