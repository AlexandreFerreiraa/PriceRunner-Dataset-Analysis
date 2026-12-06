import os
import numpy as np
import pandas as pd
import networkx as nx
from rapidfuzz import fuzz

OUT_DIR = "data/processed"
offers = pd.read_parquet(f"{OUT_DIR}/offers_enriched.parquet")
merchants = pd.read_parquet(f"{OUT_DIR}/merchants_dna.parquet")

# 1. Estruturas rápidas por lojista
m_clusters = offers.groupby("merchant_id")["cluster_id"].apply(set).to_dict()
# Mapeia (merchant_id, cluster_id) -> primeiro título limpo e original
first_offer = offers.drop_duplicates(["merchant_id", "cluster_id"])
title_clean_map = dict(zip(
    zip(first_offer["merchant_id"], first_offer["cluster_id"]),
    first_offer["title_clean"]
))
title_raw_map = dict(zip(
    zip(first_offer["merchant_id"], first_offer["cluster_id"]),
    first_offer["product_title"]
))
cluster_meta = (
    offers.drop_duplicates("cluster_id")
    .set_index("cluster_id")[["cluster_label", "category_label"]]
    .to_dict("index")
)

merchant_ids = sorted(m_clusters.keys())
pair_rows = []

print("Calculando Contenção Assimétrica e Forense de Clones entre os 306 lojistas...")
for i in range(len(merchant_ids)):
    m1 = merchant_ids[i]
    s1 = m_clusters[m1]
    len1 = len(s1)
    for j in range(i + 1, len(merchant_ids)):
        m2 = merchant_ids[j]
        s2 = m_clusters[m2]
        inter = s1.intersection(s2)
        shared = len(inter)
        if shared < 3:
            continue
        len2 = len(s2)
        union = len1 + len2 - shared
        jaccard = shared / union
        cont_1_in_2 = shared / len1  # quanto do catálogo de m1 está coberto por m2 (ameaça de m2 sobre m1)
        cont_2_in_1 = shared / len2  # quanto do catálogo de m2 está coberto por m1 (ameaça de m1 sobre m2)

        # Auditoria de clonagem textual nos produtos compartilhados
        exact_cnt = 0
        near_cnt = 0
        sim_sum = 0.0
        for cid in inter:
            t1 = title_clean_map[(m1, cid)]
            t2 = title_clean_map[(m2, cid)]
            if t1 == t2:
                exact_cnt += 1
                near_cnt += 1
                sim_sum += 100.0
            else:
                r = fuzz.ratio(t1, t2)
                sim_sum += r
                if r >= 95.0:
                    near_cnt += 1

        pair_rows.append({
            "merchant_a": m1,
            "merchant_b": m2,
            "shared_clusters": shared,
            "size_a": len1,
            "size_b": len2,
            "jaccard": jaccard,
            "cont_a_in_b": cont_1_in_2,
            "cont_b_in_a": cont_2_in_1,
            "asymmetry_gap": abs(cont_1_in_2 - cont_2_in_1),
            "n_exact_clones": exact_cnt,
            "n_near_clones": near_cnt,
            "exact_clone_rate": exact_cnt / shared,
            "near_clone_rate": near_cnt / shared,
            "avg_title_sim": sim_sum / shared
        })

pairs_df = pd.DataFrame(pair_rows)

# 2. Exemplos detalhados de clonagem para o Comparador GitHub Diff (Top 60 pares mais suspeitos)
suspect_pairs = (
    pairs_df[pairs_df["n_near_clones"] >= 3]
    .sort_values(["near_clone_rate", "n_near_clones"], ascending=[False, False])
    .head(60)
)
diff_rows = []
for _, row in suspect_pairs.iterrows():
    m1, m2 = int(row["merchant_a"]), int(row["merchant_b"])
    inter = sorted(m_clusters[m1].intersection(m_clusters[m2]))
    scored = []
    for cid in inter:
        t1_c = title_clean_map[(m1, cid)]
        t2_c = title_clean_map[(m2, cid)]
        sc = 100.0 if t1_c == t2_c else fuzz.ratio(t1_c, t2_c)
        scored.append((sc, cid))
    scored.sort(reverse=True)
    for sc, cid in scored[:20]:
        meta = cluster_meta[cid]
        diff_rows.append({
            "merchant_a": m1,
            "merchant_b": m2,
            "cluster_id": cid,
            "cluster_label": meta["cluster_label"],
            "category_label": meta["category_label"],
            "title_a": title_raw_map[(m1, cid)],
            "title_b": title_raw_map[(m2, cid)],
            "sim_score": float(sc),
            "is_exact": title_clean_map[(m1, cid)] == title_clean_map[(m2, cid)]
        })

diff_df = pd.DataFrame(diff_rows)

# 3. Rede de Competição (NetworkX + Comunidades de Louvain + Centralidades)
G = nx.Graph()
for _, m in merchants.iterrows():
    G.add_node(int(m["merchant_id"]))

