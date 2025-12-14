## Collatz-Visualisierung

Ein kleines Tkinter-Tool, das die Collatz-Vermutung (3x + 1) für eine beliebige Startzahl als Liniendiagramm darstellt.

### Starten

```bash
poetry install           # einmalig, damit das Paket im venv sichtbar ist
poetry run collatz       # oder: poetry run python -m 3xplus1
```

Danach die gewünschte Zahl im Feld eingeben, Enter drücken oder auf „Visualisieren“ klicken. Die Zahl muss positiv sein; das Diagramm zeigt den Verlauf, die Schrittanzahl und das Maximum der Folge.
