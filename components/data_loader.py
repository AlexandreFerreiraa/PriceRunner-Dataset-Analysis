import json
import os
import numpy as np
import pandas as pd
import streamlit as st

DATA_DIR = "data/processed"

@st.cache_data(show_spinner=False)
def load_table(name: str) -> pd.DataFrame:
    path = os.path.join(DATA_DIR, f"{name}.parquet")
    if not os.path.exists(path):
        raise FileNotFoundError(f"Arquivo não encontrado: {path}. Execute o pipeline da Etapa 1.")
    return pd.read_parquet(path)

@st.cache_data(show_spinner=False)
def load_json(name: str) -> dict:
    path = os.path.join(DATA_DIR, f"{name}.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

@st.cache_data(show_spinner=False)
def load_npy(name: str) -> np.ndarray:
    path = os.path.join(DATA_DIR, f"{name}.npy")
    return np.load(path)

@st.cache_data(show_spinner=False)
def load_category_colors() -> dict:
    return load_json("category_colors")

def apply_editorial_plotly(fig, height: int = 460, showlegend: bool = True, margin: dict = None):
    """Padroniza qualquer gráfico Plotly no tema editorial escuro do aplicativo."""
    m = margin or dict(l=20, r=20, t=42, b=25)
    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#111827",
        font=dict(family="Inter, -apple-system, sans-serif", color="#E2E8F0", size=12),
        title_font=dict(family="Space Grotesk, Inter, sans-serif", color="#F8FAFC", size=16),
        showlegend=showlegend,
        legend=dict(
            bgcolor="rgba(17,24,39,0.75)",
            bordercolor="#1F2937",
            borderwidth=1,
            font=dict(size=11, color="#CBD5E1")
        ),
        hoverlabel=dict(
            bgcolor="#0F172A",
            bordercolor="#38BDF8",
            font_size=12,
            font_family="Inter, sans-serif",
            font_color="#F8FAFC"
        ),
        margin=m
    )
    fig.update_xaxes(gridcolor="#1F2937", zerolinecolor="#334155")
    fig.update_yaxes(gridcolor="#1F2937", zerolinecolor="#334155")
    return fig