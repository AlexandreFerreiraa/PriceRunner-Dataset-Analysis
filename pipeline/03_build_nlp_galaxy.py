import os, json
import numpy as np
import pandas as pd
import torch
from sentence_transformers import SentenceTransformer
import umap
from sklearn.neighbors import NearestNeighbors
import datamapplot

OUT_DIR = "data/processed"
MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

offers = pd.read_parquet(f"{OUT_DIR}/offers_enriched.parquet")
clusters = pd.read_parquet(f"{OUT_DIR}/clusters_enriched.parquet")

# Paleta editorial fixa de 10 cores (compartilhada por todo o app)
PALETA_HEX = [
    "#38BDF8", "#818CF8", "#C084FC", "#F472B6", "#FB7185",
    "#FB923C", "#FACC15", "#4ADE80", "#2DD4BF", "#94A3B8"
]
cats_ordenadas = offers["category_label"].value_counts().index.tolist()
COLOR_MAP = {cat: PALETA_HEX[i % len(PALETA_HEX)] for i, cat in enumerate(cats_ordenadas)}

with open(f"{OUT_DIR}/category_colors.json", "w", encoding="utf-8") as f:
    json.dump(COLOR_MAP, f, ensure_ascii=False, indent=2)

# 1. Embeddings Neurais Multilíngues (35.311 títulos)
device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"Carregando modelo neural ({MODEL_NAME}) em {device}...")
model = SentenceTransformer(MODEL_NAME, device=device)

titles = offers["product_title"].astype(str).tolist()
print(f"Gerando embeddings para {len(titles):,} títulos...")
emb = model.encode(
    titles,
    batch_size=256,
    show_progress_bar=True,
    normalize_embeddings=True,
    convert_to_numpy=True
).astype(np.float32)

# 2. Projeção UMAP 2D para a Galáxia Semântica
print("Calculando projeção UMAP 2D (35.311 pontos)...")
reducer = umap.UMAP(
    n_neighbors=25,
    min_dist=0.12,
    n_components=2,
    metric="cosine",
    random_state=42,
    verbose=False
)
coords = reducer.fit_transform(emb).astype(np.float32)

galaxy_df = offers[[
    "product_id", "cluster_id", "cluster_label", "category_label",
    "brand", "merchant_id", "product_title", "sim_jw", "cluster_n_lojistas"
]].copy()
galaxy_df["umap_x"] = coords[:, 0]
galaxy_df["umap_y"] = coords[:, 1]
galaxy_df.to_parquet(f"{OUT_DIR}/galaxy_umap.parquet", index=False)

# 3. Pré-renderização da Galáxia Semântica em WebGL com DataMapPlot
print("Gerando HTML interativo WebGL (DataMapPlot)...")
hover_txt = (
    "[" + galaxy_df["category_label"] + "] " +
    galaxy_df["product_title"] + " | Cluster: " +
    galaxy_df["cluster_label"] + " | Lojista #" +
    galaxy_df["merchant_id"].astype(str)
).tolist()

try:
    fig_dmp = datamapplot.create_interactive_plot(
        coords,
        galaxy_df["category_label"].values,
        hover_text=hover_txt,
        enable_search=True,
        darkmode=True,
        color_label_text=True,
        palette_hue_shift=0.0,
        colormaps=None,
        title="Constelação Semântica",
        sub_title="Embeddings Neurais Multilíngues (MiniLM-L12) + UMAP | Use a busca para localizar termos",
        initial_zoom_fraction=0.95
    )
    fig_dmp.save(f"{OUT_DIR}/galaxy_datamap.html")
    print("DataMapPlot salvo com sucesso em data/processed/galaxy_datamap.html!")
except Exception as e:
    print(f"Aviso no DataMapPlot avançado ({e}); tentando modo compatível...")
    try:
        fig_dmp = datamapplot.create_interactive_plot(
            coords,
            galaxy_df["category_label"].values,
            hover_text=hover_txt,
            enable_search=True,
            darkmode=True
        )
        fig_dmp.save(f"{OUT_DIR}/galaxy_datamap.html")
        print("DataMapPlot salvo em modo compatível!")
    except Exception as e2:
        print(f"Não foi possível gerar DataMapPlot HTML ({e2}); o app usará Plotly WebGL automaticamente.")

# 4. Centróides de Cluster + Mapa de Estresse de Entity Resolution
print("Calculando Mapa de Estresse de Entity Resolution (Camaleões vs. Gêmeos)...")
cluster_ids_ordered = clusters["cluster_id"].values
cid_to_row = {cid: idx for idx, cid in enumerate(cluster_ids_ordered)}

