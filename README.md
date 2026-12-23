# AeroControl Observer 0.1.0-alpha.1

Cel: powiadomić o przewidywanym bliskim przelocie nad wybraną lokalizacją. Osobna linia od AeroControl NextGen preview.4; nie zastępuje ani nie modyfikuje tamtego kodu. Lekka implementacja Python 3.11+ (biblioteka standardowa, SQLite, HTTP) wykorzystuje koncepcje normalizacji i trwałego retry z NextGen, lecz jest nowym kodem, nie migracją jego modułów. Brak zależności pip.

## Natychmiastowy podgląd
Otwórz `AeroControl-Observer-DEMO.html` w przeglądarce. To niezależna animacja syntetyczna JavaScript, bez połączenia z serwerem, bez powiadomień. Możesz przewijać symulację +30 s, zatrzymać i zmienić zasięg radaru. Jeśli Android otwiera plik jako tekst, użyj lokalnej przeglądarki obsługującej pliki HTML lub serwera DEMO.

## Serwer DEMO na izolowanej VM Proxmox
```sh
cp config.example.json config.json
python3 -m observer.server --config config.json
```
W oddzielnym terminalu `curl http://127.0.0.1:8091/api/status`. Z laptopa: `ssh -L 8091:127.0.0.1:8091 użytkownik@adres-vm`, następnie `http://127.0.0.1:8091`. Aplikacja wiąże tylko loopback. Na telefonie podgląd samodzielny HTML; dostęp do serwera z telefonu wymaga osobnego bezpiecznego tunelu. Nie wystawiać portu do internetu. W DEMO nie wykonuje żądań ADS-B ani HA. Nie wpisuj prawdziwego adresu w plik przykładowy.

Systemd (opcjonalnie): `deploy/observer.service` jest szablonem, uruchamiaj na osobnym użytkowniku systemowym, podmień ścieżki. Katalog `data` musi być zapisywalny. Kopia SQLite: zatrzymaj usługę albo użyj sqlite3 backup API. Aktualizacja: zatrzymaj, wykonaj backup, rozpakuj nowy kod w odrębnym katalogu, uruchom DEMO i testy. Rollback: przywróć poprzedni kod i odpowiadającą mu kopię bazy.

## Konfiguracja
Promień 2000 m, wysokość 2000 m, wyprzedzenie 120 s (górny limit, nie gwarantowane), dwie zgodne obserwacje, świeżość 15 s, cooldown 180 s. W DEMO współrzędne 52,21 są fikcyjną lokalizacją odniesienia. Wysokość jest szacunkiem względem elewacji domu, nie prawdziwym AGL nad terenem pod samolotem; nie uwzględnia QNH i geoidy. Prognoza CPA opiera się na prostoliniowej ekstrapolacji i prędkości pionowej, więc zakręty, zmiany wysokości i opóźnienie danych obniżają trafność. Nie używać do nawigacji ani kontroli ruchu. Typy i kategorie z lokalnego katalogu (ICAO hex -> {type,category}); brak katalogu oznacza `unknown`. Domyślnie unknown dozwolone, aby nie pomijać większości ruchu. Brak automatycznej identyfikacji cargo, rzadkich typów i GA. Wyłącz `include_unknown` jeśli chcesz ścisłego filtra katalogowego. Historia dotyczy alertów, nie wszystkich faktycznych przelotów. Ustawienia na razie przez JSON, nie GUI.

## Home Assistant — konfiguracja docelowa, LIVE HOLD
W HA: Narzędzia deweloperskie -> Akcje -> znajdź `notify.mobile_app_...`, sprawdź nazwę i utwórz odrębne poświadczenia. `HA_URL`, `HA_TOKEN`, `HA_NOTIFY_SERVICE` (bez `notify.`), `OBSERVER_PASSWORD` (minimum 16 znaków) przechowywać w chronionych zmiennych środowiskowych. Token ma uprawnienia konta HA, nie umieszczać w ZIP/repo/logach. Preferować HTTPS/VPN. Przed aktywacją: potwierdź zgodność warunków API adsb.fi, limity, sprawdź integrację HA, poprawność współrzędnych i wysokości, przeprowadź niezależny QA oraz wyraźnie zatwierdź LIVE. Kod wymaga jawnego `OBSERVER_LIVE_APPROVED=YES` i `mode=live`; nie ustawiono ich w dostarczonym wydaniu. Nie uruchomiono połączeń z rzeczywistym źródłem ani HA. Dostęp zewnętrzny nadal HOLD. Wykorzystanie adsb.fi opiera się na adapterze znanym z preview.4, nie na nowej weryfikacji dostępności. Nie ma jeszcze automatycznego failover.

## Testy
`python3 -m unittest discover -s tests -v`; `python3 tests/smoke_http.py`; `PYTHONPATH=. python3 tests/smoke_ha.py`. Opcjonalnie Playwright + Chromium: `python3 tests/smoke_browser.py`. Logi w `docs/`. Nie ma testów długotrwałych, fizycznego Samsunga, rzeczywistego HA ani LIVE. SQLite kolejka zapewnia retry z tym samym tagiem powiadomienia, nie gwarantuje exactly-once na zewnętrznym HA przy utracie potwierdzenia. Wysyłka po nieaktualnych danych jest wstrzymywana; krótkie okno wyścigu przy wysyłaniu jest nadal możliwe. To alpha, nie wydanie produkcyjne.
