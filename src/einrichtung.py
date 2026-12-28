"""Automatische Einrichtung. Läuft bei jedem Deploy in zwei kurzlebigen Containern:

  start   legt Ordner an und erzeugt fehlende interne Schlüssel
  haupt   richtet Presenton und Open WebUI über ihre Schnittstellen ein

Jeder Bereich wird genau einmal eingerichtet und dann in /keys/stand.json abgehakt. Was du danach in der
Oberfläche änderst, bleibt. ZURUECKSETZEN=router,sprache richtet die genannten Bereiche neu ein.
"""
import json
import os
import pathlib
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

E = os.environ.get
WEBUI, PRESENTON = E("WEBUI", "http://open-webui:8080"), E("PRESENTON", "http://presenton:80")
OPPER, KEY, MODEL, SPARE = E("LLM_BASE_URL", ""), E("LLM_API_KEY", ""), E("MODEL", ""), E("SPARE_MODEL", "")
KEYS = pathlib.Path(E("KEYS", "/keys"))
STATE = KEYS / "stand.json"
PEOPLE = [{"n": n, "name": E(f"P{n}_NAME") or f"Person {n}", "email": E(f"P{n}_EMAIL", "").strip().lower(), "password": E(f"P{n}_PASSWORD", "")}
          for n in "1234" if E(f"P{n}_EMAIL")]
AGENTS = [p for p in PEOPLE if p["n"] in "12"]   # nur Person 1 und 2 haben einen Agenten
ADMIN = {"email": E("ADMIN_EMAIL", "").strip().lower(), "password": E("ADMIN_PASSWORD", "")}
ALL = [{"principal_type": "user", "principal_id": "*", "permission": "read"}]
TOKEN = ""
# Bedingungen für den Router „Auto“. Passt keine, antwortet „Alltag“ ohne Nachdenken.
SCHWER = ("The latest user request is demanding and needs careful multi-step reasoning: for example writing or debugging non-trivial code, "
          "mathematics, planning with several constraints, or an in-depth legal, financial or technical analysis. Small talk, simple facts, "
          "translations, ordinary writing tasks and summaries do not qualify.")
MITTEL = ("The latest user request is of medium difficulty and benefits from a short moment of thought: for example comparing options, a small script "
          "or spreadsheet formula, explaining a concept in depth, a structured longer text, or drawing conclusions from a document. Small talk, "
          "simple facts, translations and short messages do not qualify. Demanding multi-step problems do not qualify either.")


def log(text):
    print(text, flush=True)


def read(name):
    return (KEYS / name).read_text().strip()


def write(path, value, owner=0):
    path.unlink(missing_ok=True)
    path.write_text(value)
    path.chmod(0o400)
    os.chown(path, owner, owner)


def http(method, url, data=None, headers=None, timeout=900):
    request = urllib.request.Request(url, None if data is None else json.dumps(data).encode(),
                                     {"Content-Type": "application/json", **(headers or {})}, method=method)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read() or b"null"), response.headers


def call(method, path, data=None):
    return http(method, WEBUI + path, data, {"Authorization": f"Bearer {TOKEN}"})[0]


def exists(path):
    try:
        return call("GET", path)
    except urllib.error.HTTPError as error:
        if error.code in (400, 401, 404):
            return None
        raise


# ---------- start ----------

