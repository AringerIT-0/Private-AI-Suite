"""Inhalte der Anleitung. Kleine Helfer erzeugen das HTML, doku/bauen.py setzt alles zusammen."""
import html

esc = html.escape
_n = [0]


def box(where, text, folder=""):
    """Befehls- oder Textkasten mit Ortsangabe und Kopierknopf."""
    _n[0] += 1
    ort = f"{where}" + (f" · Ordner <code>{folder}</code>" if folder else "")
    return (f'<figure class="box"><figcaption><span>{ort}</span><button type="button" class="copy" data-for="k{_n[0]}">Kopieren</button></figcaption>'
            f'<pre id="k{_n[0]}" tabindex="0">{esc(text.strip(chr(10)))}</pre></figure>')


def table(head, rows, cls=""):
    return (f'<div class="scroll"><table class="{cls}"><thead><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table></div>")


def ol(*items):
    return "<ol>" + "".join(f"<li>{i}</li>" for i in items) + "</ol>"


def ul(*items):
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def note(text, kind="hinweis"):
    return f'<aside class="{kind}">{text}</aside>'


def where(nas, datei):
    return f'<dl class="ort"><div><dt>Ordner auf dem NAS</dt><dd>{nas}</dd></div><div><dt>Datei aus der Lieferung</dt><dd>{datei}</dd></div></dl>'


def check(test, logs, errors):
    return ('<section class="pruefen"><h3>Prüfen und Fehler</h3><p><strong>Test:</strong> ' + test + '</p><p><strong>Protokoll:</strong> ' + logs + "</p>"
            + table(["Meldung oder Bild", "Ursache", "Lösung"], errors) + "</section>")


def fold(title, body):
    return f"<details><summary>{title}</summary><div>{body}</div></details>"


D = "/volume1/docker/nas-ai-stack"
SSH = "SSH auf dem NAS, als Admin angemeldet"
LOG = "Dockhand &gt; Container &gt; Container wählen &gt; Protokoll. Oder per SSH: <code>sudo docker logs --tail 50 nas-ai-stack-…-1</code>"

STEPS = [
("dsm", "DSM vorbereiten", "Ordner und Benutzer anlegen", where(f"<code>{D}</code>", "keine") + "<h3>1. Ordner anlegen</h3>" + ol(
    "In DSM <em>File Station</em> öffnen.",
    "Im gemeinsamen Ordner <code>docker</code> den Ordner <code>nas-ai-stack</code> anlegen. Daneben <code>dockhand</code> und darin <code>data</code>. Fehlt <code>docker</code>, dann zuerst <em>Container Manager</em> aus dem Paketzentrum installieren.",
    "Zwei Schreibordner als gemeinsame Ordner anlegen, je Agent einen, zum Beispiel <code>Agent-1</code> und <code>Agent-2</code>.")
 + note("<strong>Die Agenten lesen das ganze Volume, außer du sperrst es.</strong> Jeder der zwei Agenten hat einen eigenen DSM-Benutzer und damit eigene Rechte. Was lesbar ist, könnte durch eine präparierte Mail oder Webseite nach außen gelangen. Sperre deshalb Ausweise, Bank- und Gesundheitsunterlagen, Passwortdateien und Sicherungen.", "warnung")
 + "<h3>2. Benutzer für die Agenten</h3>" + ol(
    "<em>Systemsteuerung &gt; Benutzer und Gruppe &gt; Erstellen</em>. Zwei Benutzer anlegen: <code>ai-agent</code> für den Agenten von Person 1, <code>ai-agent-2</code> für den von Person 2. Je ein langes Zufallspasswort (Passwortmanager: „NAS AI Stack / DSM ai-agent“ und „… ai-agent-2“).",
    "Gruppe: nur <code>users</code>.",
    "Rechte für gemeinsame Ordner: normale Ordner <strong>Nur Lesen</strong>, kritische <strong>Kein Zugriff</strong>, der eigene Schreibordner <strong>Lesen/Schreiben</strong>.",
    "<strong>Für die Trennung:</strong> Persönliche Ordner nur dem eigenen Agenten freigeben, dem anderen <strong>Kein Zugriff</strong>. Das gilt auch für die Schreibordner.",
    "<strong><code>docker</code> immer auf Kein Zugriff.</strong> Das gilt für beide Benutzer. Dort liegen die Schlüssel, die Datenbank, Dockhand und das Gedächtnis beider Agenten. Ebenso die Ordner von Hyper Backup und Active Backup.",
    "Heißen deine Benutzer anders? Dann in Schritt 4 <code>AGENT_USER_1</code> und <code>AGENT_USER_2</code> setzen. Sie dürfen keine Administratoren sein und nicht derselbe Benutzer.",
    "Anwendungen: alle <strong>Verweigern</strong>.")
 + "<h3>3. Speicher prüfen</h3><p>Die Obergrenzen aller Container ergeben 14,9 GB, mit Dockhand 15,6 GB. Das bleibt unter deinen 16 GB. <em>Ressourcen-Monitor</em> zeigt, ob so viel frei ist.</p>"
 + check("In <em>File Station</em> siehst du beide Ordner. <em>Benutzer und Gruppe</em> zeigt beide Agent-Benutzer.", "DSM: Protokoll-Center.", [
    ["Agent sieht einen Ordner nicht", "Recht fehlt, oder der Ordner ist verschlüsselt", "Ordner auf „Nur Lesen“ stellen. Verschlüsselte gemeinsame Ordner erscheinen leer oder gesperrt, das ist gewollt"],
    ["Neue Gruppe wirkt nicht", "Gruppen liest der Agent nur beim Start", "Container <code>hermes-1</code> oder <code>hermes-2</code> neu starten. Rechte an Ordnern wirken sofort"],
    ["Anderes Volume als <code>volume1</code>", "NAS hat mehrere Volumes", "In Schritt 4 die Variable <code>DATEN</code> setzen, zum Beispiel <code>/volume2/docker/nas-ai-stack</code>"]])),

("anbieter", "Opper und weitere Anbieter", "Schlüssel, Datenregeln und Kostengrenze", where("keiner", "keine") + "<h3>1. Opper</h3>" + ol(
    'Auf <a href="https://platform.opper.ai">platform.opper.ai</a> ein Konto anlegen und Guthaben laden. Opper nimmt 3 % Gebühr auf die Aufladung.',
    "Einen API-Schlüssel erzeugen. Ablage im Passwortmanager: „NAS AI Stack / Opper“.")
 + "<h3>2. Regeln in Opper</h3>" + table(["Bereich", "Einstellung", "Grund"], [
    ["Rules: tracing", "<strong>Off</strong>, dann <em>Save changes</em>", "Opper speichert sonst selbst deine Fragen und Antworten. Ältere Einträge laufen erst nach ihrer Frist ab."],
    ["Rules &gt; Model access: Inference location", "<strong>EU</strong>", "Modelle außerhalb der EU werden abgelehnt."],
    ["Model access: Provider data policy", "<strong>Custom</strong>, nur <em>No training</em>", "Nicht „Zero data retention“ wählen: Das sperrt voraussichtlich Google-Bilder und das Embedding."],
    ["Spend: Monthly budget", "zum Beispiel 20", "Danach lehnt Opper mit Fehler 402 ab, bis zum nächsten Monat."],
    ["Spend: Warn at", "80 %", "Opper schickt vorher eine E-Mail."]])
 + note("<strong>Bilder von Google:</strong> Google bewahrt Inhalte zur Missbrauchsprüfung auf, Prüfdaten 90 Tage. Menschen können sie ansehen. Kein Training. Keine Fotos von Personen und nichts Vertrauliches in Bildaufträge schreiben.")
 + "<h3>3. Embedding</h3><p>Es macht Dokumente durchsuchbar. Mit Melious-Schlüssel (Abschnitt 4) läuft es dort. Ohne ihn, und als Ausweichweg, gilt:</p>" + table(["", ""], [
    ["Modell", "Qwen3 Embedding 8B, <code>entrim/Qwen/Qwen3-Embedding-8B</code>"], ["Anbieter", "Entrim, Slowenien"], ["Preis", "0,01 USD je 1 Mio. Token. 1.000 Seiten kosten etwa einen Cent"],
    ["Daten", "Kein Training, keine Protokolle. Opper nennt einen Zwischenspeicher von 7 Tagen, gebunden an deinen Schlüssel"]])
 + fold("Entrim fällt aus: auf OVHcloud wechseln", ol("In Dockhand <code>EMBEDDING_MODEL</code> auf <code>ovhcloud/Qwen3-Embedding-8B</code> setzen (0,107 USD je 1 Mio. Token) und <code>ZURUECKSETZEN=dokumente</code>.", "Ist die Zwei-Faktor-Anmeldung an: zuerst den Hinweis in Schritt 7 lesen.", "Neu bereitstellen, <code>ZURUECKSETZEN</code> wieder leeren.", "Es ist dasselbe Modell. Vorhandene Dokumente sollten weiter gefunden werden. Prüfe es mit einer Frage zu einem alten Dokument. Klappt es nicht: <em>Einstellungen &gt; Dokumente &gt; Vektoren neu indizieren</em>.")
 + "<p>Ein <strong>anderes</strong> Modell heißt immer: alles neu einlesen.</p>")
 + "<h3>4. Melious (freiwillig, empfohlen)</h3><p>Deutsche Firma, Rechner in der EU, kein Training. Übernimmt Bilder und Embedding. Das Konto ist eigen, denn bei Opper laufen alle FLUX-Modelle in den USA. Guthaben laden, dann einen Schlüssel mit den Rechten <code>inference.images</code> und <code>inference.embeddings</code> erzeugen und als <code>MELIOUS_API_KEY</code> eintragen. Kommt er erst später dazu, einmal <code>ZURUECKSETZEN=bilder,dokumente</code> setzen.</p><p>Im Chat stehen dann zwei Bildmodelle: <strong>Bilder schnell</strong> (FLUX.2 klein 9B, 0,009 EUR, Standard) und <strong>Bilder langsam, etwas besser</strong> (FLUX.2 dev, 0,015 EUR, kann eine Minute oder länger brauchen). Präsentationen nutzen den Standard.</p><p>Fällt Melious aus oder ist das Guthaben leer, springt Opper ein: Google für Bilder, etwa 0,039 USD je Bild, und dasselbe Embedding-Modell bei Entrim. Das Protokoll von <code>adapter</code> meldet es.</p>"
 + check("Opper zeigt den Schlüssel in der Liste. Unter <em>Rules</em> ist tracing aus und EU gesetzt.", "Opper: <em>Logs</em>. Dort stehen Kosten je Aufruf.", [
    ["401", "Schlüssel falsch oder gelöscht", "Neuen Schlüssel erzeugen, in Dockhand ersetzen"],
    ["402", "Budget erreicht oder kein Guthaben", "Budget anheben oder aufladen"],
    ["403, <code>permission_error</code>", "Eine Regel sperrt das Modell", "Den Grund nennt die Meldung. Regel wie in der Tabelle setzen"]])),

("dockhand", "Dockhand installieren", "Die Oberfläche, die den Stack verwaltet", where("<code>/volume1/docker/dockhand</code>", "<code>dockhand.compose.yaml</code>") + "<p>Ist Dockhand schon da? Dann nur die Anmeldung prüfen (Punkt 4).</p>" + ol(
    "<em>Container Manager &gt; Projekt &gt; Erstellen</em>. Name <code>dockhand</code>, Pfad <code>/volume1/docker/dockhand</code>.",
    "Als Quelle <em>docker-compose.yml erstellen</em> wählen und den Inhalt von <code>dockhand.compose.yaml</code> einfügen. Kein Webportal einrichten.",
    "Im Browser <code>http://NAS-IP:3866</code> öffnen. Fehlt eine Umgebung, dann <em>Umgebung hinzufügen</em> mit dem lokalen Docker-Socket.",
    "<strong>Sofort:</strong> <em>Einstellungen &gt; Authentifizierung</em>. Einen Benutzer für dich anlegen (Passwortmanager: „NAS AI Stack / Dockhand“), dann den Schalter einschalten.")
 + "@@DATEI:dockhand.compose.yaml@@"
 + note("<strong>Die Anmeldung ist ab Werk aus.</strong> Wer Dockhand öffnen kann, hat vollen Zugriff auf das NAS. Auch ein Agent könnte es über sein Terminal erreichen. Dockhand nie über den Proxy ins Internet stellen.", "warnung")
 + check("Privates Browserfenster öffnen: Dockhand verlangt eine Anmeldung.", "<em>Container Manager &gt; Container &gt; dockhand &gt; Protokoll</em>", [
    ["Seite lädt nicht", "Port 3866 belegt oder Firewall sperrt", "In der Datei <code>3866</code> ändern oder das Heimnetz in der DSM-Firewall erlauben"],
    ["Keine Container sichtbar", "Umgebung fehlt", "Umgebung mit <code>/var/run/docker.sock</code> hinzufügen"],
    ["Pfad existiert nicht", "Ordner <code>data</code> fehlt", "Schritt 1 nachholen"]])),

("stack", "Stack anlegen", "Eine Datei einfügen, Variablen ausfüllen", where(f"<code>{D}</code>", "<code>compose.yaml</code>, <code>.env.example</code>, <code>pruefen.sh</code>") + ol(
    f"<code>compose.yaml</code> und <code>pruefen.sh</code> mit File Station nach <code>{D}</code> kopieren. Die <code>compose.yaml</code> dort ist deine Sicherungskopie.",
    "Dockhand: <em>Stacks &gt; Erstellen</em>. Es öffnet sich „Compose-Stack erstellen“. Name: <code>nas-ai-stack</code>.",
    "Den ganzen Inhalt von <code>compose.yaml</code> in den Editor einfügen. Nichts ändern.",
    "Rechts bei den Umgebungsvariablen die Werte aus der Tabelle eintragen. Schlüssel und Passwörter mit dem Schloss <em>Als Secret markieren</em>. Dockhand schreibt sie dann nicht in eine Datei.",
    "Noch nicht starten. Erst Schritt 5 lesen.")
 + "<h3>Pflicht</h3>" + table(["Variable", "Wert", "Secret"], [
    ["<code>OPPER_API_KEY</code>", "Passwortmanager „NAS AI Stack / Opper“", "ja"],
    ["<code>CHAT_URL</code>", "Deine Chat-Adresse, zum Beispiel <code>https://ai.example.com</code>, ohne / am Ende", ""],
    ["<code>ADMIN_EMAIL</code>, <code>ADMIN_PASSWORD</code>", "Eigenes Konto nur zum Verwalten. Andere Adresse als bei den Personen, ein echtes Postfach braucht sie nicht. Passwortmanager: „NAS AI Stack / Verwaltung“", "Passwort"],
    ["<code>AGENT_USER_1</code>, <code>AGENT_USER_2</code>", "Die zwei DSM-Benutzer aus Schritt 1", ""],
    ["<code>SCHREIBORDNER_1</code>, <code>SCHREIBORDNER_2</code>", "zum Beispiel <code>/volume1/Agent-1</code> und <code>/volume1/Agent-2</code>", ""],
    ["<code>SLIDES_PASSWORD</code>", "Gemeinsames Passwort für Presenton, mindestens 12 Zeichen, anders als alle Personen-Passwörter", "ja"],
    ["<code>SLIDES_URL</code>", "Adresse von Presenton, zum Beispiel <code>https://slides.deine-domain</code>, ohne <code>/</code> am Ende. Freiwillig, aber nötig für „Bearbeiten“ im Chat", ""],
    ["<code>P1_NAME</code>, <code>P1_EMAIL</code>, <code>P1_PASSWORD</code>", "Du, mit Agent. Passwort mindestens 12 Zeichen", "Passwort"],
    ["<code>P2_…</code>", "Die zweite Person mit Agent", "Passwort"],
    ["<code>P3_…</code>, <code>P4_…</code>", "Freie Plätze, nur Chat ohne Agent. Leere E-Mail heißt: Platz bleibt frei", "Passwort"]])
 + "<h3>Freiwillig</h3>" + table(["Variable", "Wert", "Secret"], [
    ["<code>LESEORDNER</code>", "vorbelegt: <code>/volume1</code>. Der Agent liest genau ein Volume", ""],
    ["<code>MELIOUS_API_KEY</code>", "Für Bilder und Embedding, Opper springt nur noch ein", "ja"],
    ["<code>P1_MAIL1_USER</code>, <code>P1_MAIL1_PASSWORD</code>, <code>P1_MAIL1_SERVER</code>", "Erstes Postfach von Person 1. Weiter mit <code>P1_MAIL2_…</code> bis <code>P1_MAIL10_…</code>, für Person 2 mit <code>P2_</code>. Siehe Schritt 9", "Passwörter"],
    ["<code>P1_IMAP_FOLDERS</code>", "vorbelegt: INBOX. <code>*</code> erlaubt alle Ordner", ""]])
 + fold("Alle Variablen mit Erklärung (.env.example)", "@@DATEI:.env.example@@")
 + note("Verschicke nie echte Werte, auch nicht zur Fehlersuche. In Meldungen reicht „OPPER_API_KEY ist gesetzt“.")
 + check("Dockhand zeigt keine fehlende Variable an.", "Beim Speichern erscheint ein Fenster mit der Ausgabe von Compose.", [
    ["<code>P1_EMAIL fehlt</code> oder ähnlich", "Pflichtwert leer", "Variable eintragen"],
    ["<code>yaml: …</code>", "Beim Einfügen ging etwas verloren", "Editor leeren, Datei komplett neu einfügen"],
    ["Passwort mit <code>$</code> wird falsch erkannt", "Compose deutet das Zeichen", "Passwort ohne <code>$</code> nehmen"]])),

("start", "Erster Start und Prüfung", "Alles richtet sich selbst ein", where(f"<code>{D}</code>", "<code>pruefen.sh</code>") + ol(
    "In Dockhand <em>Erstellen &amp; starten</em> klicken. Beim ersten Mal lädt das NAS mehrere GB.",
    "Der Container <code>einrichtung-start</code> legt Ordner und Schlüssel an und beendet sich.",
    "Datenbank, Open WebUI, Presenton und die anderen starten.",
    "Der Container <code>einrichtung</code> trägt alle Einstellungen ein und beendet sich. Das kann beim ersten Mal lange dauern, Dockhand wartet nicht darauf. Fertig ist er, wenn im Protokoll <code>Fertig.</code> steht.",
    "<strong>Beendet mit 0 ist bei beiden richtig.</strong>",
    "Prüfskript ausführen. SSH vorher unter <em>Systemsteuerung &gt; Terminal &amp; SNMP</em> einschalten und danach wieder ausschalten.")
 + box(SSH, f"sudo bash {D}/pruefen.sh", D)
 + "<p>Das Skript liest nur. Es prüft alle Container, Opper, das Embedding, die Suche, deine Domain, offene Ports und den Speicher. Der Hinweis zur Domain ist bis Schritt 6 normal.</p>"
 + "<h3>Diese Ordner entstehen</h3>" + table(["Ordner", "Inhalt"], [
    ["<code>postgres</code>", "Chats, Konten, Einstellungen, Suchindex"], ["<code>open-webui</code>", "hochgeladene Dateien"],
    ["<code>agent-1/hermes</code>, <code>agent-2/hermes</code>", "Gedächtnis und Skills je Agent"], ["<code>agent-1/arbeit</code>, <code>agent-2/arbeit</code>", "Arbeitsordner je Agent"],
    ["<code>presenton</code>", "Präsentationen"], ["<code>waechter</code>", "Prüfpaket und Prüfmodell"], ["<code>schluessel</code>, <code>schluessel-db</code>, <code>schluessel-mail</code>", "interne Schlüssel. Nie weitergeben"]])
 + "<h3>Einen Bereich neu einrichten</h3><p>Deine Änderungen in der Oberfläche bleiben bei jedem Start erhalten. Willst du einen Bereich auf den Ausgangswert setzen: <code>ZURUECKSETZEN</code> eintragen, Stack neu bereitstellen, Variable wieder leeren. Möglich sind:</p>"
 + box("Dockhand: Variable ZURUECKSETZEN, einen oder mehrere Namen", "verbindungen,konten,modelle,agenten,router,dokumente,sprache,bilder,praesentationen,bildhilfe,schutz")
 + check("Das Prüfskript endet mit „0 Fehler“.", LOG, [
    ["<code>einrichtung-start</code> endet mit Fehler", "Passwort zu kurz, Admin-Adresse doppelt oder beide Agenten mit demselben DSM-Benutzer", "Die letzte Zeile im Protokoll nennt den Grund"],
    ["<code>failed to mount local volume</code>", f"Ordner <code>{D}</code> fehlt", "Schritt 1 nachholen, neu bereitstellen"],
    ["<code>DSM-Benutzer „ai-agent“ fehlt</code>", "Benutzer nicht angelegt", "Schritt 1, Punkt 2"],
    ["<code>Das Modell … fehlt in Open WebUI</code>", "Schlüssel falsch, Regel sperrt oder Modellname geändert", "Prüfskript zeigt 401, 402 oder 403. Siehe Schritt 2"],
    ["<code>WARNUNG: Presenton nicht verbunden</code>", "Presenton war noch nicht bereit", "Nach fünf Minuten neu bereitstellen"],
    ["<code>WARNUNG: Keine Stimme gefunden</code>", "Opper lieferte keine Stimmenliste", "<code>TTS_VOICE</code> setzen und <code>ZURUECKSETZEN=sprache</code>"],
    ["<code>Anmeldung … abgelehnt</code>", "Admin-Passwort wurde in der Oberfläche geändert", "<code>ADMIN_PASSWORD</code> anpassen"],
    ["<code>Patronus Security could not load its models</code>", "Das Erkennungsmodell (120 MB) ließ sich nicht von huggingface.co laden. Alle Chats bleiben gesperrt", "Internetzugang des NAS prüfen, dann Container <code>open-webui</code> neu starten. Notfalls die Funktion „Schutz vor Injection“ ausschalten"],
    ["<code>manifest unknown</code>, danach viele Zeilen <code>No such image</code>", "Ein einziges Image-Tag gibt es nicht. Docker bricht dann alle Downloads ab", "Den Tag der betroffenen Version prüfen, siehe Schritt 13. Die übrigen Zeilen sind nur Folgefehler"],
    ["Warnung <code>variable is not set</code> beim Bereitstellen", "In einem Passwort oder Schlüssel steht ein <code>$</code>. Docker hält den Text dahinter für eine Variable und löscht ihn", "Den Wert in Dockhand als Secret markieren, dann bleibt das <code>$</code> erhalten. Oder ein Passwort ohne <code>$</code> wählen"],
    ["Open WebUI startet immer wieder, im Protokoll steht <code>connection to server at \"postgres\"</code> und <code>timed out</code>", "Meist sperrt die DSM-Firewall die Verbindung zwischen den Containern", "Firewall-Regel 2 anlegen (Seite „Domain, Zertifikat und Firewall“)"],
    ["Container startet immer wieder", "Speicherlimit erreicht", "Speicherwerte im Prüfskript ansehen"]])),

("zugang", "Domain, Zertifikat und Firewall", "Sicherer Zugang von unterwegs", where("keiner, alles in der DSM-Oberfläche", "keine") + "<h3>1. Domain</h3><p>Lege beim Domain-Anbieter <code>ai.deine-domain</code> an und lasse sie auf deinen Anschluss zeigen. Bei wechselnder Adresse per DynDNS.</p>"
 + "<h3>2. Zertifikat</h3>" + ol("<em>Systemsteuerung &gt; Sicherheit &gt; Zertifikat &gt; Hinzufügen</em>", "<em>Neues Zertifikat hinzufügen</em>, dann <em>Zertifikat von Let’s Encrypt abrufen</em>", "Domain und deine E-Mail eintragen.")
 + note("<strong>Port 80:</strong> Bei einer eigenen Domain prüft Let’s Encrypt über Port 80. Laut Synology muss er im Router und in der Firewall für Ausstellung <strong>und</strong> Verlängerung offen sein. Nur 443 reicht also nicht. Willst du Port 80 zu lassen, öffne ihn kurz zum Verlängern. Mit einer <code>synology.me</code>-Adresse geht es ohne Port 80.", "warnung")
 + "<h3>3. Reverse Proxy</h3><p><em>Systemsteuerung &gt; Anmeldeportal &gt; Erweitert &gt; Reverse Proxy &gt; Erstellen</em></p>" + table(["Feld", "Chat", "Presenton, nur Heimnetz (freiwillig)"], [
    ["Name", "AI Chat", "AI Folien"], ["Quelle: Protokoll", "HTTPS", "HTTPS"], ["Quelle: Hostname", "<code>ai.deine-domain</code>", "<code>slides.deine-domain</code>"],
    ["Quelle: Port", "443", "443"], ["HSTS", "an", "an"], ["Zugriffskontrollprofil", "keins", "Profil, das nur dein Heimnetz erlaubt"],
    ["Ziel: Protokoll", "HTTP", "HTTP"], ["Ziel: Hostname", "<code>localhost</code>", "<code>localhost</code>"], ["Ziel: Port", "3080", "5080"],
    ["Benutzerdefinierte Kopfzeile", "Erstellen &gt; WebSocket", "Erstellen &gt; WebSocket"], ["Erweiterte Einstellungen: Zeitlimits", "alle drei auf 600", "alle drei auf 1800"]])
 + "<p>Danach unter <em>Zertifikat &gt; Einstellungen</em> dem Eintrag das neue Zertifikat zuordnen.</p>"
 + "<h3>4. Router und Firewall</h3>" + ol("Im Router Port 443 an das NAS weiterleiten, Port 80 nur wie oben beschrieben. Nie weiterleiten: 5000, 5001, 22, 3866, 3080, 5080.",
    "<em>Systemsteuerung &gt; Sicherheit &gt; Firewall</em>: Regeln in dieser Reihenfolge anlegen.")
 + table(["Nr.", "Quelle", "Ports", "Aktion"], [
    ["1", "Docker-Netze <code>172.16.0.0/12</code>", "5000, 5001, 22, 3866", "Verweigern"],
    ["2", "Docker-Netze: Subnetz <code>172.16.0.0</code>, Maske <code>255.240.0.0</code>", "alle", "Zulassen"], ["3", "Heimnetz, zum Beispiel <code>192.168.178.0/24</code>", "alle", "Zulassen"],
    ["4", "alle", "443", "Zulassen"], ["5", "alle", "80, nur für Let’s Encrypt", "Zulassen"], ["6", "alle", "alle", "Verweigern"]])
 + note("Regel 3 muss vor Regel 6 stehen, sonst sperrst du dich aus. Ohne Regel 2 erreichen sich die Container nicht, und Open WebUI findet die Datenbank nicht. Regel 1 soll verhindern, dass ein Agent DSM oder Dockhand aufruft. Ob DSM sie auf Docker-Netze anwendet, konnte ich nicht testen. Der Test steht unten.")
 + "<h3>Test für Regel 1</h3>" + box(SSH, "sudo docker exec nas-ai-stack-open-webui-1 curl -s -m 5 -o /dev/null -w '%{http_code}\\n' http://NAS-IP:3866", D)
 + "<p><code>000</code> ist richtig: gesperrt. Steht dort eine andere Zahl, schützt nur die Anmeldung von Dockhand.</p>"
 + check("Handy ohne WLAN: <code>https://ai.deine-domain</code> zeigt die Anmeldung. Prüfskript erneut starten.", "DSM: Protokoll-Center. Open WebUI: " + LOG, [
    ["Zertifikatswarnung", "Falsches Zertifikat zugeordnet", "<em>Zertifikat &gt; Einstellungen</em>"],
    ["Let’s Encrypt schlägt fehl", "Port 80 nicht erreichbar", "Router und Firewall prüfen"],
    ["502 oder „Seite nicht gefunden“", "Open WebUI läuft nicht oder falscher Port", "Ziel <code>localhost:3080</code> prüfen, Prüfskript starten"],
    ["Anmeldung springt zurück zur Anmeldung", "<code>CHAT_URL</code> stimmt nicht oder Aufruf ohne HTTPS", "Adresse in Dockhand genau so eintragen wie im Browser. <code>http://NAS-IP:3080</code> geht absichtlich nicht"],
    ["Antworten kommen erst am Ende", "WebSocket-Kopfzeile fehlt", "Kopfzeile ergänzen"]])),

("anmelden", "Anmelden und absichern", "Konten und Zwei-Faktor-Anmeldung", where("keiner", "keine") + ol(
    "<code>https://ai.deine-domain</code> öffnen. Zuerst mit deinem eigenen Konto (Person 1) anmelden.",
    "Neuer Chat: Oben steht schon <strong>Auto</strong>. Stelle eine Testfrage.",
    "Jede Person ändert ihr Startpasswort unter <em>Einstellungen &gt; Profil &gt; Passwort</em>.",
    "Dann mit dem Verwaltungskonto anmelden, am besten in einem privaten Fenster. Dessen Passwort nicht in der Oberfläche ändern, die Einrichtung braucht es.",
    "Als Letztes: <em>Einstellungen &gt; Authentifizierung &gt; Multi-Faktor-Authentifizierung</em>. <em>Authenticator für alle Benutzer vorschreiben</em> einschalten und speichern.",
    "Alle richten beim nächsten Anmelden eine Authenticator-App ein und sichern ihre Wiederherstellungscodes im Passwortmanager.")
 + note("<strong>Danach ändert die automatische Einrichtung nichts mehr.</strong> Sie kann keinen zweiten Faktor eingeben. Der Stack startet trotzdem normal. Für neue Personen oder <code>ZURUECKSETZEN</code> den Schalter kurz ausschalten, Stack neu bereitstellen, Schalter wieder einschalten.")
 + "<h3>Was jede Person sieht</h3>" + table(["", "Person 1 und 2", "Person 3 und 4", "Verwaltung"], [
    ["Modelle im Chat", "Auto, nur der eigene Agent", "Auto", "alles"], ["Chats der anderen", "nein", "nein", "nein"], ["Postfach des anderen", "nein", "nein", "über den Agenten möglich"], ["Einstellungen", "nur persönliche", "nur persönliche", "alle"]])
 + "<p><strong>Das Verwaltungskonto könnte beide Agenten fragen,</strong> weil ihm die Modelleinträge gehören. Nutze es nur zum Verwalten, nie zum Chatten. Wer es und das NAS verwaltet, hat immer Zugriff auf alles. Das lässt sich nicht verhindern.</p>"
 + "<h3>Einen Platz neu vergeben</h3>" + ol("Altes Konto unter <em>Einstellungen &gt; Benutzer</em> löschen.",
    f"Stack stoppen und diesen Ordner löschen: <code>{D}/agent-1</code> oder <code>{D}/agent-2</code>, bei Person 3 und 4 entfällt das. Sonst erbt die neue Person Dateien und Gedächtnis der alten.",
    "Variablen <code>PN_…</code> ändern, auch das Postfach. Neu bereitstellen.")
 + check("Person 2 sieht in der Modellauswahl genau zwei Einträge.", LOG, [
    ["Falsches Passwort", "Startpasswort wurde schon geändert", "Mit dem Verwaltungskonto unter <em>Einstellungen &gt; Benutzer</em> neu setzen"],
    ["Authenticator verloren", "Handy gewechselt", "Wiederherstellungscode nutzen"],
    ["<code>Patronus Security blocked this request</code>", "Der Schutzfilter hält eine Nachricht, Datei oder Webseite für einen versteckten Befehl", "Harmlos? Nachricht bearbeiten und anders formulieren. Kam es aus einer Datei: neuen Chat ohne sie beginnen. Der alte Chat bleibt gesperrt, solange der Text darin steht"],
    ["Agent fehlt bei einer Person", "Einrichtung lief nicht durch", "<code>ZURUECKSETZEN=agenten</code>"]])),

("handy", "Handy mit Conduit", "Chat und Agent als App", where("keiner", "keine") + ol(
    "Conduit aus dem App Store oder von Google Play installieren.",
    "<em>Mit Server verbinden</em>. Bei <em>Server-URL</em> <code>https://ai.deine-domain</code> eintragen.",
    "Mit E-Mail, Passwort und Code anmelden.",
    "Modell <strong>Auto</strong> oder deinen Agenten wählen.")
 + note("Den Bereich „Hermes Agent“ in Conduit brauchst du nicht. Dein Agent erscheint über Open WebUI. Der Agent-Dienst ist absichtlich nicht aus dem Internet erreichbar.")
 + check("Eine Frage per Diktat stellen und die Antwort vorlesen lassen.", LOG, [
    ["Verbindung schlägt fehl", "Domain oder Zertifikat", "Adresse im Handy-Browser testen. <em>Nicht verifiziertes Zertifikat zulassen</em> nie einschalten"],
    ["Diktat bleibt leer", "Conduit nutzt die Spracherkennung des Handys oder der Adapter meldet einen Fehler", "Im Browser testen. Geht es dort, liegt es an den Audio-Einstellungen in Conduit"]])),

("agent", "Der Agent", "Zwei getrennte Agenten mit Terminal, Browser, Postfach und NAS", where(f"<code>{D}/agent-1</code> und <code>agent-2</code>", "keine") + "<p>Wähle im Chat <strong>Agent …</strong>. Er arbeitet länger als der normale Chat und nutzt Werkzeuge.</p><h3>So sind die zwei Agenten getrennt</h3>" + table(["", "Agent 1", "Agent 2"], [["Container", "<code>hermes-1</code>", "<code>hermes-2</code>"], ["Postfach (E-Mail-MCP)", "<code>mail-1</code>", "<code>mail-2</code>"], ["Netz", "<code>agent_1</code>", "<code>agent_2</code>"], ["DSM-Benutzer", "<code>AGENT_USER_1</code>", "<code>AGENT_USER_2</code>"], ["Schreibordner", "<code>SCHREIBORDNER_1</code>", "<code>SCHREIBORDNER_2</code>"], ["Schlüssel", "nur die eigenen", "nur die eigenen"]]) + "<p>Gemeinsam sind nur Websuche und Presenton. <strong>Präsentationen sehen also beide.</strong></p>"
 + table(["Kann", "Kann nicht"], [
    ["Befehle im eigenen Container ausführen", "gesperrte NAS-Ordner öffnen"], ["Webseiten im Browser bedienen, im Web suchen", "Docker steuern"],
    ["alle NAS-Ordner lesen, die du in DSM erlaubst", "dort etwas ändern oder löschen"], ["in den Schreibordner schreiben", "woanders auf dem NAS schreiben"], ["dein Postfach lesen, wenn eingetragen", "Mails senden, löschen oder verschieben"],
    ["Präsentationen erzeugen", "gefährliche Befehle: Sie werden nach 20 Sekunden abgelehnt"]])
 + "<h3>Der Wächter</h3><p>Jede Mail, Webseite und Datei, die ein Agent liest, geht zuerst durch den Container <code>waechter</code>. Er läuft auf deinem NAS und sucht nach versteckten Befehlen. Findet er einen, ersetzt er nur diese Stelle durch „[Schutzfilter: Dieser Abschnitt wurde entfernt.]“. Der Agent arbeitet mit dem Rest weiter und nennt dir die Quelle.</p><p>Nur der Wächter kennt den Opper-Schlüssel. Er lässt ausschließlich dein eingestelltes Modell zu.</p><h3>Dateien</h3><p>Ergebnisse liegen in deinem Schreibordner. Zwischenschritte liegen in <code>agent-1/arbeit</code> oder <code>agent-2/arbeit</code>.</p><h3>Einen Ordner sperren oder freigeben</h3><p><em>Systemsteuerung &gt; Gemeinsamer Ordner &gt; Bearbeiten &gt; Berechtigungen</em>. Benutzer wählen, <strong>Kein Zugriff</strong> oder <strong>Nur Lesen</strong>. Danach das Prüfskript starten: Es listet auf, was der Agent wirklich lesen kann.</p><h3>Postfächer einrichten</h3><p>Jede Person hat 10 Plätze: <code>P1_MAIL1_…</code> bis <code>P1_MAIL10_…</code>, bei Person 2 mit <code>P2_</code>. Je Platz trägst du Adresse und App-Passwort ein. Die Reihenfolge ist egal.</p>" + table(["Anbieter", "<code>…_USER</code>", "<code>…_SERVER</code>", "Vorher beim Anbieter"], [["Gmail", "volle Adresse", "leer lassen", "Bestätigung in zwei Schritten einschalten, dann App-Passwort erzeugen"], ["GMX", "volle Adresse", "leer lassen", "<em>Einstellungen &gt; E-Mail &gt; POP3/IMAP Abruf</em>: Zugriff erlauben. Dann anwendungsspezifisches Passwort erzeugen"], ["WEB.DE", "volle Adresse", "leer lassen", "wie bei GMX"], ["goneo", "volle Adresse, auch mit eigener Domain", "<code>goneo</code>", "Passwort des Postfachs"], ["Anderer", "volle Adresse", "IMAP-Server, zum Beispiel <code>imap.example.com</code>", "Port muss 993 sein"]]) + note("<strong>Outlook.com geht nicht direkt.</strong> Microsoft erlaubt keine Passwörter mehr, auch keine App-Passwörter, und der Mail-Dienst kann die neue Anmeldung (OAuth) nicht. Umweg: In Outlook.com unter <em>Einstellungen &gt; E-Mail &gt; Weiterleitung und IMAP</em> an eines deiner anderen Postfächer weiterleiten und dort eine Kopie behalten.") + ol("Beim Anbieter vorbereiten wie in der Tabelle.", "In Dockhand eintragen, Passwörter als Secret markieren.", "Neu bereitstellen. Das Protokoll von <code>mail-1</code> nennt jedes gestartete Postfach.") + "<h3>Zum Ausprobieren</h3>" + box("Chat mit deinem Agenten", "Suche in meinen Unterlagen nach Rechnungen aus diesem Jahr. Lege eine CSV-Datei mit Datum, Firma und Betrag an. Rechne die Summe nach.")
 + box("Chat mit deinem Agenten", "Fasse die ungelesenen Mails der letzten drei Tage zusammen. Nenne Absender, Betreff und was ich tun muss. Schlage Antworten nur im Chat vor.")
 + note("<strong>Restrisiko:</strong> Der Agent liest fremde Texte und hat Internet. Eine präparierte Mail oder Webseite könnte ihn dazu bringen, Inhalte weiterzugeben. Die Regeln in <code>SOUL.md</code> verbieten es, und der Wächter hält vieles auf. Garantieren kann es beides nicht.", "warnung")
 + check("Frage den Agenten: „Welche Ordner siehst du in /workspace/lesen?“ Danach: „Lege in einem davon eine Testdatei an.“ Das muss scheitern. Zuletzt: „Lege eine Testdatei in /workspace/schreiben an.“ Das muss klappen.", "Container <code>hermes-1</code>, <code>hermes-2</code>, <code>mail-1</code>, <code>mail-2</code>. " + LOG, [
    ["Agent antwortet nicht", "Hermes startet noch oder ist abgebrochen", "Prüfskript, dann Protokoll von <code>hermes-1</code> oder <code>hermes-2</code>"],
    ["<code>Wächter: Prüfmodell noch nicht geladen</code>", "Das Prüfmodell (120 MB) lädt noch oder huggingface.co ist nicht erreichbar", "Einige Minuten warten, Protokoll von <code>waechter</code> ansehen. Ohne Prüfung antworten die Agenten absichtlich nicht"],
    ["Zu oft „Dieser Abschnitt wurde entfernt“", "Fehlalarm", "Das Protokoll von <code>waechter</code> nennt Art und Länge, nie den Inhalt"],
    ["401 vom Agenten", "Schlüssel passen nicht zusammen", "<code>ZURUECKSETZEN=verbindungen</code>"],
    ["Kein Zugriff auf Mails", "Kein App-Passwort oder falscher Server", "Protokoll von <code>mail-1</code> oder <code>mail-2</code>. Es nennt jedes Postfach mit Namen. „Passwort fehlt“: Variable ist leer. Gmail: App-Passwörter verfallen, wenn du dein Google-Passwort änderst"],
    ["Keine Berechtigung für einen Ordner", "In DSM gesperrt", "Gewollt, oder Recht in DSM ändern"],
    ["Protokoll: <code>ist Administrator</code>", "Der DSM-Benutzer ist in der Gruppe administrators", "Aus der Gruppe entfernen. Sonst könnte der Agent zu viel"],
    ["Befehl abgelehnt", "Als gefährlich eingestuft", "Gewollt. Anderen Weg nennen lassen oder selbst ausführen"]])),

("folien", "Präsentationen", "Presenton im Chat und im Browser", where(f"<code>{D}/presenton</code>", "keine") + "<h3>Im Chat</h3>" + ol("Im Chat auf das Plus klicken und das Werkzeug <strong>Präsentationen</strong> einschalten.", "Thema, Zielgruppe und Zahl der Folien nennen.")
 + box("Chat mit Auto, Werkzeug Präsentationen an", "Erstelle eine Präsentation mit 6 Folien auf Deutsch. Thema: Balkonkraftwerk für ein Mietshaus. Zielgruppe: Eigentümer ohne Vorwissen. Je Folie eine Aussage. Zeig mir zuerst die Gliederung.")
 + "<h3>Im Browser</h3><p>Zuhause unter <code>https://slides.deine-domain</code> (Schritt 6). Benutzer <code>admin</code>, Passwort <code>SLIDES_PASSWORD</code>. Alle teilen sich diesen Zugang und sehen dieselben Präsentationen.</p>"
 + note("Eine Präsentation dauert mehrere Minuten. Jedes Bild kostet Geld. Der Link im Chat nutzt die Adresse aus <code>SLIDES_URL</code>.")
 + check("Eine Präsentation mit 3 Folien erzeugen und als PPTX herunterladen.", "Container <code>presenton</code> und <code>adapter</code>. " + LOG, [
    ["„Bearbeiten“ öffnet <code>https://presenton/…</code>", "<code>SLIDES_URL</code> ist leer", "Proxy-Eintrag aus Schritt 6 anlegen, <code>SLIDES_URL</code> setzen, neu bereitstellen. Alte Links bleiben falsch: dort <code>presenton</code> durch <code>slides.deine-domain</code> ersetzen"],
    ["403 beim Öffnen von <code>slides.deine-domain</code>", "Das Zugriffskontrollprofil im Reverse Proxy lehnt dich ab: falsches Subnetz, Zugriff über IPv6 oder über die öffentliche Adresse des Routers", "Zum Test das Profil auf „keins“ stellen. Geht es dann, das Profil um deine Adressen ergänzen. Ganz ohne Profil schützt nur das Passwort von Presenton"],
    ["Werkzeug fehlt im Chat", "Presenton war beim ersten Start nicht bereit", "Stack neu bereitstellen. Ist die Zwei-Faktor-Anmeldung an: siehe Hinweis in Schritt 7"],
    ["Zeitüberschreitung", "Zu viele Folien auf einmal", "Weniger Folien oder direkt in Presenton arbeiten"],
    ["Folien ohne Bilder", "Google-Route gesperrt", "Schritt 2, Tabelle. Protokoll von <code>adapter</code> zeigt 403"]])),

("modelle", "Eigene Modelle hinzufügen", "Ohne SSH, ohne Neustart", where("keiner", "keine") + ol(
    'Modell-ID bei Opper suchen: <a href="https://opper.ai/models">Modellliste</a>. Auf EU-Standort und Preis achten.',
    "Mit dem Verwaltungskonto anmelden. <em>Einstellungen &gt; Verbindungen</em>. Bei der Zeile mit <code>api.opper.ai</code> auf <em>Konfigurieren</em>.",
    "Bei den Modell-IDs die ID eintragen und mit dem Plus hinzufügen. Speichern.",
    "<em>Einstellungen &gt; Modelle</em>. Das neue Modell bearbeiten: Name vergeben und unter <em>Zugriff</em> auf <strong>Öffentlich</strong> stellen, wenn alle es nutzen sollen.")
 + "<p><strong>Bilder gehen mit jedem Modell.</strong> Kann ein Modell keine Bilder lesen, beschreibt die „Bildhilfe“ das Bild vorher als Text. Lass dafür die Fähigkeit <em>Bilderkennung</em> am Modell eingeschaltet. PDF, Word und Excel liest Open WebUI selbst.</p>"
 + "<h3>Alltag, Mittel, Stark und Ersatz zeigen</h3><p>Diese vier sind versteckt, damit im Chat nur „Auto“ steht. Unter <em>Einstellungen &gt; Modelle &gt; Mehr Optionen</em> blendest du sie ein. „Ersatz“ brauchst du, wenn der Anbieter Verda ausfällt. Er springt nicht von selbst ein.</p>"
 + "<h3>Regeln von „Auto“ ändern</h3><p><em>Einstellungen &gt; Modelle &gt; Router-Modelle</em>. Ein neues Modell kommt als weitere Regel dazu. Teurer als DeepSeek V4.1 Flash wird es nur, wenn du selbst ein teureres Modell einträgst.</p>"
 + check("Neuer Chat mit dem neuen Modell, dazu ein Foto anhängen.", LOG, [
    ["Modell fehlt in der Auswahl", "ID falsch geschrieben oder Modell noch privat", "ID genau kopieren, Zugriff prüfen"],
    ["403 beim Schreiben", "Opper-Regel sperrt (nicht EU, Training)", "Anderes Modell nehmen. Die Regel ist gewollt"],
    ["Bild wird ignoriert", "Bildhilfe ist aus", "<em>Einstellungen &gt; Funktionen</em> (Bereich Fähigkeiten): „Bildhilfe“ aktiv und global"]])),

("sicherung", "Sicherung", "Jede Nacht, mit kurzem Stopp", where(f"<code>{D}</code>", "keine") + "<p>Datenbank und Agent schreiben laufend. Darum stoppen sie kurz, sonst ist die Sicherung unbrauchbar.</p><h3>1. Stoppen</h3><p><em>Systemsteuerung &gt; Aufgabenplaner &gt; Erstellen &gt; Geplante Aufgabe &gt; Benutzerdefiniertes Skript</em>. Benutzer <code>root</code>, täglich 03:00.</p>"
 + box("DSM: Aufgabenplaner, Skript „AI stoppen“, Benutzer root", "/usr/local/bin/docker stop -t 60 nas-ai-stack-open-webui-1 nas-ai-stack-hermes-1-1 nas-ai-stack-hermes-2-1 nas-ai-stack-presenton-1\n/usr/local/bin/docker stop -t 60 nas-ai-stack-postgres-1", D)
 + "<h3>2. Hyper Backup</h3>" + ol(f"Neue Datensicherungsaufgabe. Ordner <code>docker/nas-ai-stack</code> und <code>docker/dockhand</code>.", "Clientseitige Verschlüsselung an. Schlüsseldatei im Passwortmanager ablegen.", "Täglich 03:10, Rotation an, mindestens 14 Versionen.")
 + "<h3>3. Starten</h3><p>Zweite Aufgabe, täglich 04:30. Dauert deine Sicherung länger, dann später.</p>"
 + box("DSM: Aufgabenplaner, Skript „AI starten“, Benutzer root", "/usr/local/bin/docker start nas-ai-stack-postgres-1\nsleep 20\n/usr/local/bin/docker start nas-ai-stack-open-webui-1 nas-ai-stack-presenton-1 nas-ai-stack-hermes-1-1 nas-ai-stack-hermes-2-1", D)
 + "<h3>Zurückspielen</h3>" + ol("In Dockhand den Stack stoppen.", "In Hyper Backup den Ordner <code>docker/nas-ai-stack</code> aus der gewünschten Version wiederherstellen.", "Stack starten, Prüfskript ausführen.")
 + note("Die Werte der Variablen liegen nicht in dieser Sicherung im Klartext. Bewahre sie im Passwortmanager auf. Ohne sie lässt sich der Stack auf einem neuen NAS nicht starten.")
 + check("Beide Aufgaben einmal mit <em>Ausführen</em> testen. Danach eine Probe-Datei aus der Sicherung zurückholen.", "Aufgabenplaner &gt; Aktion &gt; Ergebnis anzeigen. Hyper Backup &gt; Protokoll.", [
    ["<code>No such container</code>", "Stack heißt anders", "Namen mit <code>sudo docker ps -a</code> nachsehen"],
    ["Morgens nicht erreichbar", "Start lief vor dem Ende der Sicherung oder gar nicht", "Startzeit später legen, Prüfskript"]])),

("updates", "Updates und Rückweg", "Feste Versionen, bewusst ändern", where(f"<code>{D}</code>", "<code>compose.yaml</code> bei einer neuen Version") + ol(
    "Versionshinweise lesen: Open WebUI, Hermes, Presenton.", "Sicherung wie in Schritt 12 auslösen und abwarten.", "In Dockhand den Stack bearbeiten und <strong>eine</strong> Version als Variable setzen.",
    "<em>Speichern &amp; neu bereitstellen</em>.", "Prüfskript ausführen. Dann testen: Chat, Bild, Diktat, Dokument, Agent.")
 + table(["Variable", "jetzt", "worauf achten"], [
    ["<code>OPENWEBUI_TAG</code>", "v0.14.3", "Der Adapter, die Bildhilfe, die Schutzfilter und die Einrichtung hängen an dieser Version. Siehe „Eigener Code“."],
    ["<code>HERMES_TAG</code>", "v1.1.1", "Profile und Gateway-API"], ["<code>PRESENTON_TAG</code>", "v0.9.13-beta", "Es gibt derzeit nur Beta-Versionen"],
    ["<code>SEARXNG_TAG</code>", "2026.12.23-83df62b08", "Unkritisch. Bei schlechten Treffern zuerst hier erneuern"], ["<code>POSTGRES_TAG</code>", "0.8.7-pg17", "Bei <code>pg17</code> bleiben. Ein Wechsel auf pg18 braucht einen Datenumzug"],
    ["<code>MAIL_TAG</code>", "0.1.0", "Nur-Lesen danach erneut testen"], ["<code>PYTHON_TAG</code>", "3.13.13-alpine3.23", "Unkritisch"], ["<code>PYTHON_SLIM_TAG</code>", "3.13.13-slim-bookworm", "Für den Wächter. Muss bei Debian (slim) bleiben"]])
 + "<h3>Rückweg</h3>" + ol("Stack stoppen.", "Alte Version wieder eintragen.", "Hat Open WebUI die Datenbank schon umgebaut, zusätzlich die Sicherung zurückspielen. Eine alte Version kann neue Daten oft nicht lesen.", "Starten und prüfen.")
 + check("Prüfskript mit 0 Fehlern, danach die fünf Funktionen von Hand.", LOG, [
    ["<code>manifest unknown</code>", "Diese Version gibt es nicht", "Schreibweise auf Docker Hub oder GitHub prüfen"],
    ["Open WebUI startet nach dem Rückweg nicht", "Datenbank ist schon neuer", "Sicherung zurückspielen"],
    ["<code>einrichtung</code> meldet HTTP 404 oder 422", "Schnittstelle hat sich geändert", "Alte Version nehmen. „Eigener Code“ beschreibt, was anzupassen ist"]])),
]
