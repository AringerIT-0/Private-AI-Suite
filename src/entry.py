"""Start des Hermes-Containers (als root): Einstellungen schreiben, dann das Original-Startskript ausführen.

Je Person läuft ein eigener Container. Er kennt nur die eigenen Schlüssel, Ordner und das eigene Postfach.

Liest:  /keys (nur die Schlüssel dieses Agenten) und Umgebungsvariablen aus compose.yaml
Ändert: /opt/data (nur config.yaml, .env und SOUL.md), den Arbeitsordner und /etc/group im Container
"""
import json
import os
import pathlib
import shutil
import time

KEYS, DATA, WORK = pathlib.Path("/keys"), pathlib.Path("/opt/data"), pathlib.Path("/workspace/arbeit")
E = os.environ.get
number, user = E("AGENT"), E("AGENT_USER", "")
row = next((r.split(":") for r in pathlib.Path("/host/passwd").read_text().splitlines() if r.startswith(user + ":")), None)
if not row or row[2] == "0":
    raise SystemExit(f"DSM-Benutzer „{user}“ fehlt oder ist root. In DSM anlegen oder AGENT_USER_{number} ändern, dann neu deployen.")
uid, gid = int(row[2]), int(row[3])


# Warten, bis die Einrichtung den Presenton-Schlüssel hinterlegt hat, höchstens 15 Minuten
end = time.monotonic() + 900
while not (KEYS / "bereit").exists() and time.monotonic() < end:
    time.sleep(3)


def nas_groups(host, original):
    """Trägt die NAS-Gruppen des Benutzers im Container ein. Sonst würden DSM-Sperren über Gruppen hier nicht gelten."""
    rows = [r.split(":") for r in original.splitlines() if r.count(":") == 3]
    for name, _, group, members in (r.split(":") for r in host.splitlines() if r.count(":") == 3):
        if user not in members.split(",") or int(group) == gid:
            continue
        if name == "administrators" or group == "0":
            raise SystemExit(f"DSM-Benutzer „{user}“ ist Administrator. Bitte aus der Gruppe „{name}“ entfernen, dann neu deployen.")
        known = next((r for r in rows if r[2] == group), None)
        if known:
            known[3] = ",".join(filter(None, [known[3], "hermes"]))
        else:
            rows.append([f"nas{group}", "x", group, "hermes"])
    return "".join(":".join(r) + "\n" for r in rows)


def key(name):
    path = KEYS / name
    return path.read_text().strip() if path.exists() else ""


mails = {n: address for n, address in enumerate(E("AGENT_MAILS", "").split(), 1) if address != "-"}   # Platz: Adresse


def config():
    """config.yaml als JSON (JSON ist gültiges YAML)."""
    toolsets = ["terminal", "file", "code_execution", "web", "browser", "vision", "skills", "todo", "memory", "session_search",
                "delegation", "cronjob"]
    servers = {}
    for n in mails:   # Ports wie in mail.sh
        servers[f"mail_{n}"] = {"url": f"http://mail-{number}:{3004 + n}/mcp", "headers": {"Authorization": f"Bearer {key('mail')}"}, "timeout": 120}
    if key("presenton"):
        servers["presenton"] = {"url": "http://presenton:80/mcp", "headers": {"Authorization": f"Bearer {key('presenton')}"}, "timeout": 900}
    return {
        "model": {"provider": "custom:opper", "default": E("MODEL")},
        "providers": {"opper": {"base_url": E("LLM_BASE_URL"), "api_key": key("api"), "api_mode": "chat_completions"}},
        "terminal": {"backend": "local", "cwd": str(WORK)},
        "platform_toolsets": {"api_server": toolsets},
        "web": {"search_backend": "searxng"},
        # Gefährliche Befehle: keine Rückfrage möglich, darum Ablehnung nach 20 Sekunden
        "approvals": {"mode": "manual", "timeout": 20, "cron_mode": "deny", "unattended_mode": "deny"},
        "mcp_servers": servers,
    }


env = f"API_SERVER_KEY={key('api')}\nSEARXNG_URL=http://searxng:8080\nTERMINAL_CWD={WORK}\n"
soul = pathlib.Path("/opt/agentstart/SOUL.md").read_text(encoding="utf-8") + f"\nDu arbeitest für {E('AGENT_NAME')}. Dein Arbeitsordner ist {WORK}.\n"
soul += "\n# Deine Postfächer\n" + "".join(f"- `mail_{n}`: {address}\n" for n, address in mails.items()) if mails else ""
for name, text, mode in (("config.yaml", json.dumps(config(), indent=2, ensure_ascii=False), 0o600), (".env", env, 0o600), ("SOUL.md", soul, 0o644)):
    path = DATA / name
    path.write_text(text, encoding="utf-8")
    path.chmod(mode)
    os.chown(path, uid, gid)
os.chown(WORK, uid, gid)

saved = pathlib.Path("/etc/group.original")   # beim Neustart wieder vom Original ausgehen
if not saved.exists():
    shutil.copyfile("/etc/group", saved)
pathlib.Path("/etc/group").write_text(nas_groups(pathlib.Path("/host/group").read_text(), saved.read_text()))

os.environ.update(HERMES_UID=str(uid), HERMES_GID=str(gid), API_SERVER_ENABLED="true", API_SERVER_HOST="0.0.0.0", API_SERVER_KEY=key("api"),
                  API_SERVER_MODEL_NAME=f"person{number}")
for name in list(os.environ):   # der Agent braucht diese Werte nicht in seiner Umgebung
    if name.startswith(("AGENT", "LLM_")):
        del os.environ[name]
original = "/opt/hermes/docker/entrypoint-dispatch.sh"
os.execv(original, [original, "gateway", "run"])
