"""Configuración del modelo.

getModel() devuelve (client, MODEL_NAME), igual que en los ejemplos de clase.
Todo se lee del fichero .env para no tener claves ni nombres fijos en el código.
"""
import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

# Valores por defecto: Ollama en local con el modelo Latxa de Hugging Face (GGUF)
DEFAULT_HOST = "ollama"
DEFAULT_OLLAMA_URL = "http://localhost:11434/v1"
DEFAULT_MODEL = "hf.co/mradermacher/Latxa-Llama-3.1-8B-Instruct-GGUF:Q4_K_M"


def getModel():
    host = os.getenv("API_HOST", DEFAULT_HOST).lower()

    if host == "ollama":
        # Ollama expone una API compatible con OpenAI; no necesita clave real.
        client = OpenAI(
            base_url=os.getenv("OLLAMA_ENDPOINT", DEFAULT_OLLAMA_URL),
            api_key="nokey",
        )
        model = os.getenv("OLLAMA_MODEL", DEFAULT_MODEL)

    elif host == "huggingface":
        # Hugging Face Inference Providers (solo si el modelo tiene proveedor).
        client = OpenAI(
            base_url="https://router.huggingface.co/v1",
            api_key=os.environ["HF_TOKEN"],
        )
        model = os.getenv("HF_MODEL", "HiTZ/Latxa-Llama-3.1-8B-Instruct")

    elif host == "github":
        # GitHub Models (gratis con un token personal).
        client = OpenAI(
            base_url="https://models.github.ai/inference",
            api_key=os.environ["GITHUB_TOKEN"],
        )
        model = os.getenv("GITHUB_MODEL", "openai/gpt-4o-mini")

    else:
        raise ValueError(f"API_HOST desconocido: {host}")

    return client, model
