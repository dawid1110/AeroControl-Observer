# DevOps

Branch: `feature/deployment`

Przeczytaj AGENTS.md i docs/SPEC-1.0.md. Bazuj na zatwierdzonym commicie Architecta (dla Architecta: na bazie alpha).

## Zadanie
Compose/systemd, HTTPS/VPN, CI, SBOM, dependency audit, backup/restore, rollback, secrets, monitoring, soak.

## Kryteria i dowody
OBS-12,15; Proxmox real, trzy serie pomiarów, 24 h soak, rollback, brak publicznego portu, raport wersji i sum.

## Dostarcz
Kod i testy w swoim zakresie, README zmian, wynik poleceń, commit SHA, macierz zgodności i jawne blokery. PR do develop (QA: raport do qa/rc1). Nie deklaruj wykonania niewykonanych testów.
