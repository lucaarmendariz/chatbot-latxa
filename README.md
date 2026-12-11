# Latxa ChatBot

Euskarazko web-chatbota, **Hugging Face**-eko eredu bat erabiltzen duena, **Ollama**-rekin lokalean exekutatuta.
Backend-a Python-en (Flask) eta front-end-a HTML + JavaScript-en, erantzunak *streaming* bidez (tokenez token) eta elkarrizketaren historiarekin.

```
Nabigatzailea (static/)  --mezuak + historia-->  Flask (app.py)  --stream=True-->  Ollama + Latxa (HF)
          ^                                             |
          └─────────── erantzuna tokenez token ─────────┘
```

> Gaztelaniazko bertsioa: [README.es.md](README.es.md)

---

## 1. Aukeratutako eredua

| | |
|---|---|
| Jatorrizko eredua | [HiTZ/Latxa-Llama-3.1-8B-Instruct](https://huggingface.co/HiTZ/Latxa-Llama-3.1-8B-Instruct) |
| Erabilitako bertsioa | [mradermacher/Latxa-Llama-3.1-8B-Instruct-GGUF](https://huggingface.co/mradermacher/Latxa-Llama-3.1-8B-Instruct-GGUF), `Q4_K_M` kuantizazioa (~4,9 GB) |
| Non exekutatzen da | Lokalean, Ollama-rekin |

**Zergatik eredu hau:**

- **HiTZ**-ena da, klaseko adibidea (`HiTZ/latxa-7b-v1`) egin zuen talde berarena, baina Llama 3.1-en oinarritutako bertsio berria.
- **Instruct** eredua da: jarraibideak betetzeko eta elkarrizketan aritzeko entrenatuta dago. `latxa-7b-v1` *oinarrizko* eredua (base) da, testua jarraitu besterik ez du egiten, eta chatbot gisa okerrago erantzuten du.
- Eredu orokor batek baino askoz hobeto egiten du euskaraz. Adibidez, `llama3.1`-ekin, "Kaixo! Nor zara?" galderari zentzurik gabeko esaldiekin erantzuten zion.
- Ordenagailu arrunt batean exekutatzeko **GGUF** formatua (kuantizatua) behar da. `Q4_K_M` kalitatearen eta memoriaren arteko oreka ohikoa da: 8 GB RAM inguru nahikoa dira.

## 2. Egindako konfigurazioak

### 2.1 Ollama instalatu eta eredua Hugging Face-tik deskargatu

1. Ollama instalatu: <https://ollama.com/download>.
2. Ollama-k Hugging Face-ko GGUF ereduak zuzenean deskarga ditzake `hf.co/` aurrizkiarekin:

```bash
ollama pull hf.co/mradermacher/Latxa-Llama-3.1-8B-Instruct-GGUF:Q4_K_M
ollama run  hf.co/mradermacher/Latxa-Llama-3.1-8B-Instruct-GGUF:Q4_K_M "Kaixo! Nor zara?"
ollama list    # ereduaren izen zehatza egiaztatzeko
```

Ollama `http://localhost:11434` helbidean geratzen da entzuten, eta **OpenAI-rekin bateragarria** den API bat eskaintzen du `/v1`-en. Horregatik erabil daiteke klasean erabilitako `openai` liburutegi bera.

### 2.2 Ingurune-aldagaiak (`.env`)

`.env.example` fitxategia `.env` izenarekin kopiatzen da. `.env` fitxategia `.gitignore`-n dago, beraz ez da inoiz GitHub-era igotzen.

```ini
API_HOST=ollama
OLLAMA_ENDPOINT=http://localhost:11434/v1
OLLAMA_MODEL=hf.co/mradermacher/Latxa-Llama-3.1-8B-Instruct-GGUF:Q4_K_M
```

Eredua aldatzeko, nahikoa da `OLLAMA_MODEL` aldatzea: ez da kodea ukitu behar.

### 2.3 `utils.py` → `getModel()`

Klaseko adibideetan bezala, `getModel()` funtzioak `client, MODEL_NAME` itzultzen ditu. Zati garrantzitsua:

```python
client = OpenAI(base_url="http://localhost:11434/v1", api_key="nokey")
model = os.getenv("OLLAMA_MODEL")
```

- `base_url`-k Ollama-ra seinalatzen du, OpenAI-ra beharrean.
- `api_key="nokey"`: Ollama-k ez du gakorik eskatzen, baina liburutegiak balioren bat behar du.
- Beste bi aukera ere baditu (`API_HOST=huggingface` `HF_TOKEN`-arekin eta `API_HOST=github` `GITHUB_TOKEN`-arekin), eredua lokalean exekutatu ezin bada.

### 2.4 Backend-a: `app.py` (Flask)

- `GET /`: `static/index.html` itzultzen du.
- `GET /info`: ereduaren izena itzultzen du, webgunearen goiburuan erakusteko.
- `POST /chat/stream`: `{messages, temperature}` jasotzen du, eredua `stream=True`-rekin deitzen du eta zati bakoitza JSON lerro gisa itzultzen du (`application/x-ndjson`):
  ```
  {"content": "Kaixo"}
  {"content": "!"}
  ```

Backend-eko konfigurazioak:

| Ezarpena | Balioa | Zertarako |
|---|---|---|
| `MAX_TOKENS` | 512 | Erantzun bakoitzaren luzera mugatzeko (denbora eta kostua) |
| `MAX_MESSAGES` | 20 | Historiaren azken 20 mezuak bakarrik bidaltzeko, gehi system prompt-a |
| `temperature` | 0 – 1,5 (lehenetsia 0,7) | Front-end-etik dator eta zerbitzarian tarte horretara mugatzen da |
| Balidazioa | `system/user/assistant` rolak | Gaizki osatutako eskaerak 400 errore batekin baztertzen ditu |
| `try/except` | stream-aren barruan | Ereduak huts egiten badu, erabiltzaileak mezu argi bat jasotzen du, erantzun moztu baten ordez |

### 2.5 Front-end-a: `static/`

- `index.html`: txata, formularioa eta **Ezarpenak** panela.
- `chat.js`:
  - **Historia** (`messages`) gordetzen du eta eskaera bakoitzean osorik bidaltzen du, ereduak ez baitu memoriarik.
  - *Stream*-a `res.body.getReader()`-ekin irakurtzen du, eta *buffer* bat erabiltzen du osatu gabe iristen diren lerroetarako.
  - Amaitzean, erantzuna `assistant` mezu gisa gehitzen dio historiari.
- `style.css`: diseinua.

### 2.6 Gehitutako hobekuntzak

- **System prompt editagarria** interfazetik. Lehenetsia: *"Laguntzaile atsegina eta zehatza zara. Erantzun beti euskaraz, labur eta argi."*
- **Temperature hautatzailea** (0tik 1,5era bitarteko graduatzailea).
- **Markdown** erantzunetan (zerrendak, kodea...) `marked`-ekin, `DOMPurify`-rekin garbituta.
- **Gelditu** botoia erantzuna eteteko (`AbortController`) eta **Elkarrizketa berria** botoia hutsetik hasteko.
- "Kargatzen" adierazlea lehen tokena iritsi bitartean.

### 2.7 Segurtasuna

- **Gakoak backend-ean bakarrik**, `.env`-en barruan; `.env` `.gitignore`-n dago. Nabigatzaileak ez du inoiz tokenik ikusten.
- Erabiltzailearen mezuak **`textContent`**-ekin erakusten dira (ez `innerHTML`-rekin), beraz ez da HTMLrik exekutatzen (XSS saihesten da). Bot-aren Markdown erantzunak **DOMPurify**-tik pasatzen dira erakutsi aurretik.
- **Erroreak kontrolatuta** backend-ean (`try/except`) eta front-end-ean (mezu gorria).
- **Kostua mugatuta** `max_tokens`-ekin eta historia moztuz.

## 3. Nola exekutatu

```bash
# 1. Eredua
ollama pull hf.co/mradermacher/Latxa-Llama-3.1-8B-Instruct-GGUF:Q4_K_M

# 2. Ingurunea eta mendekotasunak (nik "PIA" conda ingurunea erabiltzen dut)
conda activate PIA              # edo: python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt

# 3. Konfigurazioa
cp .env.example .env        # Windows-en: copy .env.example .env

# 4. Abiarazi
python app.py
```

Ireki <http://127.0.0.1:5000>.

Backend-a nabigatzailerik gabe probatzeko:

```bash
curl -N -X POST http://127.0.0.1:5000/chat/stream -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"Kaixo! Nor zara?"}]}'
```

## 4. Egitura

```
chatbot-latxa/
├── app.py             # Flask: / , /info eta /chat/stream bideak
├── utils.py           # getModel(): OpenAI bezeroa + ereduaren izena
├── requirements.txt   # flask, openai, python-dotenv
├── .env.example       # konfigurazio-txantiloia (benetako .env ez da igotzen)
├── .gitignore
├── README.md          # dokumentu hau (euskaraz)
├── README.es.md       # gaztelaniazko bertsioa
└── static/
    ├── index.html
    ├── chat.js
    └── style.css
```

## 5. Aurkitutako arazoak

- **Klaseko `latxa-7b-v1` eredua ez da txaterako.** Haren ondorengo *Instruct* bertsioa aukeratu zen (`Latxa-Llama-3.1-8B-Instruct`).
- **Hugging Face-ko ereduak ez dira zuzenean Ollama-n exekutatzen.** GGUF bertsio bat behar da; `mradermacher`-ena erabili zen.
- **`ModuleNotFoundError: No module named 'flask'` VS Code-n.** VS Code beste Python interpretatzaile bat erabiltzen ari zen (`uv`-k kudeatutakoa, pip-ekin paketeak instalatzen uzten ez duena). `PIA` conda ingurunean mendekotasunak instalatuz eta VS Code-n *Python: Select Interpreter*-ekin hura aukeratuz konpondu zen.
- **Lehen erantzunak denbora behar du**, Ollama-k eredua memorian kargatu behar duelako. Hurrengoak azkarragoak dira.
