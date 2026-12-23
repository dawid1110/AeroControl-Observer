# Instrukcje współpracy AeroControl Observer
Źródło prawdy: docs/SPEC-1.0.md. Nie zmieniaj zakresu bez decyzji właściciela. Pracuj na osobnym branchu; żaden agent nie ma automatycznie prawa do merge. Najpierw Architect zatwierdza kontrakty i pliki należące do poszczególnych modułów. Kolejne PR zawierają kod, testy, dowody, dokumentację i migracje. Nie przepisuj testów tak, aby przechodziły. Nie importuj NextGen. Nie włączaj LIVE ani dostępu zewnętrznego, nie korzystaj z płatnych API. Dane syntetyczne jawnie DEMO. Nie przechowuj tokenów ani lokalizacji użytkownika w Git. Zachowuj historię zmian i zgłaszaj blokery. Role są planem pracy; nie oznaczają uruchomienia agentów.

## Integracja
1. Architect: kontrakty, struktura katalogów i fixtures, decyzje ADR, migracje; PR bazowy.
2. Równolegle Flight Data, Prediction, Location, UX/UI, PWA, Weather, Spotting, DevOps; używają fixtures i kontraktów. Każdy moduł zgłasza potrzebne zmiany kontraktów Architectowi.
3. Architect scala po review i testach CI. DevOps przygotowuje izolowane środowisko QA.
4. Desmond niezależnie audytuje commit RC; defekty wracają do właścicieli modułów; retest na nowym SHA.
5. Dopiero po GO i zatwierdzeniu właściciela tag v1.0.0 i wdrożenie. Nie taguj tej paczki jako 1.0.

Zadania szczegółowe: docs/workstreams/*.md.