net_edges = pairs_df[pairs_df["shared_clusters"] >= 5]
for _, e in net_edges.iterrows():
    G.add_edge(
        int(e["merchant_a"]), int(e["merchant_b"]),
        weight=float(e["jaccard"]),
        shared=int(e["shared_clusters"])
    )

# Remove isolados apenas para métricas de comunidade, preservando todos na tabela final
G_active = G.subgraph([n for n, d in G.degree() if d > 0]).copy()
comms = nx.community.louvain_communities(G_active, weight="weight", seed=42)
comm_map = {}
for idx, cset in enumerate(sorted(comms, key=len, reverse=True), start=1):
    for node in cset:
        comm_map[node] = f"Comunidade {idx}"

betw = nx.betweenness_centrality(G_active, normalized=True)
deg = dict(G_active.degree())

# Índice de Ameaça Máxima Recebida e Poder de Pressão por lojista (Davi vs. Golias)
dir_a = pairs_df[["merchant_a", "merchant_b", "shared_clusters", "cont_a_in_b", "cont_b_in_a"]].rename(
    columns={"merchant_a": "merchant_id", "merchant_b": "rival_id", "cont_a_in_b": "ameaca_recebida", "cont_b_in_a": "pressao_exercida"}
)
dir_b = pairs_df[["merchant_b", "merchant_a", "shared_clusters", "cont_b_in_a", "cont_a_in_b"]].rename(
    columns={"merchant_b": "merchant_id", "merchant_a": "rival_id", "cont_b_in_a": "ameaca_recebida", "cont_a_in_b": "pressao_exercida"}
)
asymmetric_long = pd.concat([dir_a, dir_b], ignore_index=True)

asym_summary = (
    asymmetric_long.groupby("merchant_id", as_index=False)
    .agg(
        n_rivais=("rival_id", "nunique"),
        ameaca_max=("ameaca_recebida", "max"),
        pressao_max=("pressao_exercida", "max"),
        ameaca_media_top5=("ameaca_recebida", lambda s: float(s.nlargest(5).mean()))
    )
)

merchants_net = (
    merchants
    .merge(asym_summary, on="merchant_id", how="left")
    .assign(
        comunidade_louvain=lambda d: d["merchant_id"].map(comm_map).fillna("Isolado"),
        betweenness=lambda d: d["merchant_id"].map(betw).fillna(0.0),
        grau_rede=lambda d: d["merchant_id"].map(deg).fillna(0).astype(int)
    )
)
for col in ["n_rivais", "ameaca_max", "pressao_max", "ameaca_media_top5"]:
    merchants_net[col] = merchants_net[col].fillna(0)

# 4. Cesta de Categorias dos Lojistas (Lift, Probabilidade Condicional e Tribos)
basket = pd.crosstab(offers["merchant_id"], offers["category_label"]) > 0
n_m = len(basket)
cats = sorted(basket.columns.tolist())

lift_rows = []
for c1 in cats:
    p1 = basket[c1].mean()
    for c2 in cats:
        p2 = basket[c2].mean()
        both = int((basket[c1] & basket[c2]).sum())
        p_both = both / n_m
        p_c2_given_c1 = both / int(basket[c1].sum()) if basket[c1].sum() > 0 else 0.0
        lift = p_both / (p1 * p2) if (p1 * p2) > 0 else 0.0
        lift_rows.append({
            "cat_origem": c1,
            "cat_destino": c2,
            "lojistas_ambas": both,
            "prob_condicional": p_c2_given_c1,
            "lift": lift
        })
lift_df = pd.DataFrame(lift_rows)

# Assinaturas exatas de portfólio ("Tribos de Varejo")
tribes = (
    offers.groupby("merchant_id")["category_label"]
    .apply(lambda s: " + ".join(sorted(s.unique())))
    .reset_index(name="tribo_categorias")
)
tribes_n = offers.groupby("merchant_id")["category_label"].nunique().reset_index(name="qtd_categorias")
tribes = tribes.merge(tribes_n, on="merchant_id")

tribes_summary = (
    tribes.groupby(["tribo_categorias", "qtd_categorias"], as_index=False)
    .agg(n_lojistas=("merchant_id", "count"))
    .sort_values("n_lojistas", ascending=False)
)

# Salva artefatos
pairs_df.to_parquet(f"{OUT_DIR}/merchant_pairs.parquet", index=False)
diff_df.to_parquet(f"{OUT_DIR}/clones_diff_examples.parquet", index=False)
asymmetric_long.to_parquet(f"{OUT_DIR}/asymmetric_long.parquet", index=False)
merchants_net.to_parquet(f"{OUT_DIR}/merchants_dna.parquet", index=False)
lift_df.to_parquet(f"{OUT_DIR}/category_lift.parquet", index=False)
tribes_summary.to_parquet(f"{OUT_DIR}/category_tribes.parquet", index=False)

print(
    f"[02 OK] Pares com sobreposição >=3: {len(pairs_df):,} | "
    f"Pares suspeitos de clonagem: {len(suspect_pairs)} | "
    f"Comunidades Louvain: {len(comms)} | Tribos distintas: {len(tribes_summary)}"
)