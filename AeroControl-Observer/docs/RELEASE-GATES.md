# Alpha.1 — status
- PASS: 21 testów jednostkowych, rzeczywiste HTTP loopback DEMO, blokada LIVE, rzeczywisty HTTP do symulowanego HA, test Chromium mobilnego viewportu przez set_content; file:// blokowane przez środowisko (odrębny log), nie przetestowano otwarcia pliku na Androidzie.
- NOT RUN: ADS-B live, HA rzeczywiste, telefon fizyczny, niezawodność po awarii procesu w trakcie wysyłki, backup/restore na VM, soak 1/6/24 h, Proxmox, dokładność CPA na oznaczonych prawdziwych lotach.
- OPEN: kategorie z katalogu, UI konfiguracji, potwierdzenie przelotu z danych historycznych (nie tylko prognoza), opcjonalne reguły obecności HA, quiet hours, failover i bezpieczne wdrożenie. Brak geometrii lotniska jest świadomą zmianą zakresu, nie regresją NextGen.
- Przed LIVE: niezależny QA, zatwierdzenie źródła i limitów, test HA na urządzeniu, pomiary trafności na rzeczywistym zanonimizowanym zbiorze, soak i bezpieczne uruchomienie lokalne.
