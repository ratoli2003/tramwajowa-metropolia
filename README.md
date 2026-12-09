# Tramwajowa Metropolia 2.4

## Automatyczna mapa i import GTFS

Wersja 2.4 automatycznie pobiera pakiet sieci tramwajowej z serwera gry. Gracz nie musi ręcznie pobierać siedmiu archiwów ZIP ani wskazywać ich w importerze.

Podczas publikacji GitHub Actions pobiera aktualny zestaw z oficjalnego API CKAN ZTM, łączy archiwa i tworzy `gtfs/current.json.gz` oraz `gtfs/metadata.json`. Aplikacja przy pierwszym uruchomieniu pobiera dane i zapisuje je w IndexedDB. Przy kolejnych uruchomieniach sprawdza metadane. Pełny pakiet pobiera ponownie tylko wtedy, gdy jest dostępne nowsze wydanie albo użytkownik wymusi odświeżenie.

## Źródło i licencja

Źródło: Zarząd Transportu Metropolitalnego, Otwarta Platforma Danych GZM.  
Zbiór: Rozkłady jazdy i lokalizacja przystanków (GTFS), wersja rozszerzona.  
Licencja wskazana przez portal: Creative Commons Attribution (CC BY).

https://otwartedane.metropoliagzm.pl/dataset/rozklady-jazdy-i-lokalizacja-przystankow-gtfs-wersja-rozszerzona

## Publikacja i aktualizacje

Workflow `.github/workflows/publish.yml` buduje GTFS przy każdej publikacji oraz raz w tygodniu. Jeśli źródło nie odpowie lub zestaw jest niekompletny, workflow przerwie wdrożenie zamiast publikować pustą mapę.

## Ograniczenia

GTFS zawiera dane planowe: linie, przystanki, kursy, kalendarze i geometrię, jeśli została opublikowana. Nie potwierdza rzeczywistego wykonania kursów ani pozycji tramwajów na żywo. Dane są przechowywane lokalnie w przeglądarce. Nie synchronizują się między urządzeniami.

Projekt jest nieoficjalnym symulatorem fanowskim. Nie jest produktem ZTM, GZM ani Tramwajów Śląskich. Parametry ekonomii i symulacji pasażerów pozostają elementami gry.

## Uruchomienie lokalne

Otwórz stronę przez lokalny serwer HTTP. Automatyczny pakiet GTFS jest tworzony przez `python scripts/build_gtfs.py`. Leaflet, kafelki OpenStreetMap i biblioteka JSZip są ładowane z usług zewnętrznych.
