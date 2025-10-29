
import streamlit as st
import pandas as pd
import numpy as np
import pydeck as pdk

st.set_page_config(page_title="Status Bleaching", layout="wide")

st.title("Status Bleaching Terumbu Karang")
st.caption("Input: CSV Kolom wajib: site_id, site_name, lat, lon, severity (1=No Alert, 2=Watch, 3=Warning).")

uploaded = st.file_uploader("Upload CSV", type=["csv"])

def load_sample():
    return pd.DataFrame({
        "site_id": ["ID-01","ID-02","ID-03","ID-04","ID-05","ID-06"],
        "site_name": ["Teluk Penyu","Watu Meja","Pulau Bagu","Western Wandoka","Saboloh Kecil","Lawang Luar"],
        "lat": [-7.717, -8.429, 2.307, -5.300, -8.559, -8.293],
        "lon": [109.034, 112.698, 97.401, 123.521, 119.826, 116.707],
        "severity": [1,1,2,3,2,1],
    })

if uploaded is not None:
    try:
        df = pd.read_csv(uploaded)
    except Exception as e:
        st.error(f"Gagal membaca CSV: {e}")
        st.stop()
else:
    st.warning("Belum ada file di-upload. Menampilkan dataset contoh.")
    df = load_sample()

required = {"site_id","site_name","lat","lon","severity"}
miss = [c for c in required if c not in df.columns]
if miss:
    st.error(f"Kolom wajib hilang: {miss}. Wajib ada: {sorted(list(required))}")
    st.stop()

# pastikan tipe numerik untuk severity
df["severity"] = pd.to_numeric(df["severity"], errors="coerce").astype("Int64")
df = df[df["severity"].isin([1,2,3])].copy()

# pengaturan
with st.sidebar:
    st.header("Pengaturan")
    min_sev = st.selectbox("Minimal severity ditampilkan", [1,2,3], index=0)
    st.markdown("---")
    st.info("Skala: 1 = No Alert • 2 = Watch • 3 = Warning")

rows = []  # array penampung baris yang lolos
for _, r in df.iterrows():
    if int(r["severity"]) >= int(min_sev):  # selection
        rows.append(r)  # array

if not rows:
    st.info("Tidak ada baris setelah filter. Turunkan minimal severity di sidebar.")
    st.stop()

df_f = pd.DataFrame(rows).reset_index(drop=True)

def to_level(s: int) -> str:
    if s == 1:
        return "No Alert"
    elif s == 2:
        return "Watch"
    else:
        return "Warning"

level_list = []      # array
color_list = []      # array
radius_list = []     # array
for s in df_f["severity"]:   # repetition
    # selection untuk tiap elemen
    if s == 1:
        level_list.append("No Alert")
        color_list.append([0, 160, 255])
        radius_list.append(12000)
    elif s == 2:
        level_list.append("Watch")
        color_list.append([255, 170, 0])
        radius_list.append(18000)
    else:
        level_list.append("Warning")
        color_list.append([220, 0, 0])
        radius_list.append(24000)

df_f["level"] = level_list
df_f["color"] = color_list
df_f["radius"] = radius_list

dist = {1:0, 2:0, 3:0}
for s in df_f["severity"]:
    dist[int(s)] = dist.get(int(s), 0) + 1

c1, c2, c3 = st.columns(3)
c1.metric("Total lokasi", len(df_f))
c2.metric("Severity minimum", str(min_sev))
c3.metric("Distribusi 1/2/3", f"{dist.get(1,0)}/{dist.get(2,0)}/{dist.get(3,0)}")

st.markdown("### Tabel Status Lokasi")
cols = ["site_id","site_name","lat","lon","severity","level"]
st.dataframe(df_f[cols].sort_values(["severity","site_name"]), use_container_width=True)

st.markdown("### Jumlah Lokasi per Severity")
bar_df = pd.DataFrame({
    "level": ["No Alert","Watch","Warning"],
    "count": [dist.get(1,0), dist.get(2,0), dist.get(3,0)]
})
bar_df = bar_df.set_index("level")
st.bar_chart(bar_df["count"])

st.markdown("### Peta Lokasi")
layer = pdk.Layer(
    "ScatterplotLayer",
    data=df_f,
    get_position='[lon, lat]',
    get_fill_color='color',
    get_radius='radius',
    pickable=True,
    opacity=0.6
)
view_state = pdk.ViewState(
    latitude=float(df_f["lat"].mean()),
    longitude=float(df_f["lon"].mean()),
    zoom=4
)
tooltip = {"text": "Lokasi: {site_name}\nSeverity: {severity} ({level})"}
st.pydeck_chart(pdk.Deck(layers=[layer], initial_view_state=view_state, tooltip=tooltip))

st.markdown("### Unduh Data (setelah filter)")
csv = df_f[cols].to_csv(index=False)
st.download_button("Download CSV", data=csv, file_name="severity_filtered.csv", mime="text/csv")