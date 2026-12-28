#!/usr/bin/env python3
"""Nachgebildeter docker-Befehl für den Test von pruefen.sh. Kein Teil der Installation."""
import json, os, re, subprocess, sys
a = sys.argv[1:]; d = json.load(open("/tmp/t/stack.json"))["services"]; joined = " ".join(a)
bad = os.environ.get("KAPUTT", "")
if a[0] == "ps":
    m = re.search(r"service=(\S+)", joined)
    if m: print("" if m[1] == bad else "id_" + m[1])
    elif "--format" in a: print("nas-ai-stack-open-webui-1 127.0.0.1:3080->8080/tcp" + ("\nx 0.0.0.0:1->1/tcp" if bad == "port" else ""))
    else: print("id_open-webui")
elif a[0] == "inspect":
    s = a[-1][3:]; f = a[2]
    if ".Config.Env" in f:
        for k, v in d[s]["environment"].items(): print(f"{k}={str(v).replace('https://api.opper.ai/v3', 'http://opper.test:9900/v3')}")
    elif "Status" in f: print("exited" if s.startswith("einr") else "running")
    elif "ExitCode" in f: print(0)
    elif "RestartCount" in f: print(5 if bad == "neustart" else 0)
    else: print("/nas-ai-stack-" + s + "-1")
elif a[0] == "exec":
    if "-u" in a:
        if "python3" in a: sys.exit(0 if bad == "netz" else 1)   # Verbindungstest zum anderen Agenten
        sys.exit(subprocess.run(["setpriv", "--reuid=ai-agent", "--regid=ai-agent", "--init-groups"] + a[4:]).returncode)
    if "pg_isready" in a: sys.exit(0)
    if "ls" in a: print("" if bad == "schutz" else "patronus-studio"); sys.exit(0)
    sys.exit(subprocess.run(a[a.index("-i") + 2:]).returncode)
elif a[0] == "stats": print("nas-ai-stack-open-webui-1|330MiB / 2GiB")
elif a[0] == "logs": print("Fertig.")
