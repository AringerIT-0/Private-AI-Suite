"""Übersetzt Anfragen von Open WebUI und Presenton in das Format von Opper und Melious.

  /opper/audio/transcriptions   Diktat   -> Opper /v3/audio/transcriptions
  /opper/images/generations     Bilder   -> Opper /v3/images
  /melious/images/generations   Bilder   -> Melious (EU), Größe wird angepasst. Fällt Melious aus: Opper
  /melious/embeddings           Dokumente durchsuchbar machen -> Melious. Fällt Melious aus: dasselbe Modell bei Opper
  /folien/images/generations    Bilder für Presenton -> Melious, falls eingerichtet, sonst Opper

Speichert nichts. Der Schlüssel kommt mit jeder Anfrage. Nur für das Ausweichen kennt der Adapter auch den Opper-Schlüssel.
"""
import base64
import hmac
import http.server
import json
import math
import os
import urllib.error
import urllib.request

OPPER = os.environ.get("OPPER_URL", "https://api.opper.ai/v3").rstrip("/")
MELIOUS = os.environ.get("MELIOUS_URL", "https://api.melious.ai/v1").rstrip("/")
E = os.environ.get
MIME = {"mp3": "audio/mpeg", "wav": "audio/wav", "webm": "audio/webm", "ogg": "audio/ogg", "m4a": "audio/mp4", "mp4": "audio/mp4", "flac": "audio/flac"}
LIMIT = 40 * 1024 * 1024
SIZES = {"1024x1024": 1, "1792x1024": 1792 / 1024, "1024x1792": 1024 / 1792}


class Problem(Exception):
    def __init__(self, code, text):
        super().__init__(text)
        self.code, self.text = code, text


def fetch(url, headers=None, data=None, timeout=180):
    body = None if data is None else json.dumps(data).encode()
    request = urllib.request.Request(url, body, {"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read(LIMIT)
    except urllib.error.HTTPError as error:
        raise Problem(error.code, error.read(2000).decode(errors="replace")) from None
    except OSError as error:
        raise Problem(502, f"Anbieter nicht erreichbar: {type(error).__name__}") from None


def transcribe(data, key):
    audio = data.get("input_audio") or {}
    mime = MIME.get(str(audio.get("format", "")).lower())
    if not mime or not audio.get("data"):
        raise Problem(400, "Tonformat unbekannt oder leer. In Open WebUI muss das Anfrageformat JSON eingestellt sein.")
    request = {"model": data["model"], "audio": f"data:{mime};base64,{audio['data']}"}
    if data.get("language"):
        request["language"] = data["language"]
    answer = json.loads(fetch(f"{OPPER}/audio/transcriptions", {"Authorization": f"Bearer {key}"}, request))
    return {"text": answer.get("text", "")}


def opper_image(data, key):
    request = {k: data[k] for k in ("model", "prompt", "n", "size", "quality") if data.get(k) and data[k] != "auto"}
    request["response_format"] = "b64_json"
    return json.loads(fetch(f"{OPPER}/images", {"Authorization": f"Bearer {key}"}, request))


def with_fallback(key, first, second):
    """Erst Melious. Bei Störung, leerem Guthaben oder Sperre Opper. Lehnt Melious den Inhalt ab (400), bleibt es dabei."""
    if not hmac.compare_digest(key.encode(), E("MELIOUS_API_KEY", "").encode()):
        raise Problem(401, "Schlüssel passt nicht zu MELIOUS_API_KEY.")
    try:
        return first()
    except Problem as problem:
        if problem.code == 400 or not E("OPPER_API_KEY"):
            raise
        print(f"HINWEIS: Melious meldet {problem.code}, Opper springt ein", flush=True)
        return second()


def melious_embedding(data, key):
    return with_fallback(key, lambda: json.loads(fetch(f"{MELIOUS}/embeddings", {"Authorization": f"Bearer {key}"}, {**data, "model": "qwen3-embedding-8b"}, 60)),
                         lambda: json.loads(fetch(f"{OPPER}/compat/embeddings", {"Authorization": f"Bearer {E('OPPER_API_KEY')}"}, {**data, "model": E("EMBEDDING_MODEL")}, 60)))


def melious_image(data, key):
    """Melious nimmt nur wenige feste Größen an. Gewählt wird die mit dem ähnlichsten Seitenverhältnis."""
    width, _, height = str(data.get("size") or "").partition("x")
    ratio = int(width) / int(height) if width.isdigit() and height.isdigit() and int(width) and int(height) else 1
    size = min(SIZES, key=lambda name: abs(math.log(SIZES[name] / ratio)))
    request = {"model": data["model"], "prompt": data["prompt"], "n": data.get("n") or 1, "size": size, "response_format": "b64_json", "output_format": "png"}
    limit = 400 if data["model"] == "flux-2-dev" else 90
    return with_fallback(key, lambda: json.loads(fetch(f"{MELIOUS}/images/generations", {"Authorization": f"Bearer {key}"}, request, limit)),
                         lambda: opper_image({**data, "model": E("IMAGE_MODEL")}, E("OPPER_API_KEY")))


def slides_image(data, key):
    model = os.environ.get("FOLIEN_MODELL")
    return melious_image({**data, "model": model}, key) if model else opper_image(data, key)


ROUTES = {"/opper/audio/transcriptions": transcribe, "/opper/images/generations": opper_image, "/melious/images/generations": melious_image,
          "/melious/embeddings": melious_embedding,
          "/folien/images/generations": slides_image}


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 60

    def log_message(self, *_):
        pass

    def reply(self, code, data):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.reply(200 if self.path == "/health" else 404, {"status": self.path == "/health"})

    def do_POST(self):
        try:
            action = ROUTES.get(self.path)
            size = int(self.headers.get("Content-Length") or 0)
            key = (self.headers.get("Authorization") or "").removeprefix("Bearer ").strip()
            if not 0 < size <= LIMIT:
                self.close_connection = True
                raise Problem(413, "Anfrage leer oder zu groß.")
            data = json.loads(self.rfile.read(size))
            if not action:
                raise Problem(404, "Unbekannte Adresse.")
            if not key:
                raise Problem(401, "Schlüssel fehlt.")
            answer, code = action(data, key), 200
        except Problem as problem:
            answer, code = {"error": {"message": problem.text}}, problem.code
        except (KeyError, TypeError, ValueError, AttributeError) as error:
            answer, code = {"error": {"message": f"Ungültige Anfrage oder Antwort: {type(error).__name__}"}}, 400
        print(self.path, code, flush=True)   # nur Adresse und Ergebnis, keine Inhalte
        self.reply(code, answer)


if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8000"))), Handler).serve_forever()
