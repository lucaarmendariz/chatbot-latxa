import json

from flask import Flask, Response, jsonify, request

import utils

app = Flask(__name__, static_folder="static", static_url_path="")

client, MODEL_NAME = utils.getModel()

# Límites para controlar el coste y el tamaño de las peticiones
MAX_MESSAGES = 20        # solo se envían los últimos N mensajes del historial
MAX_TOKENS = 512         # longitud máxima de cada respuesta
ALLOWED_ROLES = {"system", "user", "assistant"}


def clean_messages(raw):
    """Valida la lista que llega del navegador y recorta el historial."""
    if not isinstance(raw, list) or not raw:
        raise ValueError("'messages' debe ser una lista no vacía")
    msgs = []
    for m in raw:
        if not isinstance(m, dict) or m.get("role") not in ALLOWED_ROLES:
            raise ValueError("mensaje con formato incorrecto")
        msgs.append({"role": m["role"], "content": str(m.get("content", ""))})
    # Mantener el system prompt (si lo hay) y los últimos mensajes
    system = [m for m in msgs if m["role"] == "system"][:1]
    rest = [m for m in msgs if m["role"] != "system"][-MAX_MESSAGES:]
    return system + rest


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.get("/info")
def info():
    """El front-end muestra qué modelo se está usando."""
    return jsonify({"model": MODEL_NAME})


@app.post("/chat/stream")
def chat_stream():
    data = request.get_json(silent=True) or {}
    try:
        messages = clean_messages(data.get("messages"))
        temperature = min(max(float(data.get("temperature", 0.7)), 0.0), 1.5)
    except (ValueError, TypeError) as e:
        return jsonify({"error": str(e)}), 400

    def generate():
        try:
            stream = client.chat.completions.create(
                model=MODEL_NAME,
                messages=messages,
                temperature=temperature,
                max_tokens=MAX_TOKENS,
                stream=True,
            )
            for event in stream:
                if event.choices and event.choices[0].delta.content:
                    yield json.dumps({"content": event.choices[0].delta.content}) + "\n"
        except Exception as e:  # el error llega al usuario como mensaje claro
            app.logger.exception("Error llamando al modelo")
            yield json.dumps({"error": f"No se pudo obtener respuesta del modelo ({type(e).__name__})."}) + "\n"

    return Response(generate(), mimetype="application/x-ndjson")


if __name__ == "__main__":
    app.run(debug=True)