def start():
    """Legt alle Datenordner unter /basis an und erzeugt fehlende Schlüssel."""
    base = pathlib.Path("/basis")
    for name in ("postgres", "open-webui", "presenton", "schluessel", "schluessel-mail", "schluessel-db",
                 "agent-1/hermes", "agent-1/arbeit", "agent-2/hermes", "agent-2/arbeit", "schluessel/fuer-agent-1", "schluessel/fuer-agent-2"):
        (base / name).mkdir(parents=True, exist_ok=True)
    (base / "schluessel").chmod(0o700)
    (base / "waechter").mkdir(exist_ok=True)
    os.chown(base / "waechter", 65534, 65534)
    if not PEOPLE or PEOPLE[0]["n"] != "1":
        sys.exit("P1_EMAIL fehlt.")
    if ADMIN["email"] in [p["email"] for p in PEOPLE]:
        sys.exit("ADMIN_EMAIL muss sich von den Adressen der Personen unterscheiden.")
    if len(ADMIN["password"]) < 12:
        sys.exit("ADMIN_PASSWORD braucht mindestens 12 Zeichen.")
    if E("AGENT_USER_1") == E("AGENT_USER_2"):
        sys.exit("AGENT_USER_1 und AGENT_USER_2 müssen zwei verschiedene DSM-Benutzer sein. Sonst sind die Agenten nicht getrennt.")
    for person in PEOPLE:
        if len(person["password"]) < 12:
            sys.exit(f"P{person['n']}_PASSWORD braucht mindestens 12 Zeichen.")
    if len(E("SLIDES_PASSWORD", "")) < 12 or E("SLIDES_PASSWORD") in [ADMIN["password"], *(p["password"] for p in PEOPLE)]:
        sys.exit("SLIDES_PASSWORD braucht mindestens 12 Zeichen und muss sich von allen anderen Passwörtern unterscheiden.")
    for name in ("agent-1", "agent-2", "mail-1", "mail-2"):
        if not (KEYS / name).exists():
            write(KEYS / name, secrets.token_hex(32))
    for n in "12":   # jeder Agent bekommt nur seine eigenen Schlüssel
        write(base / "schluessel-mail" / n, read(f"mail-{n}"), 1000)
        write(KEYS / f"fuer-agent-{n}" / "api", read(f"agent-{n}"))
        write(KEYS / f"fuer-agent-{n}" / "mail", read(f"mail-{n}"))
        (KEYS / f"fuer-agent-{n}" / "bereit").unlink(missing_ok=True)   # setzt main(), darauf wartet der Agent
    if not (base / "schluessel-db" / "passwort").exists():
        write(base / "schluessel-db" / "passwort", secrets.token_hex(24))
    log("Interne Schlüssel: ok")


# ---------- haupt ----------

def presenton():
    """Schlüssel für die Presenton-Schnittstelle. Gilt 365 Tage, wird nach 300 Tagen erneuert."""
    path = KEYS / "presenton"
    if path.exists() and time.time() - path.stat().st_mtime < 300 * 86400:
        return

    def find(data, name):
        if isinstance(data, dict):
            return data[name] if isinstance(data.get(name), str) else next(filter(None, (find(v, name) for v in data.values())), None)
        return None

    problem = ""
    end = time.monotonic() + 600
    while time.monotonic() < end:
        try:
            answer, headers = http("POST", PRESENTON + "/api/v1/auth/login", {"username": "admin", "password": E("SLIDES_PASSWORD", "")}, timeout=20)
            cookie = "; ".join(line.split(";")[0] for line in headers.get_all("Set-Cookie") or [])
            answer, _ = http("POST", PRESENTON + "/api/v1/admin/api-keys", {"user_id": find(answer, "id"), "label": "nas-ai-stack", "expiry_days": 365},
                             {"Cookie": cookie}, timeout=20)
            if find(answer, "token"):
                write(path, find(answer, "token"))
                for n in "12":
                    write(KEYS / f"fuer-agent-{n}" / "presenton", read("presenton"))
                return log("Presenton: ok")
            problem = "kein Schlüssel in der Antwort"
        except (OSError, ValueError) as error:
            problem = str(error)
        time.sleep(5)
    log(f"WARNUNG: Presenton nicht verbunden ({problem}). Alles andere läuft weiter. Später erneut deployen.")


def login():
    global TOKEN
    end = time.monotonic() + 1800   # der erste Start von Open WebUI dauert auf dem NAS
    while time.monotonic() < end:
        try:
            http("GET", WEBUI + "/health", timeout=5)
            break
        except OSError:
            time.sleep(3)
    try:
        answer = http("POST", WEBUI + "/api/v1/auths/signin", ADMIN)[0]
    except urllib.error.HTTPError as error:
        done = STATE.exists()
        log(f"{'HINWEIS' if done else 'FEHLER'}: Anmeldung als {ADMIN['email']} abgelehnt (HTTP {error.code}). Passwort geändert? Dann ADMIN_PASSWORD anpassen.")
        sys.exit(0 if done else 3)
    TOKEN = (answer or {}).get("token") or ""
    if not TOKEN:
        log("Zwei-Faktor-Anmeldung ist an: Open WebUI bleibt, wie es ist.")
        sys.exit(0 if STATE.exists() else 3)


