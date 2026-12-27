# Sesja 22 — 27 grudnia 2026

> **Porządki zamiast uczenia maszynowego.** Plan z Sesji 21 (dane historyczne, pandas)
> został przesunięty decyzją właściciela. Sesja naprawiła drabinkę pucharu i ułożyła repo
> od nowa: `backend/`, `frontend/`, `docs/` oraz nazwy, które mówią, co jest w środku.
> Na koniec ustalone: **przed ML powstaną jeszcze zwykłe modele statystyczne**.

## Decyzje (i dlaczego)

- **Drabinka układana od ostatniej znanej rundy wstecz.** API zwraca mecze posortowane po
  dacie, a data nic nie mówi o tym, czyj zwycięzca z kim zagra. Dopiero skład następnej
  rundy to zdradza: obok meczu stawiamy te dwa, z których przyszły jego drużyny.
- **Koniec z pracami domowymi.** Wszystko, co potrzebne, jest tłumaczone w trakcie sesji.
- **Cały Python w `backend/`, dokumentacja w `docs/`.** Wcześniej pliki backendu leżały
  w katalogu głównym obok `frontend/` i `instructions/`.
- **Endpointy podzielone według kierunku danych**: `football_api_import/` (API-Football →
  nasza baza) i `frontend_endpoints/` (nasza baza → frontend).
- **Tabele bazy w `database/tables.py`, nie w `models.py`.** Słowo „model" jest w tym
  projekcie zajęte przez modele predykcji.
- **Frontend według ekranów, nie według rodzaju pliku.** Folder w `pages/` trzyma wszystko,
  czego używa tylko jeden ekran. Do `shared/` plik trafia, gdy potrzebuje go drugi ekran.
- **`backend-requests/` 1:1 z `frontend_endpoints/`**: `competitions.ts` ↔
  `competitions.py`, `teams.ts` ↔ `teams.py`, `predictions.ts` ↔ `predictions.py`.
- **ML odłożony, najpierw zwykłe modele**: Elo, potem Dixon-Coles, potem porównywarka
  modeli. Pomiary niżej.

## Co zostało zrobione

1. **Drabinka** — `bracketTree.ts` liczy miejsce każdego meczu, `CupBracket.tsx` tylko
   rysuje karty i linie. Sprawdzone na 9 pucharach × 3 sezony.
2. **Prace domowe** usunięte z rytuału w `CLAUDE.md` i z dziennika Sesji 21.
3. **Backend** — przeniesiony do `backend/`, pliki przemianowane (`base.py` →
   `model_interface.py`, `strength.py` → `team_strength.py` itd.), `config.py` i
   `alembic.ini` niezależne od katalogu, z którego odpalamy komendę.
4. **Endpointy** rozdzielone na dwa foldery; kod importu podzielony na „pobierz"
   (`fetch_from_api.py`), „zapisz" (`save_to_database.py`) i endpointy.
5. **Frontend** ułożony według ekranów, zapytania dopasowane do plików backendu.
6. **Dokumentacja** — `CLAUDE.md`, oba README i `file-map.md` opisują nowy układ.

Zachowanie aplikacji zmieniła tylko drabinka. Adresy stron i endpointów są te same.

## Czego się nauczyliśmy

- **Kolejność w danych to nie struktura.** Lista meczów posortowana po dacie wyglądała
  jak drabinka tylko przypadkiem.
- **Ścieżki względne zależą od miejsca uruchomienia.** Po przeniesieniu backendu `.env`
  i migracje trzeba było przypiąć do położenia pliku, nie do bieżącego katalogu.
- **Przeprowadzkę sprawdza się porównaniem.** Stary i nowy kod importu dostały te same
  sztuczne odpowiedzi API (27 wywołań, także z awariami) i dały identyczne wyniki.

## Pomiar: co naprawdę poprawia model

Jednorazowy skrypt poza repo, tylko odczyt z bazy. 886 rozegranych meczów ligowych sezonu
2026, każdy przewidywany wyłącznie z tabeli 2025 i meczów rozegranych **wcześniej**.
Log-loss: im mniej, tym lepiej.

