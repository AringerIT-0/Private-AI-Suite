<div align="center">
  <h1>NAS AI Stack</h1>
  <h2>Privater AI-Chat. Auf deinem NAS.</h2>
  <h3>Chat, Agenten, Dokumente, Bilder und Sprache für bis zu vier Personen.</h3>
  <p>Eine Datei, ein Stack, automatische Einrichtung. Für Synology-NAS mit Docker.</p>
  <p>
    <a href="#installation">Installation</a> ·
    <a href="#was-es-kann">Funktionen</a> ·
    <a href="#aufbau">Aufbau</a> ·
    <a href="#variablen">Variablen</a> ·
    <a href="#sicherheit">Sicherheit</a> ·
    <a href="#dokumentation">Dokumentation</a>
  </p>
  <p>
    <img src="https://img.shields.io/badge/Version-0.21.0-52525b?style=flat-square&labelColor=27272a" alt="Version 0.21.0" />
    <img src="https://img.shields.io/badge/Synology-DSM%207-52525b?style=flat-square&labelColor=27272a" alt="Synology DSM 7" />
    <img src="https://img.shields.io/badge/Architektur-amd64-52525b?style=flat-square&labelColor=27272a" alt="Architektur amd64" />
    <img src="https://img.shields.io/badge/Open%20WebUI-v0.14.3-52525b?style=flat-square&labelColor=27272a" alt="Open WebUI v0.14.3" />
    <img src="https://img.shields.io/badge/Sprache-Deutsch-52525b?style=flat-square&labelColor=27272a" alt="Sprache Deutsch" />
  </p>
</div>

<p align="center">
  <a href="bilder/chat-router.png"><img src="bilder/chat-router.png" alt="Chat mit geöffneter Modellauswahl: Alltag, Agent Alex, Auto und Stark. Über der Antwort steht Auto und dahinter die gewählte Route Stark." width="100%" /></a><br />
  <sub>„Auto“ hat für diese Frage die Route „Stark“ gewählt. Testumgebung mit Beispieldaten, die Antworten sind nachgestellt.</sub>
</p>

## Was es kann

<table>
  <tr>
    <td width="50%" valign="top">
      <a href="bilder/chat-alltag.png"><img src="bilder/chat-alltag.png" alt="Kurze Frage, beantwortet über die Route Alltag" width="100%" /></a><br />
      <strong>Modell automatisch wählen</strong><br />
      Einfache Fragen gehen an „Alltag“, mittlere an „Mittel“, schwierige an „Stark“. Es ist immer dasselbe Modell, nur die Denkstufe steigt. Die gewählte Route steht über jeder Antwort.
    </td>
    <td width="50%" valign="top">
      <a href="bilder/modelle.png"><img src="bilder/modelle.png" alt="Modellübersicht mit Freigaben für jedes Modell" width="100%" /></a><br />
      <strong>Rechte je Person</strong><br />
      Zwei Personen haben je einen eigenen Agenten. In ihrer Auswahl steht nur der eigene.
    </td>
  </tr>
</table>

- **Agenten:** zwei getrennte Hermes-Container mit Terminal, Browser und Websuche. Jeder hat ein eigenes Netz, eigene Schlüssel und einen eigenen DSM-Benutzer.
- **E-Mail lesen:** bis zu zehn Postfächer je Agent, nur lesend. Der Agent bekommt das Passwort nicht zu sehen.
- **Dateien auf dem NAS:** Die Agenten lesen, was ihr DSM-Benutzer lesen darf. Schreiben dürfen sie nur in einen Ordner.
- **Dokumente:** PDFs und Texte hochladen und durchsuchen, mit PostgreSQL und pgvector.
- **Bilder, Diktat und Vorlesen:** über Opper, Bilder mit FLUX.2 über Melious, wahlweise schnell oder langsam und etwas besser.
- **Präsentationen:** Folien aus dem Chat heraus mit Presenton.
- **Handy:** nutzbar mit der App Conduit.

> In der Voreinstellung zeigt die Auswahl nur „Auto“ und den eigenen Agenten. „Alltag“, „Mittel“ und „Stark“ blendest du in den Einstellungen unter *Modelle* ein. Die Screenshots stammen aus der Version ohne „Mittel“.

