# AeroControl Observer — development bootstrap
Nie jest to kompletna aplikacja 1.0 ani paczka produkcyjna. Bazowy kod alpha.1 jest zachowany. Nowy moduł geometrii jest niezintegrowany. Makieta UI działa offline na danych syntetycznych.

1. Otwórz `design/observer-concept.html` dla koncepcji wyglądu.
2. Przeczytaj `docs/SPEC-1.0.md` (wszystkie 15 decyzji) i `AGENTS.md` (zasady współpracy).
3. Rozpakuj zawartość katalogu do nowego prywatnego repo GitHub `AeroControl-Observer`. Nie wrzucaj archiwum jako jedynego pliku, tylko jego zawartość. `main` zachowaj jako bazę, utwórz `develop`; osobne branche wg `docs/workstreams/`.
4. Włącz GitHub Actions i wymagaj zielonego CI oraz review dla merge do `develop` i `main`. Workflow sprawdza istniejący kod Python; rozbudować o frontend i pełne testy przy integracji. Nie jest jeszcze zweryfikowany na GitHub.
5. Lokalnie: `python -m unittest discover -s tests -v`, `python tests/smoke_http.py`, `PYTHONPATH=. python tests/smoke_ha.py`.
6. Właściciel przekazuje Desmondowi `docs/workstreams/10-desmond-qa.md` oraz konkretny SHA zintegrowanego RC. Nie uruchomiono agentów z tej rozmowy.

Status: HOLD LIVE, HOLD external, NO-GO 1.0. Przed wdrożeniem wymagane wszystkie kryteria. Brak danych GPS, tokenów i prywatnych zdjęć w repo.
