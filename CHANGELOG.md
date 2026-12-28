# Änderungen

## 0.21.0

- Zwei Bildmodelle im Chat: „Bilder schnell“ (Standard) und „Bilder langsam, etwas besser“.
- Embedding läuft über Melious, wenn ein Schlüssel eingetragen ist.
- Fällt Melious aus, springt Opper für Bilder und Embedding ein.
- Agenten fragen vor jeder Präsentation nach und erzeugen sie nicht von selbst neu.

## 0.20.0

- Bilder mit FLUX.2 über Melious (EU, kein Training) statt direkt über Black Forest Labs. `BFL_API_KEY` entfällt, neu ist `MELIOUS_API_KEY`.
- `MELIOUS_IMAGE_MODEL` wählt zwischen `flux-2-dev` (schöner) und `flux-2-klein-9b` (schneller).
- Der Adapter passt die Bildgröße an die erlaubten Werte von Melious an.

## 0.19.0

- Mit `BFL_API_KEY` ist FLUX 3 Klein Standard für Bilder, im Chat und in Präsentationen. Ohne Schlüssel bleibt es bei Google.

## 0.18.0

- Neue Stufe „Mittel“: „Auto“ wählt jetzt zwischen drei Denkstufen desselben Modells.
- Bilder: Gemini 2.5 Flash Image als Vorgabe, je Bild deutlich günstiger. Google schaltet es voraussichtlich im März 2027 ab, danach `IMAGE_MODEL` ändern.

## 0.17.1

- Neue Variable `SLIDES_URL`: Links zu Präsentationen im Chat zeigen auf die eigene Adresse statt auf `https://presenton`.
- Agenten sind von der Kontextverdichtung in Open WebUI ausgenommen. Hermes meldet die Summe aller Schritte, die Anzeige lag dadurch weit über der Grenze.
- Anleitung: Hilfe bei 403 vor Presenton.

## 0.17.0

- Erste öffentliche Fassung mit neutralen Namen. Stack, Oberfläche, Datenordner und Datenbank sind über Variablen wählbar.
- README mit Screenshots.
- Das Bereitstellen wartet nicht mehr auf das Ende der Einrichtung.
- Anleitung: Firewall-Regel für die Docker-Netze ergänzt.