# Agrupa índices das ofertas por cluster_id
grouped_idx = offers.groupby("cluster_id").indices

n_clusters = len(cluster_ids_ordered)
dim = emb.shape[1]
centroids = np.zeros((n_clusters, dim), dtype=np.float32)
intra_disp = np.zeros(n_clusters, dtype=np.float32)
umap_cx = np.zeros(n_clusters, dtype=np.float32)
umap_cy = np.zeros(n_clusters, dtype=np.float32)

for cid, idxs in grouped_idx.items():
    r = cid_to_row[cid]
    vecs = emb[idxs]
    mean_v = vecs.mean(axis=0)
    norm = np.linalg.norm(mean_v)
    c_vec = mean_v / norm if norm > 0 else mean_v
    centroids[r] = c_vec
    # Dispersão intra-cluster = 1 - similaridade média ao centróide (0 = títulos idênticos)
    sims = vecs @ c_vec
    intra_disp[r] = float(1.0 - sims.mean()) if len(idxs) > 1 else 0.0
    umap_cx[r] = float(coords[idxs, 0].mean())
    umap_cy[r] = float(coords[idxs, 1].mean())

# Vizinho mais próximo entre clusters distintos (Risco de Falso Positivo / Gêmeo Confundível)
nn = NearestNeighbors(n_neighbors=2, metric="cosine", n_jobs=-1)
nn.fit(centroids)
dists, indices = nn.kneighbors(centroids)

nn_idx = indices[:, 1]
nn_sim = np.clip(1.0 - dists[:, 1], 0.0, 1.0)

stress_df = clusters.copy()
stress_df["intra_dispersion"] = intra_disp
stress_df["nn_cluster_id"] = clusters["cluster_id"].values[nn_idx]
stress_df["nn_cluster_label"] = clusters["cluster_label"].values[nn_idx]
stress_df["nn_category_label"] = clusters["category_label"].values[nn_idx]
stress_df["nn_similarity"] = nn_sim.astype(np.float32)
stress_df["cross_category_twin"] = stress_df["category_label"] != stress_df["nn_category_label"]
stress_df["umap_x"] = umap_cx
stress_df["umap_y"] = umap_cy

# Classificação diagnóstica dos quadrantes de estresse (para clusters com >= 2 ofertas)
disp_thr = float(stress_df.loc[stress_df["n_ofertas"] >= 2, "intra_dispersion"].quantile(0.75))
sim_thr = float(stress_df["nn_similarity"].quantile(0.75))

def classify_stress(r):
    high_disp = r["intra_dispersion"] >= disp_thr
    high_sim = r["nn_similarity"] >= sim_thr
    if high_disp and high_sim:
        return "Zona Crítica Dupla"
    elif high_disp:
        return "Cluster Camaleão (Risco Falso Negativo)"
    elif high_sim:
        return "Gêmeo Confundível (Risco Falso Positivo)"
    return "Zona Segura"

stress_df["zona_estresse"] = stress_df.apply(classify_stress, axis=1)

# 5. Centróides por Categoria (para projeção rápida no Simulador do Cap. 7)
cat_centroids = []
cat_umap_centers = {}
for cat in cats_ordenadas:
    mask = (offers["category_label"] == cat).values
    mv = emb[mask].mean(axis=0)
    mv = mv / np.linalg.norm(mv)
    cat_centroids.append(mv)
    cat_umap_centers[cat] = [float(coords[mask, 0].mean()), float(coords[mask, 1].mean())]

cat_centroids = np.vstack(cat_centroids).astype(np.float32)

# Salva artefatos neurais
stress_df.to_parquet(f"{OUT_DIR}/stress_map.parquet", index=False)
np.save(f"{OUT_DIR}/cluster_centroids.npy", centroids)
np.save(f"{OUT_DIR}/category_centroids.npy", cat_centroids)

with open(f"{OUT_DIR}/simulator_meta.json", "w", encoding="utf-8") as f:
    json.dump({
        "model_name": MODEL_NAME,
        "categories_ordered": cats_ordenadas,
        "category_umap_centers": cat_umap_centers,
        "disp_threshold_q75": disp_thr,
        "sim_threshold_q75": sim_thr
    }, f, ensure_ascii=False, indent=2)

print(
    f"[03 OK] Centróides salvos: {centroids.shape} | "
    f"Gêmeos inter-categoria: {int(stress_df['cross_category_twin'].sum()):,} | "
    f"Limiar dispersão Q75: {disp_thr:.3f} | Limiar gêmeo Q75: {sim_thr:.3f}"
)