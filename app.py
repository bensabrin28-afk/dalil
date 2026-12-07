import numpy as np
import pandas as pd
import streamlit as st
import folium
from folium.plugins import HeatMap
from streamlit_folium import st_folium

st.set_page_config(page_title="DALIL", layout="wide")
st.title("DALIL – Smart Address Solutions")

@st.cache_data
def charger_adresses():
    return pd.read_csv("data/adresses.csv").dropna(subset=["lat", "lon"])

@st.cache_data
def charger_equipements():
    return pd.read_csv("data/equipements.csv").dropna(subset=["lat", "lon"])

def distance_min(lat1, lon1, lat2, lon2):
    """المسافة (بالمتر) من كل عنوان لأقرب خدمة"""
    R = 6371000
    p1 = np.radians(lat1)[:, None]
    p2 = np.radians(lat2)[None, :]
    dphi = p2 - p1
    dl = np.radians(lon2)[None, :] - np.radians(lon1)[:, None]
    a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    d = 2 * R * np.arcsin(np.sqrt(a))
    return d.min(axis=1)

df = charger_adresses()
eq = charger_equipements()

# --- Filtres ---
st.sidebar.header("Filtres")
choix = st.sidebar.selectbox("Commune", ["Toutes"] + sorted(df["commune"].unique()))
mode = st.sidebar.radio("Affichage des adresses", ["Points", "Heatmap"])

types = sorted(eq["amenity"].unique())
services = st.sidebar.multiselect("Services à afficher", types, default=types)
seuil = st.sidebar.slider("Distance maximale acceptable (m)", 200, 3000, 1000, step=100)

if choix != "Toutes":
    df = df[df["commune"] == choix]

eq = eq[eq["amenity"].isin(services)]

if len(eq) == 0 or len(df) == 0:
    st.warning("Choisis au moins un service et une commune qui contient des adresses.")
    st.stop()

# --- Analyse d'accessibilité ---
df = df.copy()
df["dist"] = distance_min(df["lat"].values, df["lon"].values,
                          eq["lat"].values, eq["lon"].values)
df["couvert"] = df["dist"] <= seuil

# --- Indicateurs ---
c1, c2, c3, c4 = st.columns(4)
c1.metric("Nombre d'adresses", len(df))
c2.metric("Nombre de services", len(eq))
c3.metric("Distance moyenne (m)", int(df["dist"].mean()))
c4.metric("Adresses couvertes", f"{df['couvert'].mean() * 100:.0f} %")

# --- Carte ---
m = folium.Map(location=[df["lat"].mean(), df["lon"].mean()], zoom_start=14)

if mode == "Points":
    for _, r in df.iterrows():
        folium.CircleMarker(
            [r["lat"], r["lon"]],
            radius=3,
            color="blue" if r["couvert"] else "black",
            popup=f"Adresse {r['id']} - service à {int(r['dist'])} m",
        ).add_to(m)
else:
    HeatMap(df[["lat", "lon"]].values.tolist()).add_to(m)

couleurs = {"school": "green", "hospital": "red", "clinic": "orange", "pharmacy": "purple"}
for _, r in eq.iterrows():
    nom = r["name"] if pd.notna(r["name"]) else r["amenity"]
    folium.CircleMarker(
        [r["lat"], r["lon"]],
        radius=6,
        color=couleurs.get(r["amenity"], "gray"),
        fill=True,
        popup=f"{nom} ({r['amenity']})",
    ).add_to(m)

st_folium(m, width=1100, height=600)

st.caption("Points bleus = adresses couvertes. Points noirs = adresses trop éloignées d'un service. Distance à vol d'oiseau.")