def verbindungen():
    """Opper und die zwei Agenten als Modell-Verbindungen."""
    config = call("GET", "/openai/config")
    options = config["OPENAI_API_CONFIGS"]
    keys = config["OPENAI_API_KEYS"] + [""] * len(config["OPENAI_API_BASE_URLS"])
    mine = {OPPER: (KEY, [MODEL, SPARE])}
    for p in AGENTS:
        mine[f"http://hermes-{p['n']}:8642/v1"] = (read(f"agent-{p['n']}"), [f"person{p['n']}"])
    rows = []
    for i, url in enumerate(config["OPENAI_API_BASE_URLS"]):
        if not url or url.rstrip("/") in mine and any(r[0] == url.rstrip("/") for r in rows):
            continue
        key, models = mine.pop(url.rstrip("/"), (keys[i], []))
        option = {**options.get(str(i), {})}
        if models:
            option = {**option, "enable": True, "model_ids": list(dict.fromkeys([*(option.get("model_ids") or []), *models]))}
        rows.append((url.rstrip("/"), key, option))
    rows += [(url, key, {"enable": True, "model_ids": models}) for url, (key, models) in mine.items()]
    call("POST", "/openai/config/update", {
        "ENABLE_OPENAI_API": True, "OPENAI_API_BASE_URLS": [r[0] for r in rows], "OPENAI_API_KEYS": [r[1] for r in rows],
        "OPENAI_API_CONFIGS": {str(i): r[2] for i, r in enumerate(rows)}})
    found = {m["id"] for m in call("GET", "/api/models?refresh=true")["data"]}
    if MODEL not in found:
        sys.exit(f"Das Modell {MODEL} fehlt in Open WebUI.")


def konten():
    known = {u["email"] for u in call("GET", "/api/v1/users/all")["users"]}
    for p in PEOPLE:
        if p["email"] not in known:
            call("POST", "/api/v1/auths/add", {"name": p["name"], "email": p["email"], "password": p["password"], "role": "user"})
            log(f"Konto angelegt: {p['name']}")


def model(id, name, description, grants, base=None, params=None, hidden=False):
    form = {"id": id, "name": name, "base_model_id": base, "params": params or {}, "is_active": True, "access_grants": grants,
            "meta": {"description": description, "hidden": hidden, "builtinTools": {"visualizations": not id.startswith("person")}}}
    path = f"/api/v1/models/model?id={urllib.parse.quote(id, safe='')}"
    call("POST", "/api/v1/models/model/update" if exists(path) else "/api/v1/models/create", form)
    call("POST", "/api/v1/models/model/access/update", {"id": id, "name": name, "access_grants": grants})


def modelle():
    system = {"system": pathlib.Path("/hub/system.txt").read_text(encoding="utf-8").strip()}
    model(MODEL, "Alltag", "Schnell und günstig, liest auch Bilder", ALL, params=system, hidden=True)
    model("mittel", "Mittel", "Dasselbe Modell, denkt kurz nach", ALL, MODEL, {**system, "reasoning_effort": "low"}, hidden=True)
    model("stark", "Stark", "Dasselbe Modell mit hoher Denkstufe", ALL, MODEL, {**system, "reasoning_effort": "high"}, hidden=True)
    model(SPARE, "Ersatz", "Falls der Anbieter von Alltag ausfällt", ALL, params={**system, "reasoning_effort": "low"}, hidden=True)


def agenten():
    users = {u["email"]: u["id"] for u in call("GET", "/api/v1/users/all")["users"]}
    for p in AGENTS:
        grant = [{"principal_type": "user", "principal_id": users[p["email"]], "permission": "read"}]
        model(f"person{p['n']}", f"Agent {p['name']}", "Hermes mit Terminal, Browser, Websuche und deinen Unterlagen", grant,
              params={"compact_token_threshold": 100_000_000})   # Hermes kürzt selbst und meldet die Summe aller Schritte, nicht den Kontext


