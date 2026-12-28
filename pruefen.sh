#!/bin/bash
# NAS AI Stack – Prüfskript. Liest nur, ändert nichts.
# Aufruf per SSH auf dem NAS:  sudo bash /volume1/docker/nas-ai-stack/pruefen.sh
# Die Embedding-Prüfung schickt ein einziges Wort an den Anbieter (Kosten praktisch null).
PROJEKT="${PROJEKT:-nas-ai-stack}"
PATH="$PATH:/usr/local/bin"
FEHLER=0; HINWEISE=0

ok()      { echo "OK      $1"; }
fehler()  { echo "FEHLER  $1"; [ -n "$2" ] && echo "        -> $2"; FEHLER=$((FEHLER + 1)); }
hinweis() { echo "HINWEIS $1"; [ -n "$2" ] && echo "        -> $2"; HINWEISE=$((HINWEISE + 1)); }
id_von()  { docker ps -aq --filter "label=com.docker.compose.project=$PROJEKT" --filter "label=com.docker.compose.service=$1" | head -n 1; }
wert()    { docker inspect -f "$2" "$1" 2>/dev/null; }
umgebung() { docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "$1" 2>/dev/null | sed -n "s/^$2=//p" | head -n 1; }

docker info >/dev/null 2>&1 || { echo "FEHLER  Docker nicht erreichbar. Mit sudo starten und prüfen, ob Container Manager läuft."; exit 2; }

echo "== Container"
for dienst in postgres open-webui hermes-1 hermes-2 waechter mail-1 mail-2 searxng presenton adapter; do
  id=$(id_von "$dienst")
  if [ -z "$id" ]; then fehler "$dienst fehlt" "Stack in Dockhand neu bereitstellen."; continue; fi
  if [ "$(wert "$id" '{{.State.Status}}')" != "running" ]; then
    fehler "$dienst läuft nicht" "Protokoll ansehen: sudo docker logs --tail 50 $(wert "$id" '{{.Name}}' | tr -d /)"; continue
  fi
  neu=$(wert "$id" '{{.RestartCount}}')
  if [ "${neu:-0}" -gt 3 ]; then hinweis "$dienst wurde $neu-mal neu gestartet" "Protokoll und Speicher prüfen."; else ok "$dienst läuft"; fi
done
for dienst in einrichtung-start einrichtung; do
  id=$(id_von "$dienst"); code=$(wert "$id" '{{.State.ExitCode}}'); stand=$(wert "$id" '{{.State.Status}}')
  if [ -z "$id" ]; then fehler "$dienst fehlt" "Stack neu bereitstellen."
  elif [ "$stand" = "running" ]; then hinweis "$dienst arbeitet noch" "In einer Minute erneut prüfen."
  elif [ "$code" = "0" ]; then ok "$dienst ist fertig (beendet mit 0)"
    docker logs "$id" 2>&1 | grep -q "WARNUNG" && hinweis "$dienst meldet eine Warnung" "$(docker logs "$id" 2>&1 | grep WARNUNG | tail -n 1)"
  else fehler "$dienst endete mit Code $code" "$(docker logs --tail 3 "$id" 2>&1 | tail -n 1)"; fi
done

WEB=$(id_von open-webui); EIN=$(id_von einrichtung)
# Führt kleine Abfragen im Container open-webui aus. Der Schlüssel kommt über die Standardeingabe, nie über die Befehlszeile.
frage() {  # URL, Suchtext, optional JSON-Daten
  docker exec -i "$WEB" python3 -c '
import sys, urllib.request, urllib.error
url, text, data = sys.argv[1], sys.argv[2], sys.argv[3]
key = sys.stdin.readline().strip()
head = {"Content-Type": "application/json"}
if key: head["Authorization"] = "Bearer " + key
try:
    r = urllib.request.urlopen(urllib.request.Request(url, data.encode() or None, head), timeout=30)
    body = r.read(3000000).decode(errors="replace")
    print("ok" if text in body else "unerwartete Antwort")
except urllib.error.HTTPError as e: print("HTTP", e.code)
except Exception as e: print("nicht erreichbar:", type(e).__name__)
' "$1" "$2" "$3" 2>&1 | tail -n 1
}
pruefe() {  # Name, Ergebnis, Lösung
  if [ "$2" = "ok" ]; then ok "$1"; else fehler "$1: $2" "$3"; fi
}

