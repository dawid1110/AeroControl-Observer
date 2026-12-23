# AeroControl Observer 1.0 — specyfikacja zakresu
Data: 2026-12-23. Decyzja właściciela: B — wszystkie uzgodnione funkcje przed pierwszym wdrożeniem użytkowym. Kolejność implementacji wewnętrznej nie oznacza zgody na częściowe wdrożenie. Projekt niezależny od NextGen. Wersja bazowa 0.1.0-alpha.1; pakiet deweloperski NIE jest wersją 1.0.

## Cel i decyzje 1–15
| ID | Wymaganie | Kryterium akceptacji |
|---|---|---|
| OBS-01 | Wiele zapisanych lokalizacji z wysokością obserwatora i regułami | Zapis, edycja, usunięcie, restart bez utraty ustawień; konfiguracje niezależne. |
| OBS-02 | Sektory: edytor mapowy, warstwa satelitarna i parametry numeryczne | Wiele sektorów, zakres azymutu przez 0°, dystans, wysokość, minimalna elewacja i maski przeszkód; podgląd przed zapisem. |
| OBS-03 | Hybrydowy radar 2D: radar, mapa uliczna, satelita | Wszystkie dostępne świeże samoloty w monitorowanym obszarze, również poza sektorami i filtrami alertów; ślady, predykcja, zasięg, wyróżnienie, jasny/ciemny. Brak 3D. |
| OBS-04 | Wieloetapowe alerty | Wczesny, wyjdź teraz, wejście do sektora, anulowanie; indywidualnie włączane. Domyślnie pierwsze dwa. Zmiany kursu, brak danych i wygaśnięcie nie mogą tworzyć fałszywych alertów o aktualnej pozycji. |
| OBS-05 | Reguły spotterskie | Warunki dla typu, kategorii, przewoźnika, rejestracji, callsign, zasięgu, wysokości i wyprzedzenia; deterministyczny priorytet, podgląd dopasowania; filtr alertu nie usuwa z radaru. |
| OBS-06 | Panel samolotu | Typ, rejestracja, przewoźnik, callsign, prędkość, wysokość i referencja, trasa, wiek, malowanie, licencjonowane zdjęcie, ślad, historia; ETA, azymut, elewacja, odległość pozioma i przestrzenna, czas widoczności. Brak danych = nieznane. |
| OBS-07 | Inteligentny routing alertów | Widoczna aktywna aplikacja: alert wizualny; brak aktywnej sesji: push na telefon; deep link; dźwięk opcjonalny. HA opcjonalny. Utrata ACK nie może blokować dostarczenia. Test na fizycznym telefonie. |
| OBS-08 | Tryb aktywnej obserwacji | Dyskretny alert, wyróżnienie albo panel pełnoekranowy; kolejka jednoczesnych samolotów, możliwość wyłączenia auto-przełączania. |
| OBS-09 | Spotting Assistant | METAR/pogoda, podstawa i pokrycie chmur jeśli dostępne, widzialność, słońce, dzień/noc, maski przeszkód. Ocena z uzasadnieniem i aktualnością; nieznane odróżnione od złych warunków; opcjonalne blokowanie alertów. |
| OBS-10 | Dziennik i kolekcja | Historia wykryć osobno od ręcznie potwierdzonych obserwacji; zdjęcia użytkownika, lista życzeń, statystyki i CSV; eksport i usuwanie danych. |
| OBS-11 | Darmowe źródła | Adaptery z limitami per dostawca, cache, failover zgodny z licencją, stan i wiek danych. Mapy/satelita/zdjęcia/trasy tylko z potwierdzonymi prawami i budżetem 0 abonamentów. |
| OBS-12 | PWA | Instalacja, HTTPS, manifest, service worker, Web Push, responsywność; offline pokazuje nieaktualność; backend działa niezależnie od klientów. Android tylko jeśli PWA + opcjonalne HA nie spełnią wymagań, osobna decyzja właściciela. |
| OBS-13 | Adaptacyjny dashboard | Niezależny układ na telefonie, tablecie i komputerze, profile zapisane, dostępność klawiaturą, duże cele dotykowe, jasny i ciemny motyw. |
| OBS-14 | Follow Me + strefy statyczne | Świeża lokalizacja telefonu z timestamp i accuracy, automatyczny profil zapisanej lokalizacji, 360° poza profilem, strefy statyczne działają niezależnie. Brak świeżego GPS = jawny stan, brak alertów dynamicznych opartych na starej pozycji. |
| OBS-15 | Pełne wdrożenie 1.0 | Wszystkie powyższe kryteria spełnione, niezależne QA, testy urządzeń i Proxmox, bezpieczne wdrożenie i rollback; LIVE i dostęp zewnętrzny wymagają osobnego zatwierdzenia. |

## Decyzje techniczne proponowane (do zatwierdzenia przez Architect)
Python 3.11+; docelowo FastAPI, SQLite WAL z migracjami i jednym kontrolowanym writerem; React + TypeScript + Vite, MapLibre GL JS dla licencjonowanych map i warstw 2D (nie cyfrowy twin), radar Canvas/SVG; WebSocket/SSE z pełnym snapshotem po reconnect; Web Push/VAPID; opcjonalny HA jako źródło lokalizacji/powiadomień. Docker Compose lub systemd na izolowanej VM Proxmox. Nie zakładać aktualnych wersji bibliotek — zweryfikować kompatybilność, przypiąć lockfiles, sprawdzić licencje i CVE przed merge.

