import os, re, json
import numpy as np
import pandas as pd
from rapidfuzz.distance import JaroWinkler

RAW_PATH = "data/raw/pricerunner_aggregate.csv"
OUT_DIR = "data/processed"
os.makedirs(OUT_DIR, exist_ok=True)

# 1. Leitura segura removendo espaços em branco dos cabeçalhos
df = pd.read_csv(RAW_PATH, dtype=str)
df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

for col in df.columns:
    df[col] = df[col].astype(str).str.strip()

df["product_id"] = df["product_id"].astype(int)
df["merchant_id"] = df["merchant_id"].astype(int)
df["cluster_id"] = df["cluster_id"].astype(int)
df["category_id"] = df["category_id"].astype(int)

# 2. Extração e padronização de Marcas a partir do Cluster Label
MULTI_BRANDS = [
    "western digital", "hewlett packard", "fisher & paykel", "fisher paykel",
    "russell hobbs", "hotpoint ariston", "de dietrich", "bang & olufsen",
    "range master", "white knight", "ice king", "black & decker"
]
UPPER_BRANDS = {
    "lg", "hp", "aeg", "amd", "jbl", "msi", "aoc", "cda", "htc", "ibm",
    "nec", "jvc", "tcl", "zte", "b&o", "ge", "smeg"
}
BRAND_ALIASES = {
    "iphone": "Apple", "ipad": "Apple", "macbook": "Apple",
    "galaxy": "Samsung", "hewlett": "HP", "hewlett packard": "HP",
    "range master": "Rangemaster", "fisher paykel": "Fisher & Paykel",
    "ice king": "Iceking", "hotpoint ariston": "Hotpoint"
}

def extract_brand(label: str) -> str:
    low = re.sub(r"\s+", " ", str(label).lower()).strip()
    for mb in MULTI_BRANDS:
        if low.startswith(mb + " ") or low == mb:
            return BRAND_ALIASES.get(mb, mb.title())
    tok = re.split(r"[\s\-/]+", low)[0] if low else "Desconhecida"
    if tok in BRAND_ALIASES:
        return BRAND_ALIASES[tok]
    if tok in UPPER_BRANDS:
        return tok.upper()
    return tok.title() if tok else "Desconhecida"

df["brand"] = df["cluster_label"].map(extract_brand)

# 3. Raio-X Sintático dos Títulos (5 classes de tokens)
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

def tokenize(text: str):
    return re.findall(r"[a-z0-9\+\./-]+", str(text).lower())

def is_sku_token(tok: str) -> bool:
    if len(tok) < 5:
        return False
    if UNIT_PATTERN.match(tok):
        return False
    has_alpha = any(c.isalpha() for c in tok)
    has_digit = any(c.isdigit() for c in tok)
    if not (has_alpha and has_digit):
        return False
    # Exclui palavras comuns com dígito simples tipo "4k" já tratadas, exige padrão técnico
    if "/" in tok or "-" in tok or sum(c.isdigit() for c in tok) >= 2:
        return True
    return len(tok) >= 6

def analyze_offer(title: str, cluster_label: str):
    t_clean = re.sub(r"\s+", " ", str(title).lower()).strip()
    c_clean = re.sub(r"\s+", " ", str(cluster_label).lower()).strip()
    sim_jw = JaroWinkler.normalized_similarity(t_clean, c_clean)

    t_toks = tokenize(t_clean)
    c_toks = tokenize(c_clean)
    c_set = set(c_toks)
    t_set = set(t_toks)

    n_ident, n_sku, n_ruido, n_foreign, n_spec = 0, 0, 0, 0, 0
    sku_first_pos = -1

    for idx, tok in enumerate(t_toks):
        if tok in c_set:
            n_ident += 1
        elif tok in FOREIGN_WORDS:
            n_ruido += 1
            n_foreign += 1
        elif tok in NOISE_STOCK:
            n_ruido += 1
        elif is_sku_token(tok):
            n_sku += 1
            if sku_first_pos == -1:
                sku_first_pos = idx
        else:
            n_spec += 1

    omitted = [tok for tok in c_toks if tok not in t_set]
    n_omissao = len(omitted)
    n_words = len(t_toks)
    n_nums = sum(1 for tok in t_toks if any(ch.isdigit() for ch in tok))

    return (
        t_clean, c_clean, len(t_clean), n_words, n_nums,
        n_nums / n_words if n_words else 0.0,
        sim_jw,
        n_ident, n_omissao, n_spec, n_sku, n_ruido, n_foreign,
        n_ident / len(c_toks) if c_toks else 1.0,
        n_omissao / len(c_toks) if c_toks else 0.0,
        n_ruido / n_words if n_words else 0.0,
        sku_first_pos,
        " | ".join(omitted[:6])
    )