if [ -n "$WEB" ] && [ "$(wert "$WEB" '{{.State.Status}}')" = "running" ]; then
  echo; echo "== Interne Verbindungen"
  pruefe "Open WebUI antwortet" "$(frage http://127.0.0.1:8080/health true "" </dev/null)" "Erster Start dauert einige Minuten. Protokoll von open-webui ansehen."
  pruefe "SearXNG liefert JSON" "$(frage 'http://searxng:8080/search?q=wetter&format=json' '"results"' "" </dev/null)" "HTTP 403: JSON ist nicht freigegeben. Stack mit unveränderter compose.yaml neu bereitstellen."
  for n in 1 2; do
    pruefe "Agent $n antwortet" "$(frage http://hermes-$n:8642/health '{' "" </dev/null)" "Protokoll von hermes-$n ansehen. Gibt es den DSM-Benutzer aus AGENT_USER_$n?"
  done
  pruefe "Wächter ist bereit" "$(frage http://waechter:8000/health true "" </dev/null)" "HTTP 503: Prüfmodell lädt noch oder huggingface.co ist nicht erreichbar. Bis dahin antworten die Agenten nicht. Protokoll von waechter ansehen."
  pruefe "Adapter antwortet" "$(frage http://adapter:8000/health true "" </dev/null)" "Protokoll von adapter ansehen."
  pruefe "Presenton antwortet" "$(frage http://presenton:80/ '' "" </dev/null)" "Protokoll von presenton ansehen."
  if [ -n "$(docker exec "$WEB" ls -A /app/backend/data/patronus-models 2>/dev/null)" ]; then ok "Schutzfilter: Erkennungsmodell ist geladen"
  else fehler "Schutzfilter: Erkennungsmodell fehlt" "Chats bleiben gesperrt, bis es da ist. Internetzugang zu huggingface.co prüfen, dann open-webui neu starten."; fi
  pg=$(id_von postgres)
  if docker exec "$pg" pg_isready -q 2>/dev/null; then ok "PostgreSQL antwortet"; else fehler "PostgreSQL antwortet nicht" "Protokoll von postgres ansehen."; fi

  echo; echo "== Anbieter"
  url=$(umgebung "$EIN" LLM_BASE_URL); modell=$(umgebung "$EIN" MODEL); einbettung=$(umgebung "$EIN" EMBEDDING_MODEL)
  pruefe "Opper: Schlüssel gültig, Modell vorhanden" "$(umgebung "$EIN" LLM_API_KEY | frage "$url/models" "$modell" "")" "401: Schlüssel falsch. 402: Budget erreicht. 403: Regel in Opper sperrt. Unerwartete Antwort: Modell heißt anders."
  pruefe "Embedding: $einbettung" "$(umgebung "$EIN" LLM_API_KEY | frage "$url/embeddings" '"embedding"' "{\"model\":\"$einbettung\",\"input\":[\"Test\"]}")" "403: Eine Regel in Opper sperrt die Route. 5xx: Anbieter gestört, siehe Anleitung Schritt 2."

  if [ -n "$(umgebung "$EIN" MELIOUS_API_KEY)" ]; then
    antwort=$(umgebung "$EIN" MELIOUS_API_KEY | frage https://api.melious.ai/v1/embeddings '"embedding"' '{"model":"qwen3-embedding-8b","input":["Test"]}')
    if [ "$antwort" = "ok" ]; then ok "Melious: Schlüssel gültig, Embedding antwortet"
    else hinweis "Melious: $antwort" "401 oder 403: Schlüssel oder Rechte prüfen. 402: Guthaben leer. Bis dahin springt Opper ein."; fi
  fi

  echo; echo "== Zugang von außen"
  domain=$(umgebung "$WEB" WEBUI_URL)
  code=$(curl -s -o /dev/null -m 15 -w '%{http_code}' "$domain/health"); rc=$?
  if [ "$rc" = 60 ]; then fehler "$domain: Zertifikat ungültig" "DSM: Systemsteuerung > Sicherheit > Zertifikat, Zuordnung unter Einstellungen."
  elif [ "$code" = 200 ]; then ok "$domain ist erreichbar, Zertifikat gültig"
  else hinweis "$domain antwortet nicht (HTTP $code)" "Vom Handy ohne WLAN testen. Manche Router erlauben den Aufruf der eigenen Adresse von innen nicht."; fi
fi

for n in 1 2; do
  HER=$(id_von hermes-$n)
  [ -n "$HER" ] && [ "$(wert "$HER" '{{.State.Status}}')" = "running" ] || continue
  echo; echo "== Was Agent $n auf dem NAS darf (DSM-Benutzer $(umgebung "$HER" AGENT_USER))"
  docker exec -u hermes "$HER" sh -c '
for d in /workspace/lesen/*/; do n=$(basename "$d"); case "$n" in @*|"#"*|"*") continue;; esac
if ls "$d" >/dev/null 2>&1; then echo "        lesbar    $n"; else echo "        gesperrt  $n"; fi; done' 2>/dev/null
  if docker exec -u hermes "$HER" ls /workspace/lesen/docker >/dev/null 2>&1; then fehler "Agent $n kann den Ordner docker lesen" "DSM: dem Benutzer für docker „Kein Zugriff“ geben. Dort liegen Schlüssel, Datenbank und Postfach-Daten beider Agenten."; fi
  if docker exec -u hermes "$HER" test -w /workspace/schreiben 2>/dev/null; then ok "Agent $n darf in seinen Schreibordner schreiben"; else fehler "Schreibordner von Agent $n ist nicht beschreibbar" "DSM: dem Benutzer dort „Lesen/Schreiben“ geben."; fi
  # Trennung: Der fremde Agent und das fremde Postfach dürfen nicht erreichbar sein
  andere=$((3 - n))
  # In getrennten Netzen ist schon der Name des anderen Dienstes unbekannt
  if docker exec -u hermes "$HER" python3 -c 'import socket,sys; socket.gethostbyname(sys.argv[1])' mail-$andere >/dev/null 2>&1 ||
     docker exec -u hermes "$HER" python3 -c 'import socket,sys; socket.gethostbyname(sys.argv[1])' hermes-$andere >/dev/null 2>&1
  then fehler "Agent $n erreicht Dienste von Agent $andere" "In compose.yaml müssen die Netze agent_1 und agent_2 getrennt sein."; else ok "Agent $n erreicht weder Postfach noch Agent $andere"; fi
done

echo; echo "== Offene Ports"
offen=$(docker ps --filter "label=com.docker.compose.project=$PROJEKT" --format '{{.Names}} {{.Ports}}' | grep -E '0\.0\.0\.0:|\[::\]:|:::')
if [ -z "$offen" ]; then ok "Kein Container des Stacks ist direkt im Netz offen"; else fehler "Direkt erreichbar: $offen" "In compose.yaml muss 127.0.0.1: vor dem Port stehen."; fi

echo; echo "== Speicher (benutzt / Limit)"
docker stats --no-stream --format '{{.Name}}|{{.MemUsage}}' $(docker ps -q --filter "label=com.docker.compose.project=$PROJEKT") | awk -F'|' '{printf "        %-34s %s\n", $1, $2}'

echo; echo "Ergebnis: $FEHLER Fehler, $HINWEISE Hinweise"
[ "$FEHLER" = 0 ]