## Kontrakty / priorytety
- Wszystkie timestampy UTC, jednostki wewnętrzne SI, azymut true north [0,360), jawne alt_ref, źródło i wiek danych; UI może pokazywać ft/kt. Lokalizacja: id, lat, lon, accuracy_m, observed_at, source, elevation_m (referencja wysokości jawna). Nigdy nie używać niezaufanego zegara klienta do ukrycia wieku danych.
- Zdarzenie: event_id, encounter_id, aircraft_id, location_id, sector_id, stage, revision, created_at, expires_at, state, source_age, prediction. Idempotencja na encounter+stage+recipient; korekty osobno z revision; zapis alertu i outbox atomowo. Nie obiecywać exactly-once na zewnętrznych usługach.
- Reguły: jawny priorytet, potem bardziej szczegółowy warunek, potem deterministyczne ID. Konflikt i nadpisania widoczne w UI. Wiele sektorów i nakładające się strefy nie może dublować tego samego powiadomienia na urządzenie.
- Predykcja ma podawać wejście/wyjście z sektora, CPA, przedział niepewności, aktualność i przesłanki. Zakręt/zmiana wysokości powoduje przeliczenie. Oddzielny stan „w sektorze teraz” i „przewidywany”. Weryfikacja na zanonimizowanych śladach, bez funkcji nawigacji lotniczej.
- Sesja widoczna: heartbeat + visibilitychange i ACK dostarczenia wizualnego; po utracie ACK w terminie i braku potwierdzenia, push fallback. Push z deep linkiem i tagiem, powtórki z TTL, usuwanie nieważnych subskrypcji. Nie deklarować bezwarunkowej dostawy.
- Follow Me: PWA Geolocation przy otwartej stronie; HA Companion jako opcjonalny backend feed, dokładność i maksymalny wiek ustawialne. Wstępnie TTL 120 s i accuracy 100 m (do testów, nie gwarancja GPS). Nie zapisywać historii lokalizacji domyślnie. Profil i statyczna strefa działają inaczej: strefa monitoruje swój obszar nawet gdy użytkownik poza nim.
- Dane dostawców: jeden globalny limiter na dostawcę, cache i współdzielenie pokrywających się zapytań, backoff 429 Retry-After, brak obchodzenia quota. Statyczne strefy mają priorytety i jawny stan opóźnienia; nie gwarantować częstotliwości wszystkim strefom, jeśli budżet nie wystarcza.
- Bezpieczeństwo: domyślnie izolowany loopback; dostęp przez uwierzytelniony HTTPS/VPN, sekretów nie commitować, CSRF/CORS, walidacja, limity uploadu, EXIF usuwany domyślnie, brak publicznego endpointu lokalizacji. DEMO syntetyczne, odseparowane od LIVE i push.

## Weryfikacja źródeł (2026-12-23)
- https://github.com/adsbfi/opendata/blob/main/README.md — publiczne endpointy 1 req/s; sprawdzić v3, licencję i dostęp przed LIVE.
- https://www.adsb.lol/docs/open-data/api — 500 zapytań/dzień bez klucza, 1000/dzień adhoc; nie jest stałym zamiennikiem dla pollingu co 2 s (43 200/dzień dla jednej strefy). Zweryfikować ponownie przy integracji.
- https://developer.mozilla.org/en-US/docs/Web/API/Geolocation_API — HTTPS i zgoda; lokalizacja w tle wymaga niezależnego źródła, nie obiecywać ciągłego GPS z PWA.
- https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Guides/Offline_and_background_operation — push i service worker; dostawa zależy od przeglądarki/systemu.

## Bramki wydania 1.0 (proponowane mierzalne progi)
1. OBS-01–15 PASS lub wyraźnie zatwierdzona przez właściciela zmiana zakresu; żadnych nieudokumentowanych odstępstw. Brak źródła danych/zgody/licencji = BLOCKED, nie PASS.
2. Testy deterministyczne geometrii (0/360°, granice, blisko zenitu, maski, wiele sektorów), stale/duplicate/out-of-order, zakręty, restart i awarie outbox przed/po commit, retry/TTL, reconnect i reguły.
3. Testy rzeczywiste na S23 Ultra i Tab S11 Ultra: co najmniej 20 alertów DEMO w foreground/background, ekran zablokowany, utrata sieci, permission denied, GPS nieaktualny i HA (jeśli włączone); raport dostarczonych/utraconych/zdublowanych i opóźnienia. Cel w dostępnej sieci: >= 19/20 dostaw do 15 s od wygenerowania, zero podwójnych logicznych alertów w scenariuszu bez awarii transportu; pomiar nie jest gwarancją systemową.
4. 3 serie po 25/100/250 samolotów; cel lokalnie P95 obliczeń i publikacji snapshotu < 500 ms na zadeklarowanym sprzęcie, brak stałego wzrostu pamięci, 24 h soak na VM, raport RSS/CPU/IO. Testy aktualności nie mogą udawać realnych danych.
5. Predykcja: minimum 50 oznaczonych przelotów, raport precision/recall, błędu ETA, rozkładu czasu ostrzeżenia; proponowane cele dla świeżych danych i stabilnego kursu precision >= 90%, recall >= 85%, medianowy błąd ETA <= 20 s. Osobno zakręty i opóźnienia. Niespełnienie = analiza i ponowna decyzja, bez manipulacji próbą.
6. Backup/restore i rollback faktycznie wykonane na VM, brak krytycznych/wysokich niezaadresowanych luk, wykaz zależności i licencji, testy bezpieczeństwa oraz kontrola braku sekretów. Niezależny QA podpisuje raport i GO/NO-GO; właściciel zatwierdza LIVE.