print("Executando Análise Textual de Vendas nas 35.311 ofertas...")
results = [analyze_offer(t, c) for t, c in zip(df["product_title"], df["cluster_label"])]
cols_new = [
    "title_clean", "cluster_clean", "title_chars", "title_words", "num_tokens",
    "num_density", "sim_jw",
    "tok_identidade", "tok_omissao", "tok_spec_extra", "tok_sku", "tok_ruido", "tok_estrangeiro",
    "taxa_preservacao", "taxa_omissao", "taxa_ruido", "sku_first_pos", "tokens_omitidos"
]
df_feat = pd.DataFrame(results, columns=cols_new)
offers = pd.concat([df.reset_index(drop=True), df_feat], axis=1)

# 4. Tabela de Clusters (Produtos Canônicos) + Detector de Colisão de Rótulo
label_counts = offers.groupby("cluster_label")["cluster_id"].nunique().rename("ids_por_rotulo")

clusters = (
    offers.groupby(["cluster_id", "cluster_label", "category_label", "brand"], as_index=False)
    .agg(
        n_ofertas=("product_id", "count"),
        n_lojistas=("merchant_id", "nunique"),
        n_titulos_uniq=("title_clean", "nunique"),
        sim_media=("sim_jw", "mean"),
        palavras_media=("title_words", "mean"),
        taxa_omissao_media=("taxa_omissao", "mean"),
        taxa_ruido_media=("taxa_ruido", "mean"),
        pct_com_sku=("tok_sku", lambda s: (s > 0).mean())
    )
    .merge(label_counts, on="cluster_label", how="left")
)
clusters["label_collision"] = clusters["ids_por_rotulo"] > 1
clusters["diversidade_titulos"] = clusters["n_titulos_uniq"] / clusters["n_ofertas"]

# Adiciona competição do cluster de volta na tabela de ofertas
offers = offers.merge(
    clusters[["cluster_id", "n_lojistas", "n_ofertas", "label_collision"]].rename(
        columns={"n_lojistas": "cluster_n_lojistas", "n_ofertas": "cluster_n_ofertas"}
    ),
    on="cluster_id", how="left"
)

# 5. DNA dos Lojistas (Entropia de Shannon + Maturidade Sintática + Estilometria de ERP)
cat_dist = offers.groupby(["merchant_id", "category_label"]).size().reset_index(name="n")
cat_dist["p"] = cat_dist["n"] / cat_dist.groupby("merchant_id")["n"].transform("sum")

entropia_df = (
    cat_dist.groupby("merchant_id", as_index=False)
    .agg(
        n_categorias=("category_label", "nunique"),
        entropia_shannon=("p", lambda p: float(-(p * np.log2(p)).sum()))
    )
)
cat_lider = (
    cat_dist.sort_values(["merchant_id", "n"], ascending=[True, False])
    .drop_duplicates("merchant_id")[["merchant_id", "category_label"]]
    .rename(columns={"category_label": "cat_principal"})
)

merchants = (
    offers.groupby("merchant_id", as_index=False)
    .agg(
        n_ofertas=("product_id", "count"),
        n_clusters=("cluster_id", "nunique"),
        n_marcas=("brand", "nunique"),
        sim_media_jw=("sim_jw", "mean"),
        palavras_media=("title_words", "mean"),
        palavras_std=("title_words", "std"),
        taxa_omissao_media=("taxa_omissao", "mean"),
        taxa_ruido_media=("taxa_ruido", "mean"),
        taxa_estrangeiro=("tok_estrangeiro", lambda s: (s > 0).mean()),
        taxa_uso_sku=("tok_sku", lambda s: (s > 0).mean()),
        taxa_spec_extra=("tok_spec_extra", lambda s: (s > 0).mean()),
        sku_pos_media=("sku_first_pos", lambda s: float(s[s >= 0].mean()) if (s >= 0).any() else -1.0),
        sku_pos_std=("sku_first_pos", lambda s: float(s[s >= 0].std()) if (s >= 0).sum() > 1 else np.nan),
        pct_monopolio=("cluster_n_lojistas", lambda s: (s == 1).mean())
    )
    .merge(entropia_df, on="merchant_id", how="left")
    .merge(cat_lider, on="merchant_id", how="left")
)

merchants["cv_comprimento"] = (merchants["palavras_std"].fillna(0) / merchants["palavras_media"].clip(lower=1))
# Score de Rigidez de ERP: alto uso de SKU em posição consistente + baixa variação de comprimento
merchants["erp_rigidez_score"] = (
    0.55 * merchants["taxa_uso_sku"] +
    0.25 * (1 / (1 + merchants["sku_pos_std"].fillna(3.0))) * (merchants["taxa_uso_sku"] > 0.1).astype(float) +
    0.20 * (1 - merchants["cv_comprimento"].clip(0, 1))
)

