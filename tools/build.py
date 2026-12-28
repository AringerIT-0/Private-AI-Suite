#!/usr/bin/env python3
"""Baut compose.yaml aus src/. Aufruf: python3 tools/build.py (mit --check nur prüfen)."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).parents[1]
FILES = {"einrichtung_py": "einrichtung.py", "bildhilfe_py": "bildhilfe.py", "adapter_py": "adapter.py", "entry_py": "entry.py", "mail_sh": "mail.sh", "waechter_py": "waechter.py",
         "searxng_yml": "searxng.yml", "soul_md": "SOUL.md", "system_txt": "prompts/system.txt",
         "patronus_security_py": "fremd/patronus_security.py", "patronus_privacy_py": "fremd/patronus_privacy.py"}
PROMPTS = {"TITLE_GENERATION_PROMPT_TEMPLATE": "titel", "FOLLOW_UP_GENERATION_PROMPT_TEMPLATE": "folgefragen",
           "QUERY_GENERATION_PROMPT_TEMPLATE": "abfrage", "CONTEXT_COMPACTION_PROMPT_TEMPLATE": "verdichtung",
           "VISUALIZATION_PROMPT_TEMPLATE": "visualisierung", "RETRIEVAL_PROMPT_TEMPLATE": "rag",
           "IMAGE_PROMPT_GENERATION_PROMPT_TEMPLATE": "bild", "VOICE_MODE_PROMPT_TEMPLATE": "sprache",
           "TOOLS_FUNCTION_CALLING_PROMPT_TEMPLATE": "werkzeug", "CODE_INTERPRETER_PROMPT_TEMPLATE": "code"}
VOLUMES = {"postgres": "postgres", "open_webui": "open-webui", "presenton": "presenton", "waechter": "waechter",
           "schluessel": "schluessel", "schluessel_mail": "schluessel-mail", "schluessel_db": "schluessel-db",
           **{f"{name}_{n}": folder.format(n) for n in (1, 2) for name, folder in (("hermes", "agent-{}/hermes"), ("arbeit", "agent-{}/arbeit"), ("schluessel_agent", "schluessel/fuer-agent-{}"))}}


def block(path, indent):
    lines = (ROOT / "src" / path).read_text(encoding="utf-8").replace("$", "$$").rstrip().splitlines()
    return "|\n" + "\n".join(" " * indent + line if line.strip() else "" for line in lines)


text = (ROOT / "src/compose.template.yaml").read_text(encoding="utf-8")
text = text.replace("@PROMPTS@", "\n".join(f"      {name}: {block(f'prompts/{file}.txt', 8)}" for name, file in PROMPTS.items()))
text = text.replace("@HERMES@", "\n\n".join(f"""  hermes-{n}:              # Agent von Person {n}, kein "ports": nur intern erreichbar
    <<: *hermes
    networks: [agent_{n}]
    environment:
      PYTHONUNBUFFERED: "1"
      AGENT: "{n}"
      AGENT_NAME: ${{P{n}_NAME:-Person {n}}}
      AGENT_USER: ${{AGENT_USER_{n}{':-ai-agent' if n == 1 else ':?AGENT_USER_2 fehlt'}}}
      # nur die Adressen, nie die Passwörter
      AGENT_MAILS: "${{P{n}_MAIL1_USER:--}} ${{P{n}_MAIL2_USER:--}} ${{P{n}_MAIL3_USER:--}} ${{P{n}_MAIL4_USER:--}} ${{P{n}_MAIL5_USER:--}} ${{P{n}_MAIL6_USER:--}} ${{P{n}_MAIL7_USER:--}} ${{P{n}_MAIL8_USER:--}} ${{P{n}_MAIL9_USER:--}} ${{P{n}_MAIL10_USER:--}}"
      LLM_BASE_URL: http://waechter:8000/v1   # nicht direkt zu Opper
      MODEL: *modell
      SEARXNG_URL: http://searxng:8080
    volumes:
      - schluessel_agent_{n}:/keys:ro,nocopy
      - hermes_{n}:/opt/data:nocopy
      - arbeit_{n}:/workspace/arbeit:nocopy
      # Ganzes Volume, nur lesen. Welche Ordner wirklich lesbar sind, bestimmen die DSM-Rechte von AGENT_USER_{n}.
      - {{ type: bind, source: "${{LESEORDNER:-/volume1}}", target: /workspace/lesen, read_only: true, bind: {{ create_host_path: false, recursive: disabled }} }}
      - {{ type: bind, source: "${{SCHREIBORDNER_{n}:?SCHREIBORDNER_{n} fehlt}}", target: /workspace/schreiben, bind: {{ create_host_path: false }} }}
      - /etc/passwd:/host/passwd:ro
      - /etc/group:/host/group:ro""" for n in (1, 2)))
text = text.replace("@MAIL@", "\n\n".join(f"""  mail-{n}:                # E-Mail-MCP: Postfächer von Person {n}, nur lesen
    <<: *mail
    mem_limit: 768m
    networks: [agent_{n}]
    environment:
      DIENST: mail-{n}
      MAIL_ACCESS_MODE: readonly
      MCP_AUTH_TOKEN_FILE: /mail/{n}
      IMAP_ALLOWED_FOLDERS: ${{P{n}_IMAP_FOLDERS:-INBOX}}
      NODE_OPTIONS: --max-old-space-size=96
""" + "\n".join(f"      KONTO{i}_{part}: ${{P{n}_MAIL{i}_{part}:-}}" for i in range(1, 11) for part in ("USER", "PASSWORD", "SERVER"))
    for n in (1, 2)))
text = text.replace("@VOLUMES@", "\n".join(
    f"  {name}: {{ driver: local, driver_opts: {{ type: none, o: bind, device: \"${{DATEN:-/volume1/docker/nas-ai-stack}}/{folder}\" }} }}"
    for name, folder in VOLUMES.items()))
text = text.rstrip() + "\n\n# ---------- Eigener Code und Texte, eingebettet ----------\nconfigs:\n"
text += "\n".join(f"  {name}:   # src/{path}\n    content: {block(path, 6)}" for name, path in FILES.items()) + "\n"
target = ROOT / "compose.yaml"
if "--check" in sys.argv:
    sys.exit(0 if target.read_text(encoding="utf-8") == text else "compose.yaml ist veraltet: python3 tools/build.py")
target.write_text(text, encoding="utf-8")
print(f"compose.yaml: {len(text.splitlines())} Zeilen")
