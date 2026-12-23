# Flight Data

Branch: `feature/flight-data`

Przeczytaj AGENTS.md i docs/SPEC-1.0.md. Bazuj na zatwierdzonym commicie Architecta (dla Architecta: na bazie alpha).

## Zadanie
Adaptery adsb.fi v3 i opcjonalnego adsb.lol, pełny snapshot ruchu, katalog typów/rejestracji, freshness, dedup, limiter, cache, failover, licencje.

## Kryteria i dowody
OBS-03,06,11; 429, 5xx, timeout, malformed, duplikaty, globalny budżet dla wielu stref; brak LIVE bez zgody.

## Dostarcz
Kod i testy w swoim zakresie, README zmian, wynik poleceń, commit SHA, macierz zgodności i jawne blokery. PR do develop (QA: raport do qa/rc1). Nie deklaruj wykonania niewykonanych testów.