def classify_merchant(row):
    if row["n_categorias"] == 1:
        return "Hiperespecialista (1 cat.)"
    elif row["entropia_shannon"] < 1.2:
        return "Especialista Dominante"
    elif row["entropia_shannon"] < 2.2:
        return "Multivertical"
    return "Mega-Generalista"

merchants["perfil_estrategico"] = merchants.apply(classify_merchant, axis=1)

# 6. Impérios de Marca (Capilaridade vs. Portfólio)
cat_tot_merchants = offers.groupby("category_label")["merchant_id"].nunique().to_dict()
brands_cat = (
    offers.groupby(["brand", "category_label"], as_index=False)
    .agg(
        n_ofertas=("product_id", "count"),
        n_clusters=("cluster_id", "nunique"),
        n_lojistas=("merchant_id", "nunique"),
        sim_media=("sim_jw", "mean")
    )
)
brands_cat["capilaridade_cat"] = brands_cat.apply(
    lambda r: r["n_lojistas"] / cat_tot_merchants[r["category_label"]], axis=1
)

brands = (
    offers.groupby("brand", as_index=False)
    .agg(
        n_ofertas=("product_id", "count"),
        n_clusters=("cluster_id", "nunique"),
        n_lojistas=("merchant_id", "nunique"),
        n_categorias=("category_label", "nunique"),
        ofertas_por_cluster=("product_id", lambda s: len(s)),
        sim_media=("sim_jw", "mean")
    )
)
brands["ofertas_por_cluster"] = brands["n_ofertas"] / brands["n_clusters"]
brands["capilaridade_global"] = brands["n_lojistas"] / offers["merchant_id"].nunique()
brand_main_cat = (
    brands_cat.sort_values(["brand", "n_ofertas"], ascending=[True, False])
    .drop_duplicates("brand")[["brand", "category_label"]]
    .rename(columns={"category_label": "cat_principal"})
)
brands = brands.merge(brand_main_cat, on="brand", how="left")

# 7. Curvas de Lorenz e Índice de Gini por Categoria
lorenz_rows, gini_rows = [], []
for cat, grp in clusters.groupby("category_label"):
    vals = np.sort(grp["n_ofertas"].values)
    n = len(vals)
    cum_x = np.arange(1, n + 1) / n
    cum_y = np.cumsum(vals) / vals.sum()
    # Inclui origem (0,0)
    cx = np.concatenate([[0.0], cum_x])
    cy = np.concatenate([[0.0], cum_y])
    gini = float(1.0 - 2.0 * np.trapezoid(cy, cx)) if hasattr(np, "trapezoid") else float(1.0 - 2.0 * np.trapz(cy, cx))

    gini_rows.append({
        "category_label": cat,
        "gini": gini,
        "n_clusters": n,
        "n_ofertas": int(vals.sum()),
        "pct_monopolio_1_loja": float((grp["n_lojistas"] == 1).mean()),
        "max_ofertas_cluster": int(vals.max()),
        "media_lojistas_cluster": float(grp["n_lojistas"].mean())
    })
    idx_sample = np.unique(np.linspace(0, len(cx) - 1, min(len(cx), 150)).astype(int))
    for i in idx_sample:
        lorenz_rows.append({
            "category_label": cat,
            "cum_clusters": float(cx[i]),
            "cum_ofertas": float(cy[i]),
            "gini": gini
        })

lorenz_df = pd.DataFrame(lorenz_rows)
gini_df = pd.DataFrame(gini_rows).sort_values("gini", ascending=False)

# Salva artefatos
offers.to_parquet(f"{OUT_DIR}/offers_enriched.parquet", index=False)
clusters.to_parquet(f"{OUT_DIR}/clusters_enriched.parquet", index=False)
merchants.to_parquet(f"{OUT_DIR}/merchants_dna.parquet", index=False)
brands.to_parquet(f"{OUT_DIR}/brands_summary.parquet", index=False)
brands_cat.to_parquet(f"{OUT_DIR}/brands_by_category.parquet", index=False)
lorenz_df.to_parquet(f"{OUT_DIR}/lorenz_curves.parquet", index=False)
gini_df.to_parquet(f"{OUT_DIR}/category_gini.parquet", index=False)

print(f"[01 OK] Ofertas: {len(offers):,} | Clusters: {len(clusters):,} | Lojistas: {len(merchants)} | Marcas: {len(brands):,}")