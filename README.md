# Tramwajowa Metropolia

Przeglądarkowy symulator zarządzania operatorem tramwajowym. Projekt fanowski inspirowany grami ekonomiczno-transportowymi.

## Uruchomienie
Po publikacji otwórz stronę GitHub Pages. Aplikacja pobiera pakiet z katalogu `payload/` i uruchamia go w przeglądarce.

## Publikacja
Repozytorium wykorzystuje GitHub Actions i GitHub Pages. Workflow wdraża zawartość głównego katalogu po każdym pushu do gałęzi `main`.

## Dane i ograniczenia
- Część stanu gry zapisywana jest w localStorage przeglądarki.
- GTFS należy zaimportować z poziomu aplikacji. Zestaw GTFS nie jest dołączony do repozytorium.
- GitHub Pages hostuje statyczną stronę. Nie ma backendu, kont graczy ani synchronizacji zapisów między urządzeniami.
- Dane scenariuszy gracza i parametry ekonomiczne są danymi symulacji.
- Projekt nie jest oficjalnym produktem ZTM, GZM ani Tramwajów Śląskich.

## Wersja wdrożeniowa
Aplikacja z wersji 2.0 jest przechowywana w skompresowanym pakiecie tekstowym w `payload/`; strona główna pobiera siedem fragmentów, scala je i rozpakowuje lokalnie w przeglądarce.

Deployment is managed by `.github/workflows/publish.yml` on pushes to `main`.
