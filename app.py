"""
📍 Ubicador de Aulas — CPVU Cochabamba
---------------------------------------
Aplicación Streamlit pensada para usarse desde el celular y PC.

Lee la base de datos desde BD_AulasCPVU_CBBA.xlsx, permite seleccionar un aula
desde un menú inicial y muestra su información junto con accesos directos a
Google Maps:
  - "Ver en Maps"  -> muestra dónde está el bloque/campus.
  - "Cómo llegar"  -> abre la navegación con la ubicación actual del
                      dispositivo como punto de partida.

Ejecutar en local:
    streamlit run app.py
"""

import re
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

# ----------------------------------------------------------------------
# Configuración de la página (layout centrado = ideal para celular)
# ----------------------------------------------------------------------
st.set_page_config(
    page_title="Ubicación de Aulas · CPVU",
    page_icon="🏫",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ----------------------------------------------------------------------
# Estilos responsive: misma app para PC y celular
# ----------------------------------------------------------------------
st.markdown(
    """
    <style>
      .block-container { padding-top: 1.5rem; padding-bottom: 3rem; }
      div.stLinkButton > a { white-space: nowrap; }

      /* En pantallas angostas (celular) las columnas se apilan verticalmente
         y los botones ocupan todo el ancho, para que sean fáciles de tocar. */
      @media (max-width: 480px) {
        div[data-testid="stHorizontalBlock"] {
          flex-wrap: wrap !important;
          gap: 0.5rem !important;
        }
        div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"],
        div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {
          flex: 1 1 100% !important;
          min-width: 100% !important;
        }
        /* Área táctil cómoda (mínimo recomendado: 44 px) */
        div.stLinkButton > a, div.stButton > button {
          min-height: 44px !important;
        }
        h3 { font-size: 1.2rem !important; }
      }
    </style>
    """,
    unsafe_allow_html=True,
)

RUTA_EXCEL = Path(__file__).parent / "BD_AulasCPVU_CBBA.xlsx"
HOJA_EXCEL = "Sheet1"

MODOS_VIAJE = {
    "🚶 A pie": "walking",
    "🚗 Auto": "driving",
    "🚌 Transporte público": "transit",
    "🚲 Bicicleta": "bicycling",
}


# ----------------------------------------------------------------------
# Utilidades y carga de datos
# ----------------------------------------------------------------------
def normalizar_coordenada(valor) -> float:
    """Convierte coordenadas almacenadas sin punto decimal en Excel
    (ej. -17372424052934500 -> -17.3724240529345) a grados decimales estándar.
    Si el valor ya viene en grados decimales (-180 a 180), lo respeta.
    """
    if isinstance(valor, str):
        valor = valor.strip().replace(",", ".")
    numero = float(valor)
    if abs(numero) <= 180:
        return numero

    texto = str(int(round(numero)))
    signo = "-" if texto.startswith("-") else ""
    digitos = texto.lstrip("-")
    return float(f"{signo}{digitos[:2]}.{digitos[2:]}")


def clave_orden_natural(texto: str) -> list:
    """Ordena códigos alfanuméricos de forma natural (M-1, M-2, ..., M-10)."""
    return [
        int(parte) if parte.isdigit() else parte.lower()
        for parte in re.split(r"(\d+)", str(texto).strip())
    ]


@st.cache_data
def cargar_aulas(ruta: Path, mtime: float) -> pd.DataFrame:
    """Lee las aulas desde BD_AulasCPVU_CBBA.xlsx y normaliza sus coordenadas."""
    df = pd.read_excel(ruta, sheet_name=HOJA_EXCEL, engine="openpyxl")
    df.columns = [str(c).strip() for c in df.columns]

    for col in ("AULA", "Sede", "Campus", "Bloque"):
        df[col] = df[col].astype(str).str.strip()

    df["lat"] = df["Latitud"].apply(normalizar_coordenada)
    df["lon"] = df["Longitud"].apply(normalizar_coordenada)

    df = df.sort_values(
        by="AULA",
        key=lambda col: col.map(clave_orden_natural),
    ).reset_index(drop=True)

    return df


def url_ver_ubicacion(lat: float, lon: float) -> str:
    """URL oficial de Google Maps para VER el punto."""
    return f"https://www.google.com/maps/search/?api=1&query={lat},{lon}"


def url_como_llegar(lat: float, lon: float, modo: str) -> str:
    """URL oficial de Google Maps para NAVEGAR usando la ubicación actual."""
    return (
        "https://www.google.com/maps/dir/?api=1"
        f"&destination={lat},{lon}"
        f"&travelmode={modo}"
    )


# ----------------------------------------------------------------------
# Encabezado y menú inicial de selección
# ----------------------------------------------------------------------
st.title("🏫 Ubicación de Aulas")
st.caption("Selecciona tu aula para ver el campus, bloque y abrir la ruta en Google Maps.")

if not RUTA_EXCEL.exists():
    st.error(f"No se encontró el archivo de datos: `{RUTA_EXCEL.name}`.")
    st.stop()

df_aulas = cargar_aulas(RUTA_EXCEL, RUTA_EXCEL.stat().st_mtime)
lista_aulas = df_aulas["AULA"].tolist()

aula_elegida = st.selectbox(
    "Menú de aulas",
    options=lista_aulas,
    index=None,
    placeholder="🔎 Selecciona o escribe un aula (ej. EA-701, M-10, S-301)…",
)

# ----------------------------------------------------------------------
# Visualización de información del aula elegida
# ----------------------------------------------------------------------
if aula_elegida is None:
    st.info(
        f"Despliega el menú superior o escribe el código de tu aula "
        f"(**{len(lista_aulas)}** aulas disponibles en Cochabamba)."
    )
else:
    fila = df_aulas[df_aulas["AULA"] == aula_elegida].iloc[0]
    lat = float(fila["lat"])
    lon = float(fila["lon"])

    with st.container(border=True):
        st.markdown(f"### Aula {fila['AULA']}")
        st.caption(f"📍 Sede {fila['Sede']}")

        col_info1, col_info2 = st.columns(2)
        with col_info1:
            st.markdown(f"**🏛️ Campus:**  \n{fila['Campus']}")
        with col_info2:
            st.markdown(f"**🏢 Bloque:**  \nBloque {fila['Bloque']}")

        st.divider()

        modo_etiqueta = st.selectbox(
            "Cómo me voy a mover",
            list(MODOS_VIAJE.keys()),
        )
        modo = MODOS_VIAJE[modo_etiqueta]

        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            st.link_button(
                "📍 Ver en Maps",
                url_ver_ubicacion(lat, lon),
                use_container_width=True,
            )
        with col_btn2:
            st.link_button(
                "🧭 Cómo llegar",
                url_como_llegar(lat, lon, modo),
                use_container_width=True,
                type="primary",
            )

        # Vista previa del mapa del aula seleccionada
        if st.toggle("🗺️ Mostrar vista previa del mapa", value=True):
            src = f"https://maps.google.com/maps?q={lat},{lon}&z=17&output=embed"
            if hasattr(st, "iframe"):
                st.iframe(src, height=310)
            else:
                components.iframe(src, height=310, scrolling=False)

with st.expander("🗺️ Ver mapa general de todos los bloques"):
    puntos_unicos = df_aulas[["lat", "lon"]].drop_duplicates()
    st.map(puntos_unicos, zoom=12)

st.divider()
st.caption(
    "💡 En el celular, los botones abren la app de Google Maps. "
    "«Cómo llegar» usa tu ubicación actual como punto de partida."
)