def router():
    rows = [r for r in call("GET", "/api/v1/configs/router_models")["ROUTER_MODELS"] or [] if r["id"] != "auto"]
    rows.insert(0, {
        "id": "auto", "name": "Auto",
        "meta": {"strategy": "first", "routes": [
            {"model_id": "stark", "condition": SCHWER}, {"model_id": "mittel", "condition": MITTEL},
            {"model_id": MODEL}]},
        "config": {"decisions": {"engine": "structured_outputs", "model_id": MODEL, "threshold": 0.6}}})
    call("POST", "/api/v1/configs/router_models", {"ROUTER_MODELS": rows})
    model("auto", "Auto", "Wählt selbst zwischen Alltag, Mittel und Stark", ALL)
    call("POST", "/api/v1/configs/models", {**call("GET", "/api/v1/configs/models"), "DEFAULT_MODELS": "auto"})


def dokumente():
    """Embedding über Melious, ohne dessen Schlüssel über Opper. Qwen3 8B liefert 4096 Werte je Abschnitt, Open WebUI kürzt sie für pgvector auf 1024."""
    name = E("EMBEDDING_MODEL")
    way = {"url": "http://adapter:8000/melious", "key": E("MELIOUS_API_KEY")} if E("MELIOUS_API_KEY") else {"url": OPPER, "key": KEY}
    call("POST", "/api/v1/retrieval/embedding/update", {
        "RAG_EMBEDDING_ENGINE": "openai", "RAG_EMBEDDING_MODEL": name, "openai_config": way,
        "RAG_EMBEDDING_BATCH_SIZE": 16, "ENABLE_ASYNC_EMBEDDING": True, "RAG_EMBEDDING_CONCURRENT_REQUESTS": 2})
    log("Embedding: Qwen3 8B bei Melious, Ausweichweg " + name if E("MELIOUS_API_KEY") else f"Embedding: {name}")


def sprache():
    """Sucht eine deutsche Stimme für das Vorlesen. Diktat und Modell sind in compose.yaml vorbelegt."""
    audio = call("GET", "/api/v1/audio/config")
    native = OPPER.removesuffix("/compat")
    voice = E("TTS_VOICE", "")
    if not voice:
        query = urllib.parse.urlencode({"model": audio["tts"]["MODEL"], "limit": 100})
        for suffix in ("&language=de", ""):
            try:
                found = http("GET", f"{native}/audio/voices?{query}{suffix}", headers={"Authorization": f"Bearer {KEY}"})[0]["data"]
            except (OSError, ValueError, KeyError):
                found = []
            if found:
                voice = next((v for v in found if v.get("default")), found[0])["id"]
                log(f"Stimme: {voice}" + ("" if suffix else " (keine deutsche gefunden, liest mit Akzent)"))
                break
    if not voice:
        return log("WARNUNG: Keine Stimme gefunden. TTS_VOICE setzen und mit ZURUECKSETZEN=sprache neu deployen.")
    audio["tts"]["VOICE"] = voice
    call("POST", "/api/v1/audio/config/update", {"tts": audio["tts"], "stt": audio["stt"]})


def bilder():
    config = call("GET", "/api/v1/images/config")
    names = {"google", "bfl", "melious", "schnell", "langsam"}   # auch die Namen früherer Versionen
    rows = [c for c in config["IMAGE_CONNECTIONS"] if c.get("id") not in names]

    def connection(id, name, path, key, model_id):
        return {"id": id, "name": name, "type": "openai", "url": f"http://adapter:8000/{path}", "key": key,
                "config": {"enable": True, "model_ids": [model_id], "access_grants": ALL, "size": "1024x1024",
                           "capabilities": {"image_generation": True, "image_edit": False}}}
    if E("MELIOUS_API_KEY"):   # Google über Opper springt im Adapter ein, falls Melious ausfällt
        rows.append(connection("schnell", "Bilder schnell", "melious", E("MELIOUS_API_KEY"), "flux-2-klein-9b"))
        rows.append(connection("langsam", "Bilder langsam, etwas besser", "melious", E("MELIOUS_API_KEY"), "flux-2-dev"))
        default = "langsam:flux-2-dev" if E("MELIOUS_IMAGE_MODEL") == "flux-2-dev" else "schnell:flux-2-klein-9b"
    else:
        rows.append(connection("google", "Google", "opper", KEY, E("IMAGE_MODEL")))
        default = f"google:{E('IMAGE_MODEL')}"
    call("POST", "/api/v1/images/config/update", {
        "ENABLE_IMAGE_GENERATION": True, "ENABLE_IMAGE_PROMPT_GENERATION": True, "ENABLE_IMAGE_EDIT": False,
        "IMAGE_GENERATION_DEFAULT_MODEL": default, "IMAGE_EDIT_DEFAULT_MODEL": "", "IMAGE_CONNECTIONS": rows})


