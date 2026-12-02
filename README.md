# CRM Light

Kleiner CRM-Prototyp für kleine Unternehmen: Kunden, Kontakte und Vertriebschancen (Opportunities) verwalten und die Vertriebspipeline mit gewichtetem Forecast auswerten. Entstanden im DVA-Seminar „Webbasierte Business Applications“ an der Technischen Hochschule Augsburg.

## Funktionen

- Kunden und zugehörige Kontakte anlegen, bearbeiten und löschen
- Opportunities mit Wert, Phase und erwartetem Abschlussdatum erfassen
- Phase einer Opportunity auf dem Pipeline-Board per Ziehen und Ablegen oder in der Liste ändern
- Aktivitäten je Kunde festhalten (Anruf, Termin, E-Mail, Notiz)
- Pipeline nach Phase und Gesamtwert als Board und Diagramm, wahlweise für einen einzelnen Kunden
- Gewichteter Forecast anhand fester Phasenwahrscheinlichkeiten
- Suche und Filter für Kunden und Opportunities

Bewusst nicht enthalten: Anmeldung und Rollen, E-Mail-Synchronisation, Kampagnen.

## Technik

| Bereich | Technologie |
|---|---|
| Frontend | Vue 3, Vite, Vue Router, Apache ECharts |
| Backend | FastAPI, SQLModel |
| Datenbank | SQLite |
| Tests | pytest |

Geldbeträge werden als ganze Cent gespeichert, damit Summen nicht durch Rundungsfehler von Gleitkommazahlen verfälscht werden.

## Lokal starten

Voraussetzungen: [uv](https://docs.astral.sh/uv/) und [Node.js](https://nodejs.org/).

Backend starten (Terminal 1):

```bash
cd backend
uv sync
uv run python seed.py
uv run uvicorn app.main:app --reload
```

Frontend starten (Terminal 2):

```bash
cd frontend
npm install
npm run dev
```

Die App läuft danach unter <http://localhost:5173>. Die automatisch erzeugte API-Dokumentation liegt unter <http://127.0.0.1:8000/docs>.

`seed.py` legt fiktive Demodaten an und ändert eine bereits befüllte Datenbank nicht.

## Tests

```bash
cd backend
uv run pytest
```
