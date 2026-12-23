# Desmond QA

Branch: `qa/rc1`

Przeczytaj AGENTS.md i docs/SPEC-1.0.md. Bazuj na zatwierdzonym commicie Architecta (dla Architecta: na bazie alpha).

## Zadanie
Niezależny audyt całego RC na wskazanym SHA; nie modyfikuj kodu produkcyjnego i nie osłabiaj asercji. Opracuj niezależne testy i reprodukcje.

## Kryteria i dowody
Macierz OBS-01–15 PASS/FAIL/BLOCKED/NOT RUN, surowe logi, SHA, nowe zgłoszenia OBS-QA-001+, rozróżnij mock i real, niezależne GO/NO-GO; HOLD LIVE/external do zgody.

## Dostarcz
Kod i testy w swoim zakresie, README zmian, wynik poleceń, commit SHA, macierz zgodności i jawne blokery. PR do develop (QA: raport do qa/rc1). Nie deklaruj wykonania niewykonanych testów.
