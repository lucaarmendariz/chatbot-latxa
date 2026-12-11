# Latxa ChatBot

Chatbot web en euskera que usa un modelo de **Hugging Face** ejecutado en local con **Ollama**.
Backend en Python (Flask) y front-end en HTML + JavaScript, con respuestas en *streaming* (token a token) e historial de conversación.

```
Navegador (static/)  --mensajes + historial-->  Flask (app.py)  --stream=True-->  Ollama + Latxa (HF)
        ^                                              |
        └──────────── respuesta token a token ─────────┘
```

---

## 1. Modelo elegido

| | |
|---|---|
| Modelo original | [HiTZ/Latxa-Llama-3.1-8B-Instruct](https://huggingface.co/HiTZ/Latxa-Llama-3.1-8B-Instruct) |
| Versión usada | [mradermacher/Latxa-Llama-3.1-8B-Instruct-GGUF](https://huggingface.co/mradermacher/Latxa-Llama-3.1-8B-Instruct-GGUF), cuantización `Q4_K_M` (~4,9 GB) |
| Dónde se ejecuta | En local, con Ollama |

**Por qué este modelo:**

- Es de **HiTZ**, el mismo grupo que hizo `HiTZ/latxa-7b-v1` (el ejemplo de clase), pero en su versión nueva basada en Llama 3.1.
- Es un modelo **Instruct**: está entrenado para seguir instrucciones y conversar. `latxa-7b-v1` es un modelo *base*, que solo continúa texto, así que como chatbot responde peor.
- Habla euskera mucho mejor que un modelo general. Por ejemplo, con `llama3.1` el bot respondía a "Kaixo! Nor zara?" con frases sin sentido en euskera.
- Para ejecutarlo en un PC normal hace falta formato **GGUF** (cuantizado). `Q4_K_M` es el equilibrio habitual entre calidad y memoria: funciona con unos 8 GB de RAM.

## 2. Configuraciones realizadas

### 2.1 Instalar Ollama y descargar el modelo desde Hugging Face

1. Instalar Ollama desde <https://ollama.com/download>.
2. Ollama puede descargar directamente modelos GGUF de Hugging Face con el prefijo `hf.co/`:

```bash
ollama pull hf.co/mradermacher/Latxa-Llama-3.1-8B-Instruct-GGUF:Q4_K_M
ollama run  hf.co/mradermacher/Latxa-Llama-3.1-8B-Instruct-GGUF:Q4_K_M "Kaixo! Nor zara?"
ollama list    # comprobar el nombre exacto del modelo
```

Ollama queda escuchando en `http://localhost:11434` y ofrece una API **compatible con OpenAI** en `/v1`. Por eso se puede usar la misma librería `openai` que en clase.

### 2.2 Variables de entorno (`.env`)

Se copia `.env.example` como `.env`. El `.env` está en `.gitignore`, así que nunca se sube a GitHub.

```ini
API_HOST=ollama
OLLAMA_ENDPOINT=http://localhost:11434/v1
OLLAMA_MODEL=hf.co/mradermacher/Latxa-Llama-3.1-8B-Instruct-GGUF:Q4_K_M
```

Para cambiar de modelo basta con cambiar `OLLAMA_MODEL`: no hay que tocar el código.

### 2.3 `utils.py` → `getModel()`

Como en los ejemplos de clase, `getModel()` devuelve `client, MODEL_NAME`. La parte importante:

```python
client = OpenAI(base_url="http://localhost:11434/v1", api_key="nokey")
model = os.getenv("OLLAMA_MODEL")
```

- `base_url` apunta a Ollama en vez de a OpenAI.
- `api_key="nokey"`: Ollama no pide clave, pero la librería necesita algún valor.
- También incluye otras dos opciones (`API_HOST=huggingface` con `HF_TOKEN` y `API_HOST=github` con `GITHUB_TOKEN`), por si no se puede ejecutar el modelo en local.

### 2.4 Backend: `app.py` (Flask)

- `GET /`: sirve `static/index.html`.
- `GET /info`: devuelve el nombre del modelo, que se muestra en la cabecera de la web.
- `POST /chat/stream`: recibe `{messages, temperature}`, llama al modelo con `stream=True` y devuelve cada trozo como una línea JSON (`application/x-ndjson`):
  ```
  {"content": "Kaixo"}
  {"content": "!"}
  ```

Configuraciones del backend:

| Ajuste | Valor | Para qué |
|---|---|---|
| `MAX_TOKENS` | 512 | Limitar la longitud de cada respuesta (tiempo y coste) |
| `MAX_MESSAGES` | 20 | Enviar solo los últimos 20 mensajes del historial, más el system prompt |
| `temperature` | 0 – 1,5 (por defecto 0,7) | Viene del front-end y se limita a ese rango en el servidor |
| Validación | roles `system/user/assistant` | Rechaza peticiones mal formadas con un error 400 |
| `try/except` | dentro del stream | Si el modelo falla, el usuario recibe un mensaje claro en vez de una respuesta cortada |

### 2.5 Front-end: `static/`

- `index.html`: el chat, el formulario y el panel **Ezarpenak**.
- `chat.js`:
  - Guarda el **historial** (`messages`) y lo envía entero en cada petición, porque el modelo no tiene memoria.
  - Lee el *stream* con `res.body.getReader()` y usa un *buffer* para las líneas que llegan incompletas.
  - Cuando termina, añade la respuesta como mensaje `assistant` al historial.
- `style.css`: el diseño.

### 2.6 Mejoras añadidas

- **System prompt editable** desde la interfaz. Por defecto: *"Laguntzaile atsegina eta zehatza zara. Erantzun beti euskaraz, labur eta argi."*
- **Selector de temperature** (deslizador de 0 a 1,5).
- **Markdown** en las respuestas (listas, código...) con `marked`, saneado con `DOMPurify`.
- Botón **Gelditu** para cortar la respuesta (`AbortController`) y botón **Elkarrizketa berria** para empezar de cero.
- Indicador de "cargando" mientras llega el primer token.

### 2.7 Seguridad

- **Claves solo en el backend**, dentro de `.env`; `.env` está en `.gitignore`. El navegador nunca ve ningún token.
- Los mensajes del usuario se pintan con **`textContent`** (no `innerHTML`), así que no se ejecuta HTML (evita XSS). Las respuestas del bot en Markdown pasan por **DOMPurify** antes de mostrarse.
- **Errores controlados** en el backend (`try/except`) y en el front-end (mensaje en rojo).
- **Coste limitado** con `max_tokens` y el recorte del historial.

## 3. Cómo ejecutarlo

```bash
# 1. Modelo
ollama pull hf.co/mradermacher/Latxa-Llama-3.1-8B-Instruct-GGUF:Q4_K_M

# 2. Entorno y dependencias (yo uso el entorno conda "PIA")
conda activate PIA              # o bien: python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt

# 3. Configuración
cp .env.example .env        # en Windows: copy .env.example .env

# 4. Arrancar
python app.py
```

Abrir <http://127.0.0.1:5000>.

Para probar el backend sin navegador:

```bash
curl -N -X POST http://127.0.0.1:5000/chat/stream -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"Kaixo! Nor zara?"}]}'
```

## 4. Estructura

```
chatbot-latxa/
├── app.py             # Flask: rutas / , /info y /chat/stream
├── utils.py           # getModel(): cliente OpenAI + nombre del modelo
├── requirements.txt   # flask, openai, python-dotenv
├── .env.example       # plantilla de configuración (el .env real no se sube)
├── .gitignore
└── static/
    ├── index.html
    ├── chat.js
    └── style.css
```

## 5. Problemas encontrados

- **El modelo de clase `latxa-7b-v1` no es de chat.** Se eligió su sucesor *Instruct* (`Latxa-Llama-3.1-8B-Instruct`).
- **Los modelos de Hugging Face no se ejecutan tal cual en Ollama.** Hace falta una versión GGUF; se usó la de `mradermacher`.
- **`ModuleNotFoundError: No module named 'flask'` en VS Code.** VS Code usaba otro intérprete de Python (uno gestionado por `uv`, que no deja instalar paquetes con pip). Se solucionó instalando las dependencias en el entorno conda `PIA` y eligiéndolo en VS Code con *Python: Select Interpreter*.
- **La primera respuesta tarda**, porque Ollama tiene que cargar el modelo en memoria. Las siguientes son más rápidas.
