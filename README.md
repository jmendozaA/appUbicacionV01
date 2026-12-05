# Ubicación de Aulas — CPVU Cochabamba

Aplicación web desarrollada en **Streamlit** para consultar la ubicación (campus y bloque) de las aulas del Curso de Preparación para la Vida Universitaria (CPVU) en Cochabamba y abrir la ruta directamente en Google Maps desde el celular o PC.

## Estructura del repositorio

```text
├── .streamlit/
│   └── config.toml           # Configuración del servidor y tema de Streamlit
├── .gitignore                # Exclusión de archivos temporales y entornos virtuales
├── .python-version           # Versión de Python fijada para Render (3.11.11)
├── BD_AulasCPVU_CBBA.xlsx    # Base de datos de aulas, campus, bloques y coordenadas
├── README.md                 # Documentación del proyecto
├── app.py                    # Aplicación principal de Streamlit
├── render.yaml               # Configuración Blueprint para despliegue en Render
└── requirements.txt          # Dependencias de Python
```

## Ejecución local

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Despliegue en Render

1. Subir todos los archivos (incluido `BD_AulasCPVU_CBBA.xlsx`) a un repositorio en GitHub.
2. En [Render](https://dashboard.render.com/), crear un nuevo **Web Service** conectado al repositorio.
3. Configurar los comandos:
   - **Build Command:** `pip install --upgrade pip && pip install -r requirements.txt`
   - **Start Command:** `streamlit run app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true`
4. Hacer clic en **Deploy Web Service**.
