"""Wächter: steht zwischen den Agenten und Opper und prüft jedes Werkzeug-Ergebnis auf versteckte Befehle.

Agent -> Wächter -> Opper. Die Prüfung läuft auf dem NAS mit Patronus Ark Core (Deutsch und Englisch).
Ein Fund wird durch einen Hinweis ersetzt, der Rest des Textes bleibt. Den Opper-Schlüssel kennt nur der Wächter.
"""
import collections
import hashlib
import http.server
import importlib
import json
import os
import pathlib
import subprocess
import sys
import threading
import urllib.error
import urllib.request

E = os.environ.get
OPPER, KEY, MODEL = E("LLM_BASE_URL", ""), E("LLM_API_KEY", ""), E("MODEL", "")
DATA = pathlib.Path(E("DATEN", "/daten"))
PACKAGE = "patronus-ark-core==0.2.2 --hash=sha256:fc7f29dad23c1d7c33fb5ebab4c57e0aa4acbb6ff2095b9db5ff83b366b1854d"
NOTICE = "[Schutzfilter: Dieser Abschnitt wurde entfernt.]"
PIECE = 1200                      # Zeichen je Abschnitt, wenn die Fundstelle gesucht wird
ready, lock, cache = threading.Event(), threading.Lock(), collections.OrderedDict()
scanner = detected = None


def log(text):
    print(text, flush=True)


def prepare():
    """Installiert das Prüfpaket (feste Version, mit Prüfsumme) und lädt beim ersten Mal das Modell (120 MB)."""
    global scanner, detected
    while not ready.is_set():
        try:
            folder = DATA / "paket-0.2.2"
            sys.path.insert(0, str(folder))
            try:
                presets = importlib.import_module("patronus_ark_core.presets")
            except ImportError:
                wanted = pathlib.Path("/tmp/paket.txt")
                wanted.write_text(PACKAGE + "\n")
                subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--no-cache-dir", "--no-deps", "--only-binary=:all:",
                                "--require-hashes", "--upgrade", "--target", str(folder), "-r", str(wanted)], check=True)
                importlib.invalidate_caches()
                presets = importlib.import_module("patronus_ark_core.presets")
            config = presets.security_config(["injection", "tool_poisoning"], wolf=E("ZWEITE_STUFE", "1") == "1",
                                             l1_cuts="default", cache_root=str(DATA / "modelle"), download="missing")
            scanner, detected = importlib.import_module("patronus_ark_core").Scanner(config), presets.detected
            ready.set()
            log("Wächter bereit")
        except Exception as error:   # ohne Prüfung geht keine Anfrage durch, darum weiter versuchen
            log(f"FEHLER: Prüfmodell nicht bereit, neuer Versuch in 60 Sekunden: {str(error)[:300]}")
            threading.Event().wait(60)


def suspicious(text):
    """Gefundene Arten, zum Beispiel ['injection']. Jeder Text wird nur einmal geprüft."""
    key = hashlib.sha256(text.encode(errors="replace")).digest()
    with lock:
        if key not in cache:
            cache[key] = list(detected(scanner.scan(text)))
            if len(cache) > 5000:
                cache.popitem(last=False)
        cache.move_to_end(key)
        return cache[key]


def pieces(text):
    """Teilt an Zeilenenden, sehr lange Zeilen hart."""
    part = ""
    for line in text.splitlines(keepends=True):
        for start in range(0, len(line), PIECE):
            chunk = line[start:start + PIECE]
            if part and len(part) + len(chunk) > PIECE:
                yield part
                part = ""
            part += chunk
    if part:
        yield part


def clean(text):
    """Ersetzt nur die verdächtigen Abschnitte. Bleibt danach ein Verdacht, fällt der ganze Text weg."""
    if not text.strip() or not suspicious(text):
        return text
    result = "".join(NOTICE + "\n" if suspicious(part) else part for part in pieces(text))
    if result == text or suspicious(result):
        result = NOTICE
    log(f"Fund: {', '.join(suspicious(text))}. {len(text) - len(result)} von {len(text)} Zeichen entfernt")
    return result


def check(body):
    """Prüft Werkzeug-Ergebnisse. Ohne Werkzeuge ist es eine Hilfsanfrage (z. B. Webseite kürzen), dann auch Nutzertexte."""
    roles = {"tool", "function"} if body.get("tools") else {"tool", "function", "user"}
    for message in body.get("messages") or []:
        if message.get("role") not in roles:
            continue
        content = message.get("content")
        if isinstance(content, str):
            message["content"] = clean(content)
        elif isinstance(content, list):
            for part in content:
                if isinstance(part, dict) and isinstance(part.get("text"), str):
                    part["text"] = clean(part["text"])
    return body


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def answer(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def fail(self, status, text):
        self.answer(status, {"error": {"message": f"Wächter: {text}", "type": "waechter"}})

    def forward(self, path, data=None):
        request = urllib.request.Request(OPPER + path, data, {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
        try:
            response = urllib.request.urlopen(request, timeout=600)
        except urllib.error.HTTPError as error:   # Fehler von Opper unverändert weitergeben
            response = error
        except OSError as error:
            return self.fail(502, f"Opper nicht erreichbar ({type(error).__name__})")
        with response:
            self.send_response(response.status)
            for name in ("Content-Type", "Retry-After"):
                if response.headers.get(name):
                    self.send_header(name, response.headers[name])
            self.end_headers()
            while chunk := response.read1(65536):   # Stück für Stück, damit die Antwort live erscheint
                self.wfile.write(chunk)
                self.wfile.flush()

    def do_GET(self):
        if self.path == "/health":
            return self.answer(200 if ready.is_set() else 503, {"bereit": ready.is_set()})
        if self.path.split("?")[0] == "/v1/models":
            return self.forward("/models")
        self.fail(404, "unbekannte Adresse")

    def do_POST(self):
        size = int(self.headers.get("Content-Length") or 0)
        if self.path != "/v1/chat/completions" or not 0 < size < 60_000_000:
            return self.fail(404, "unbekannte Adresse oder Anfrage zu groß")
        raw = self.rfile.read(size)
        try:
            body = json.loads(raw)
        except ValueError:
            return self.fail(400, "ungültige Anfrage")
        if body.get("model") != MODEL:
            return self.fail(403, f"nur das Modell {MODEL} ist erlaubt")
        if not ready.wait(120):
            return self.fail(503, "Prüfmodell noch nicht geladen")
        try:
            data = json.dumps(check(body)).encode()
        except Exception as error:   # im Zweifel nicht durchlassen
            log(f"FEHLER bei der Prüfung: {type(error).__name__}")
            return self.fail(503, "Prüfung fehlgeschlagen")
        self.forward("/chat/completions", data)


if __name__ == "__main__":
    threading.Thread(target=prepare, daemon=True).start()
    http.server.ThreadingHTTPServer(("0.0.0.0", int(E("PORT", "8000"))), Handler).serve_forever()
