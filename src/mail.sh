#!/bin/sh
# Startet je eingetragenem Postfach einen eigenen imap-mcp-Prozess. Jeder kennt nur sein Passwort.
# Bei Gmail, GMX und WEB.DE ergibt sich der Server aus der Adresse. Sonst steht er in ..._SERVER ("goneo" genügt).
anzahl=0

server() {  # Adresse, eigener Eintrag
  case "$2" in goneo) echo imap.goneo.de; return ;; ?*) echo "$2"; return ;; esac
  case "$1" in
    *@gmail.com | *@googlemail.com) echo imap.gmail.com ;;
    *@gmx.de | *@gmx.net | *@gmx.at | *@gmx.ch) echo imap.gmx.net ;;
    *@web.de) echo imap.web.de ;;
    *@goneo.de) echo imap.goneo.de ;;
    *@outlook.* | *@hotmail.* | *@live.*) echo microsoft ;;
  esac
}

for i in 1 2 3 4 5 6 7 8 9 10; do
  eval "adresse=\$KONTO${i}_USER passwort=\$KONTO${i}_PASSWORD eigener=\$KONTO${i}_SERVER"
  [ -n "$adresse" ] || continue
  host=$(server "$(echo "$adresse" | tr 'A-Z' 'a-z')" "$eigener")
  if [ "$host" = microsoft ]; then echo "Postfach $i: Outlook.com geht nicht direkt, bitte weiterleiten (Anleitung Schritt 9)"; continue; fi
  if [ -z "$host" ]; then echo "Postfach $i: Server unbekannt, MAIL${i}_SERVER eintragen"; continue; fi
  if [ -z "$passwort" ]; then echo "Postfach $i: Passwort fehlt, bleibt aus"; continue; fi
  # Google zeigt App-Passwörter mit Leerzeichen an, gebraucht werden sie ohne
  [ "$host" = imap.gmail.com ] && passwort=$(printf %s "$passwort" | tr -d ' ')
  anzahl=$((anzahl + 1))
  echo "Postfach $i: startet ($host)"
  (
    export PORT=$((3004 + i)) IMAP_HOST="$host" IMAP_USER="$adresse" IMAP_PASSWORD="$passwort" MCP_ALLOWED_HOSTS="$DIENST,$DIENST:$((3004 + i))"
    for j in 1 2 3 4 5 6 7 8 9 10; do unset "KONTO${j}_USER" "KONTO${j}_PASSWORD" "KONTO${j}_SERVER"; done
    while :; do
      node dist/index.js
      echo "Postfach $i: beendet, neuer Versuch in 60 Sekunden"
      sleep 60
    done
  ) &
done

[ "$anzahl" -gt 0 ] || { echo "Kein Postfach eingetragen"; exec tail -f /dev/null; }
wait