def praesentationen():
    if not (KEYS / "presenton").exists():
        return False   # nicht abhaken, beim nächsten Deploy erneut versuchen
    rows = [r for r in call("GET", "/api/v1/configs/connectors")["TOOL_SERVER_CONNECTIONS"] or [] if (r.get("info") or {}).get("id") != "presenton"]
    rows.append({"type": "mcp", "url": "http://presenton:80/mcp", "path": "", "auth_type": "bearer", "key": read("presenton"), "headers": None,
                 "config": {"enable": True, "access_grants": ALL}, "info": {"id": "presenton", "name": "Präsentationen"}})
    call("POST", "/api/v1/configs/connectors", {"TOOL_SERVER_CONNECTIONS": rows})


def funktion(name, title, text, valves):
    """Legt eine Funktion an oder erneuert sie und schaltet sie für alle Modelle ein."""
    form = {"id": name, "name": title, "content": pathlib.Path(f"/hub/{name}.py").read_text(encoding="utf-8"), "meta": {"description": text}}
    path = f"/api/v1/functions/id/{name}"
    current = call("POST", path + "/update", form) if exists(path) else call("POST", "/api/v1/functions/create", form)
    call("POST", path + "/valves/update", valves)
    if not current.get("is_active"):
        call("POST", path + "/toggle")
    if not current.get("is_global"):
        call("POST", path + "/toggle/global")


def bildhilfe():
    funktion("bildhilfe", "Bildhilfe", "Beschreibt Bilder für Modelle, die selbst keine Bilder lesen können.", {"vision_model": MODEL})


def schutz():
    """Zwei Filter von Patronus: stoppt versteckte Befehle, schwärzt Zugangsdaten. Laufen auf dem NAS."""
    funktion("patronus_security", "Schutz vor Injection", "Stoppt versteckte Befehle in Nachrichten, Dateien, Webseiten und Werkzeug-Ergebnissen.",
             {"mode": "block", "cuts": "wolf", "jailbreak": False, "prompt_extraction": False, "update_check": False})
    funktion("patronus_privacy", "Schutz für Zugangsdaten", "Schwärzt Passwörter und Schlüssel, bevor sie an das Modell gehen.",
             {"mode": "redact", "pii": False, "scan_output": False, "update_check": False})


AREAS = (verbindungen, konten, modelle, agenten, router, dokumente, sprache, bilder, praesentationen, bildhilfe, schutz)


def main():
    log("Presenton: warte auf den Start, höchstens 10 Minuten")
    presenton()
    for n in "12":
        write(KEYS / f"fuer-agent-{n}" / "bereit", "")
    log("Open WebUI: warte auf den Start, höchstens 30 Minuten")
    login()
    done = json.loads(STATE.read_text()) if STATE.exists() else {}
    for name in filter(None, E("ZURUECKSETZEN", "").replace(" ", "").split(",")):
        done.pop(name, None)
    people = [p["email"] for p in PEOPLE]
    if done.get("personen") != people:   # neue Person: Konto, Verbindung und Agent ergänzen
        for name in ("verbindungen", "konten", "agenten"):
            done.pop(name, None)
    # Presenton-Schlüssel erneuert: Werkzeug neu eintragen
    if (KEYS / "presenton").exists() and done.get("presenton") != (KEYS / "presenton").stat().st_mtime:
        done.pop("praesentationen", None)
    for area in AREAS:
        name = area.__name__
        if done.get(name):
            log(f"{name}: schon eingerichtet, unverändert")
        elif area() is not False:
            done[name] = True
            if name == "praesentationen":
                done["presenton"] = (KEYS / "presenton").stat().st_mtime
            write(STATE, json.dumps(done))
            log(f"{name}: ok")
    done["personen"] = people
    write(STATE, json.dumps(done))
    log("Fertig.")


if __name__ == "__main__":
    try:
        start() if sys.argv[1:] == ["start"] else main()
    except urllib.error.HTTPError as error:
        sys.exit(f"HTTP {error.code} bei {error.url}: {error.read().decode(errors='replace')[:400]}")
    except OSError as error:
        sys.exit(f"Verbindung fehlgeschlagen: {error}")