## Installation

**Voraussetzungen**

| | |
|---|---|
| NAS | Synology mit x86-64-Prozessor, DSM 7 und Container Manager |
| Arbeitsspeicher | Die Grenzwerte aller Container ergeben zusammen 15,6 GB. Empfohlen sind 32 GB. |
| Konto | API-Schlüssel von [Opper](https://opper.ai) |
| Zugang | Eigene Domain oder Synology-DDNS mit Zertifikat |

Die ausführliche Anleitung mit allen Schritten steht in `anleitung.html`. GitHub zeigt davon nur den Quelltext: Datei herunterladen und im Browser öffnen.

<details>
<summary><strong>1. DSM vorbereiten</strong> · Ordner und Benutzer</summary>

- Ordner `/volume1/docker/nas-ai-stack` anlegen, oder einen anderen Ordner in `DATEN` eintragen.
- Zwei DSM-Benutzer für die Agenten anlegen, zum Beispiel `ai-agent` und `ai-agent-2`. Ihre Ordnerrechte bestimmen, was die Agenten lesen.
- Je Agent einen Ordner zum Schreiben anlegen.

</details>

<details>
<summary><strong>2. Stack anlegen</strong> · Dockhand oder Docker Compose</summary>

**Mit Dockhand:** `dockhand.compose.yaml` im Container Manager starten. In Dockhand einen Stack `nas-ai-stack` anlegen, den Inhalt von `compose.yaml` einfügen und die Variablen aus `.env.example` eintragen. Schlüssel und Passwörter als **Secret** markieren.

**Ohne Dockhand,** per SSH:

```sh
cp .env.example .env
# .env ausfüllen, Passwörter mit $ in einfache Anführungszeichen setzen
sudo docker compose up -d
```

</details>

<details>
<summary><strong>3. Firewall</strong> · nur wenn die DSM-Firewall an ist</summary>

Container erreichen sich sonst nicht, und Open WebUI findet die Datenbank nicht.

| Quelle | Ports | Aktion |
|---|---|---|
| Subnetz `172.16.0.0`, Maske `255.240.0.0` | alle | Zulassen |

Die Regel muss über „Alles verweigern“ stehen. Die vollständige Liste steht in der Anleitung.

</details>

<details>
<summary><strong>4. Reverse Proxy</strong> · Zugang über HTTPS</summary>

| Feld | Quelle | Ziel |
|---|---|---|
| Protokoll | HTTPS | **HTTP** |
| Hostname | deine Domain | `localhost` |
| Port | 443 | `3080` |

Dazu unter *Benutzerdefinierte Kopfzeile* den Eintrag *WebSocket* erstellen. Für Presenton einen zweiten Eintrag mit Ziel-Port `5080` anlegen und die Adresse in `SLIDES_URL` eintragen. `CHAT_URL` muss genau der Adresse im Browser entsprechen, ohne `/` am Ende.

</details>

<details>
<summary><strong>5. Prüfen</strong> · alles in Ordnung?</summary>

Im Protokoll von `einrichtung` steht am Ende `Fertig.`. Danach das Prüfskript in den Datenordner legen und starten. Es liest nur.

```sh
sudo bash /volume1/docker/nas-ai-stack/pruefen.sh
```

</details>

## Aufbau

```mermaid
flowchart LR
  B["Browser und Conduit"] -->|HTTPS| P["DSM-Proxy"] --> W["Open WebUI"]
  W --> D[("PostgreSQL")]
  W --> S["SearXNG"]
  W --> F["Presenton"]
  W --> O["Opper"]
  W --> A1["Agent 1"]
  W --> A2["Agent 2"]
  A1 --> M1["E-Mail 1"]
  A2 --> M2["E-Mail 2"]
  A1 --> G["Wächter"]
  A2 --> G
  G --> O
```

| Dienst | Aufgabe |
|---|---|
| [Open WebUI](https://github.com/open-webui/open-webui) | Oberfläche, Konten, Rechte, Dokumente |
| [Hermes Agent](https://github.com/NousResearch/hermes-agent) | Die zwei Agenten |
| [imap-mcp](https://github.com/evox95/imap-mcp) | Postfächer lesen |
| [Presenton](https://github.com/presenton/presenton) | Präsentationen |
| [SearXNG](https://github.com/searxng/searxng) | Websuche |
| [pgvector](https://github.com/pgvector/pgvector) | Datenbank und Suche in Dokumenten |
| `waechter` | Eigener Code: sucht nach versteckten Befehlen in dem, was die Agenten lesen |
| `adapter` | Eigener Code: übersetzt Diktat und Bilder für die Anbieter |
| `einrichtung` | Eigener Code: richtet alles beim ersten Start ein |

## Variablen

Alles Persönliche steht in Variablen, nichts davon in den Dateien. Die vollständige Liste mit Erklärungen ist `.env.example`.

| Variable | Bedeutung | Pflicht |
|---|---|---|
| `OPPER_API_KEY` | Schlüssel für die Modelle | ja |
| `CHAT_URL` | Adresse des Chats | ja |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | Konto nur zum Verwalten | ja |
| `P1_NAME`, `P1_EMAIL`, `P1_PASSWORD` | Person 1, ebenso `P2_` bis `P4_` | Person 1 |
| `AGENT_USER_1`, `AGENT_USER_2` | DSM-Benutzer der Agenten | ja |
| `SCHREIBORDNER_1`, `SCHREIBORDNER_2` | Ordner, in die die Agenten schreiben | ja |
| `SLIDES_PASSWORD` | Passwort für Presenton | ja |
| `SLIDES_URL` | Adresse von Presenton, nötig für „Bearbeiten“ im Chat | nein |
| `P1_MAIL1_USER`, `P1_MAIL1_PASSWORD` | Postfächer, bis zu zehn je Agent | nein |
| `MELIOUS_API_KEY` | Bilder und Embedding über Melious. Opper springt bei Ausfall ein | nein, empfohlen |
| `STACK_NAME`, `WEBUI_NAME`, `DATEN`, `DB_NAME` | Namen und Datenordner. `DB_NAME` nur vor dem ersten Start ändern | nein |
| `MODEL`, `IMAGE_MODEL`, `EMBEDDING_MODEL` | Andere Modelle verwenden | nein |

## Sicherheit

- **Nur Port 443 von außen.** Chat und Presenton lauschen nur auf `127.0.0.1`.
- **Registrierung ist aus.** Konten gibt es nur für eingetragene Personen.
- **Schutz vor versteckten Befehlen** läuft auf dem NAS. Er senkt das Risiko, schließt es aber nicht aus.
- **Agenten lesen viel und haben Internetzugang.** Vertrauliche Ordner, Backups und den Ordner `docker` für ihre DSM-Benutzer sperren.
- **Die Modelle laufen nicht auf dem NAS.** Fragen, Dokumentauszüge und gelesene Mails gehen an die gewählten Anbieter. Region, Speicherung und Training legst du über die Regeln in Opper fest, siehe Anleitung.
- **Keine echten Werte ins Repo.** `.gitignore` schließt `.env` aus.

## Dokumentation

| Datei | Inhalt |
|---|---|
| `anleitung.html` | Alle Schritte, Einstellungen, eigener Code, Teststand |
| `.env.example` | Alle Variablen |
| `pruefen.sh` | Prüfskript für das NAS |
| `CHANGELOG.md` | Änderungen je Version |

<details>
<summary><strong>Selbst anpassen</strong></summary>

`compose.yaml` und `anleitung.html` werden erzeugt. Änderungen gehören nach `src/` und `doku/`:

```sh
python3 tools/build.py    # erzeugt compose.yaml
python3 doku/bauen.py     # erzeugt anleitung.html
```

</details>

## Stand

Version 0.21.0 ist eine frühe Fassung. Einrichtung, Rechte und Router sind mit echtem Open WebUI getestet, die übrigen Dienste und Anbieter dabei nur nachgebildet. Was noch offen ist, steht in der Anleitung unter „Kosten und Teststand“.

## Lizenzen

Die Filter in `src/fremd/` stammen von [Patronus](https://github.com/patronus-protect/patronus-security) und stehen unter der MIT-Lizenz, der Text steht im Dateikopf. Für die eingebundenen Dienste gelten deren eigene Lizenzen. Dieses Projekt gehört zu keinem der genannten Anbieter.