| Wariant | Log-loss | Trafione 1/X/2 |
|---|---|---|
| to samo dla każdego meczu (częstości ligowe) | 1.067 | 44.0% |
| obecny Poisson | 0.986 | 51.2% |
| + poprawnie rozłożona przewaga gospodarza | 0.985 | 51.7% |
| + domieszany bieżący sezon | **0.970** | **53.5%** |
| + korekta niskich wyników Dixona-Colesa | 0.970 | 53.4% |

- **Najwięcej daje bieżący sezon.** Poprawa 0.016 przy błędzie standardowym około 0.005.
- **Sama korekta Dixona-Colesa nie daje nic mierzalnego.** Wartość tego modelu to
  dopasowanie sił z uwzględnieniem klasy rywali, a tego pomiar nie obejmował.
- **Obecny wzór zawyża liczbę bramek o 15%** względem średniej ligi: `HOME_ADVANTAGE`
  mnoży gospodarza przez 1.3, ale nie odejmuje nic gościom. Zmierzona przewaga własnego
  boiska w tym sezonie to od 0.97 (Portugalia) do 1.46 (Niemcy), więc 1.3 dla każdej ligi
  to też uproszczenie.
- **Zastrzeżenie:** to pół sezonu, a siła domieszki była wybierana na tych samych meczach.
  Kierunek jest wiarygodny, dokładne liczby nie.

## Długi techniczne

- **W bazie są mecze ligowe tylko z sezonu 2026.** Puchary mają 2024–2026, tabele
  2022–2026. Bez historii meczów nie da się uczciwie zbudować ani porównać modeli.
- **`POST /import-leagues` nie obsługuje błędów API** — przy awarii zwraca 200 i „0 nowych".
- **Starsze edycje pucharów zaczynają się w drabince za późno**: `KNOCKOUT_ROUNDS` nie zna
  nazw typu „1st Round" czy „Knockout Round Play-offs".
- Z poprzednich sesji: liczba spadkowiczów per liga, `.gitattributes`, `DEFAULT_SEASON =
  2024`, zrzuty ekranu do README, GitHub Actions, automatyczne odświeżanie danych.

## Po pushu — Render

**Root Directory** = `backend` oraz zmienna `PYTHON_VERSION=3.10.12`. Do tego czasu deploy
się nie uda, ale stara wersja działa dalej. Vercel bez zmian.

## TODO na Sesję 23

> Kolejność ustalona przez właściciela: **Elo → Dixon-Coles → porównywarka modeli → ML**.
> Sesja 23 to Elo.

1. **Import historii meczów ligowych** — `POST /import-fixtures?season=` dla 2022, 2023,
   2024 i 2025: 15 zapytań na sezon, razem 60 na środowisko. **Termin: 27 stycznia 2027**,
   wtedy kończy się plan Pro. Elo potrzebuje historii, żeby ratingi zdążyły się ustalić.
2. **Jak działa Elo**: oczekiwany wynik z różnicy ratingów, współczynnik K (jak mocno jeden
   mecz zmienia rating), przewaga własnego boiska jako dodatkowe punkty.
3. **Czysta matematyka** w osobnym pliku w `backend/app/prediction/` + testy z wartościami
   policzonymi ręcznie, tak jak przy `poisson_math.py`.
4. **Ratingi z meczów** — przejście po rozegranych meczach w kolejności dat.
5. **Klasa modelu** zgodna z `model_interface.py`. Do rozstrzygnięcia na sesji: Elo samo nie
   zna ani remisów, ani bramek, a symulator wymaga konkretnych wyników (`sample`).
6. **Wpis w `model_registry.py`** — selektor modelu na stronie pokaże Elo sam.

Najpierw Elo wewnątrz jednej ligi. Porównywanie drużyn z różnych lig (przez puchary
europejskie) to osobny krok później.

**Odłożone:** „Poisson z formą". Domieszanie bieżącego sezonu dało w pomiarze największą
poprawę, więc ważenie nowszych meczów wróci przy Dixonie-Colesie.
