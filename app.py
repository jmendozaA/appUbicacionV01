"""
📍 Ubicador de Aulas — CPVU Cochabamba
---------------------------------------
Aplicación Streamlit con validación previa de correo electrónico contra
`correosCPVU.xlsx` y consulta de ubicación de aulas desde
`BD_AulasCPVU_CBBA.xlsx`.

Ejecutar en local:
    streamlit run app.py
"""

import re
from pathlib import Path

import pandas as pd
import streamlit as st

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

BASE_DIR = Path(__file__).parent
RUTA_EXCEL_CORREOS = BASE_DIR / "correosCPVU.xlsx"
HOJA_EXCEL_CORREOS = "Hoja1"

RUTA_EXCEL_AULAS = BASE_DIR / "BD_AulasCPVU_CBBA.xlsx"
HOJA_EXCEL_AULAS = "Sheet1"

MODOS_VIAJE = {
    "🚶 A pie": "walking",
    "🚗 Auto": "driving",
    "🚌 Transporte público": "transit",
    "🚲 Bicicleta": "bicycling",
}


# ----------------------------------------------------------------------
# Utilidades y carga de datos
# ----------------------------------------------------------------------
def normalizar_correo(correo: str) -> str:
    """Elimina espacios y convierte a minúsculas para comparar sin errores."""
    return str(correo).strip().lower()


@st.cache_data
def cargar_correos_autorizados(ruta: Path, mtime: float) -> set[str]:
    """Lee la lista de correos habilitados desde correosCPVU.xlsx."""
    df = pd.read_excel(ruta, sheet_name=HOJA_EXCEL_CORREOS, engine="openpyxl")
    df.columns = [str(c).strip() for c in df.columns]

    col_correo = next(
        (c for c in df.columns if "correo" in c.lower() or "mail" in c.lower()),
        df.columns[0],
    )

    correos = (
        df[col_correo]
        .dropna()
        .astype(str)
        .map(normalizar_correo)
    )
    return {c for c in correos if c and "@" in c}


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
    df = pd.read_excel(ruta, sheet_name=HOJA_EXCEL_AULAS, engine="openpyxl")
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
# Pantalla 1: Validación de acceso por correo electrónico
# ----------------------------------------------------------------------
def pantalla_acceso() -> None:
    st.title("🏫 Ubicación de Aulas · CPVU")
    st.caption("Ingresa tu correo electrónico registrado para consultar tu aula.")

    if not RUTA_EXCEL_CORREOS.exists():
        st.error(f"No se encontró la base de datos de correos: `{RUTA_EXCEL_CORREOS.name}`.")
        st.stop()

    correos_validos = cargar_correos_autorizados(
        RUTA_EXCEL_CORREOS, RUTA_EXCEL_CORREOS.stat().st_mtime
    )

    with st.container(border=True):
        st.markdown("### 🔐 Verificación de ingreso")
        with st.form("form_validacion_correo", clear_on_submit=False):
            correo_ingresado = st.text_input(
                "Correo electrónico",
                placeholder="ejemplo@gmail.com",
                autocomplete="email",
            )
            enviado = st.form_submit_button(
                "Ingresar",
                type="primary",
                use_container_width=True,
            )

        if enviado:
            correo_limpio = normalizar_correo(correo_ingresado)
            if not correo_limpio:
                st.warning("Por favor, escribe tu correo electrónico.")
            elif correo_limpio in correos_validos:
                st.session_state["correo_autenticado"] = correo_limpio
                st.rerun()
            else:
                st.error(
                    "El correo ingresado no figura en la lista habilitada del CPVU. "
                    "Verifica que esté escrito correctamente."
                )


# ----------------------------------------------------------------------
# Pantalla 2: Consulta de aulas (solo usuarios validados)
# ----------------------------------------------------------------------
def pantalla_consulta_aulas() -> None:
    col_titulo, col_salir = st.columns([4, 1])
    with col_titulo:
        st.title("🏫 Ubicación de Aulas")
    with col_salir:
        st.write("")
        if st.button("Salir", use_container_width=True):
            st.session_state.pop("correo_autenticado", None)
            st.rerun()

    st.caption(
        f"👤 Acceso verificado: **{st.session_state['correo_autenticado']}**  ·  "
        "Selecciona tu aula para ver el campus, bloque y ruta."
    )

    if not RUTA_EXCEL_AULAS.exists():
        st.error(f"No se encontró el archivo de datos: `{RUTA_EXCEL_AULAS.name}`.")
        st.stop()

    df_aulas = cargar_aulas(RUTA_EXCEL_AULAS, RUTA_EXCEL_AULAS.stat().st_mtime)
    lista_aulas = df_aulas["AULA"].tolist()

    aula_elegida = st.selectbox(
        "Menú de aulas",
        options=lista_aulas,
        index=None,
        placeholder="🔎 Selecciona o escribe un aula (ej. EA-701, M-10, S-301)…",
    )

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

            # Vista previa ligera compatible con navegadores móviles
            if st.toggle("🗺️ Mostrar vista previa del mapa", value=False):
                df_punto = pd.DataFrame({"lat": [lat], "lon": [lon]})
                st.map(df_punto, zoom=16)

    with st.expander("🗺️ Ver mapa general de todos los bloques"):
        puntos_unicos = df_aulas[["lat", "lon"]].drop_duplicates()
        st.map(puntos_unicos, zoom=12)

    st.divider()
    st.caption(
        "💡 En el celular, los botones abren la app de Google Maps. "
        "«Cómo llegar» usa tu ubicación actual como punto de partida."
    )


# ----------------------------------------------------------------------
# Controlador de flujo entre pantallas
# ----------------------------------------------------------------------
if "correo_autenticado" not in st.session_state:
    pantalla_acceso()
else:
    pantalla_consulta_aulas()