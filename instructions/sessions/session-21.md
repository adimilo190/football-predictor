# Sesja 21 — 27 grudnia 2026

> **Faza 4 zamknięta: symulator ma interfejs.** Backend Monte Carlo powstał w Sesji 20,
> ta sesja w całości pokazała go na ekranie — tabela przewidywanej końcówki sezonu,
> przełącznik modelu na obu stronach i pełna macierz 20×20 jako heatmapa.
> W trakcie sesji **zmienił się tryb pracy**: frontend przechodzi w całości na Claude'a,
> a nauka skupia się na Pythonie, backendzie i modelach predykcji.

## Decyzje (i dlaczego)

- **Frontend pisze Claude, backend pisze właściciel.** Decyzja podjęta w trakcie sesji:
  tłumaczenie JSX-a krok po kroku zjadało czas, który ma iść na model predykcji. Zapisane
  w `CLAUDE.md` (nowy punkt w „How work is done") i w pamięci projektu. Reguła „wyjaśnij,
  wskaż miejsce, zrób review, jeden krok naraz" **obowiązuje dalej dla `app/`, `tests/`,
  migracji i modeli** — zmienia się tylko zakres, nie sposób pracy nad backendem.
- **Maksymalny reuse jako zasada sesji**, zgłoszona przez właściciela przed pierwszą
  linijką kodu. Praktyczny skutek: zanim powstała `SimulatePage`, powstały trzy wspólne
  klocki (`LEAGUES`, `formatPercent`, `ModelSelect`), a `Team` i `API_BASE_URL` zostały
  zaimportowane zamiast przepisane. Kryterium wydzielenia: **drugie** miejsce użycia
  i wspólny powód do zmiany, nie samo podobieństwo wyglądu.
- **Kolejność od dołu do góry**: warstwa API → wspólne klocki → strona z surowym JSON-em
  → tabela → heatmapa. Dzięki temu nigdy nie pisaliśmy kodu wołającego coś, czego jeszcze
  nie ma, a każdy krok dało się sprawdzić osobno.
- **`formatPercent(probability, digits = 1)` z parametrem precyzji.** Predyktor liczy
  prawdopodobieństwa analitycznie, więc jedna cyfra po kropce jest uczciwa. Symulacja
  liczy je z 1000 losowań, gdzie błąd Monte Carlo to około ±1.5 punktu procentowego —
  tam wywołujemy z `digits = 0`, bo „23.4%" udawałoby precyzję, której nie ma.
- **`ModelSelect` sam pobiera listę modeli** (jak `LeagueTable` pobiera swoją tabelę),
  zamiast dostawać ją w propsach. Dwie instancje na dwóch stronach trafiają w ten sam
  `queryKey: ["models"]`, więc TanStack Query wysyła **jedno** żądanie i podaje drugiemu
  komponentowi cache.
- **`model` w `queryKey`, nie tylko w `queryFn`.** Bez tego przełączenie modelu nie
  zmienia klucza, TanStack uznaje zapytanie za już rozwiązane i pokazuje wynik
  **poprzedniego** modelu bez odpytania backendu. Błąd niewidoczny dla kompilatora,
  lintera i testów.
- **`DEFAULT_MODEL` wyciągnięte do `api/simulation.ts`** dokładnie w momencie drugiego
  użycia (`SimulatePage` + `PredictPage`). To lustro `registry.DEFAULT_MODEL` z backendu —
  jedyne świadome powielenie wiedzy między stosami w tej sesji. Alternatywa (wziąć
  pierwszy model z `GET /models`) kosztowałaby dodatkowy stan „jeszcze nie wiem" i efekt.
- **Spadek liczony przez `slice(-3)`, nie przez indeksy 17–19.** Ligi różnią się
  rozmiarem (Bundesliga ma 18 drużyn), więc sztywne indeksy byłyby błędem poza Premier
  League. Zostaje uproszczenie: „trzy ostatnie miejsca" to reguła angielska, a Bundesliga
  spadkuje dwie drużyny plus baraż — kolumna jest tam lekko zawyżona. Zapisane w kodzie
  jako komentarz i niżej jako dług.
- **Heatmapa kolorowana ze słownika progów z pełnymi literałami klas.** Tailwind skanuje
  kod jako tekst, więc `bg-emerald-${n}` nigdy nie trafiłoby do arkusza (lekcja z Sesji
  18). Progi są nierówne, bo masa prawdopodobieństwa siedzi w kilku miejscach, a ciekawe
  jest to, co dzieje się przy dole skali.
- **Komórki poniżej 1% zostają puste.** Macierz 20×20 z dwudziestoma zerami w wierszu
  ukryłaby te kilka liczb, które coś znaczą.
- **`SimulatePage` nie ma `max-w-2xl`** jak reszta stron — macierz ma dwadzieścia kolumn.
  Do czytelnej szerokości ograniczone są tylko kontrolki, a `#root` daje 1126 px.
- **Heatmapa chowana pod przyciskiem.** Domyślny widok to tabela z trzema wycinkami;
  pełna macierz jest dla kogoś, kto chce w to wejść głębiej.

## Co zostało zrobione

### Wspólne klocki (reuse)

1. **`src/api/simulation.ts`** (NOWY) — typy `ModelInfo`, `TeamSimulationOutcome`,
   `Simulation` (lustro schematów backendu) + `getModels()`, `getSimulation()` oraz
   `DEFAULT_MODEL`. `Team` zaimportowany z `standings.ts`, nie przepisany.
2. **`LEAGUES`** przeniesione z `PredictPage` do `data/leagues.ts` — teraz czytają je
   dwie strony.
3. **`src/format.ts`** (NOWY) — `formatPercent`; `PredictionResult` przeszedł na nią
   w dwóch miejscach.
4. **`src/components/ModelSelect.tsx`** (NOWY) — selektor modelu z własnym `useQuery`.

### Symulator

5. **`src/pages/SimulatePage.tsx`** (NOWY) — wybór ligi i modelu, `useQuery` z `enabled`,
   `SIMULATION_SEASON = 2026` (jedyny sezon z meczami `NS`; siły bierze backend z 2025).
6. **`src/components/SimulationTable.tsx`** (NOWY) — przewidywane miejsce, drużyna
   z logo, średnia punktów i trzy procenty jako wycinki `position_probabilities`.
   Nad tabelą linijka „1000 simulations · 359 matches left · model: poisson".
7. **`src/components/SimulationHeatmap.tsx`** (NOWY) — pełna macierz 20×20 z kolorami
   ze słownika progów, pod przyciskiem „Show the full matrix".
8. **Trasa `/simulate`** w `App.tsx` + wejście „🎲 Simulate season" na `HomePage`.

### Przełącznik modelu na predyktorze

9. **`getPrediction` dostał piąty parametr `model`**, w URL-u leci `&model=`.
10. **`PredictPage`** ma `ModelSelect`, stan `model` i `model` w `queryKey`.

### Dokumentacja

11. **`CLAUDE.md`** — nowy punkt: frontend pisze asystent, tryb nauki dotyczy backendu.

## Czego się nauczyliśmy

- **Trzy sumy zamiast dwudziestu asercji.** Poprawność tabeli sprawdza się jednym
  spojrzeniem na sumy kolumn: tytuł **100%**, top 4 **400%**, spadek **300%** — tyle,
  ile liga rozdaje miejsc każdego rodzaju. Przesunięty `slice` albo gubiący element
  `sum` zawaliłby którąś z nich natychmiast.
- **Monte Carlo bez `seed` daje inne liczby przy każdym wejściu na stronę.** Arsenal:
  81.5 pkt i 52.6% na tytuł, pół godziny później 80.8 pkt i 50%. To nie regres, tylko
  szum — i dokładnie powód, dla którego tabela pokazuje „50%", a nie „50.4%".
- **`queryFn: () => getModels` zwraca funkcję, nie jej wynik.** Strzałka jest potrzebna
  tylko tam, gdzie trzeba podać argumenty; przy funkcji bezargumentowej przekazuje się
  ją samą. Tutaj akurat złapał to kompilator (`.map` nie istnieje na typie funkcji).
- **CRLF kontra LF.** Plik zapisany edytorem z Windows miał 32 znaki CR, przez co
  `prettier --check` zgłaszał „code style issues", a `diff` pokazywał **wszystkie** linie
  jako zmienione przy identycznej treści. Projekt nie ma `.gitattributes`, więc nic tego
  nie pilnuje.
- **Vite potrafi zacache'ować pusty moduł.** Zapis pliku przez ścieżkę UNC najpierw
  **ucina** plik; gdy Vite odczyta go w tej właśnie chwili, serwuje pustkę. Objaw jest
  mylący: biała strona i „does not provide an export named default" przy poprawnym pliku
  na dysku i czystym logu serwera. Diagnoza: `curl -s http://localhost:5173/src/<plik>`.
  Lekarstwo: `touch` (tańsze niż restart).
- **Beniaminki widać dopiero na ekranie.** Neutralne siły 1.0/1.0 z Sesji 20 to na
  papierze jedna linijka kodu, a w tabeli — Hull City na 7. miejscu z 53 punktami.
  Uproszczenia warto oglądać w interfejsie, bo tam robią się widoczne.
- **Pięć parametrów pozycyjnych to granica.** `getPrediction(homeId, awayId, leagueId,
  season, model)` ma trzy sąsiadujące `number`-y: zamiana dwóch z nich kompiluje się bez
  słowa protestu. Szósty parametr = czas na jeden obiekt opcji.

## Stan repo po sesji

- **Frontend NOWE**: `api/simulation.ts`, `format.ts`, `components/ModelSelect.tsx`,
  `components/SimulationTable.tsx`, `components/SimulationHeatmap.tsx`,
  `pages/SimulatePage.tsx`.
- **Frontend ZMIENIONE**: `App.tsx` (trasa `/simulate`), `HomePage.tsx` (wejście),
  `PredictPage.tsx` (model + `LEAGUES`), `PredictionResult.tsx` (`formatPercent`),
  `api/predictions.ts` (parametr `model`), `data/leagues.ts` (`LEAGUES`).
- **Backend**: bez zmian, ani jednej linijki.
- **Dokumentacja**: `CLAUDE.md` (frontend po stronie asystenta).
- **Jakość**: pytest **37/37**, Ruff czysty, prettier/oxlint/`tsc -b` czyste.

## Długi techniczne

- **Liczba spadkowiczów per liga** — kolumna „Rel." zakłada trzech wszędzie.
- **`.gitattributes` z `* text=auto eol=lf`** — nic nie pilnuje końcówek linii.
- **`getPrediction` z pięcioma parametrami pozycyjnymi** — przy kolejnym obiekt opcji.
- **Kolejność wejść na `HomePage`** — „Simulate season" stoi nad „Predict match";
  do akceptacji albo zamiany.
- **`DEFAULT_SEASON = 2024` w `constants.py`** wciąż nieaktualne (dług z Sesji 20).
- **`ORDER BY` przy meczach bez pokrycia testem** (SQLite nie pokaże różnicy).
- **Zrzuty ekranu do README** — teraz jest co pokazywać: tabela symulacji i heatmapa.
- **GitHub Actions** — przeniesione z Sesji 20, nadal nic nie powstało.
- Z poprzednich sesji: selektory elementów w `index.css` bijące utilki Tailwinda,
  `TeamSelect` (duplikacja selektorów drużyn w `PredictPage`), hasło do bazy nierotowane.

## TODO na Sesję 22

> Faza 4 zamknięta. Sesja 22 otwiera **Fazę 5 — uczenie maszynowe** i jest w całości
> backendowa, czyli znowu twoja robota przy klawiaturze.
1. **Dane historyczne z football-data.co.uk** — darmowe CSV, wiele sezonów wstecz, bez
   limitów. Pobranie i obejrzenie, co tam właściwie jest.
2. **pandas: wczytanie i czyszczenie** — jeden sezon jednej ligi, zanim ruszymy resztę.
3. **Pierwsze cechy (feature engineering)**: forma z ostatnich 5 meczów, średnie bramek,
   dom/wyjazd, bilans H2H.
4. **Podział train/test chronologicznie**, nie losowo — i zrozumienie, dlaczego losowy
   podział na danych czasowych to wyciek informacji z przyszłości.
5. (jeśli zostanie czas) **GitHub Actions** — `pytest` + `ruff` na każdym pushu.

## Praca domowa

> Sesja 22 jest w całości pythonowa. Frontend odpuszczasz — ja go prowadzę.

### 🔴 Priorytet 1 — pandas od zera
1. **10 minutes to pandas** —
   [dokumentacja](https://pandas.pydata.org/docs/user_guide/10min.html). Interesuje nas
   `DataFrame`, `read_csv`, wybieranie kolumn, filtrowanie wierszy, `groupby`.
   Zwróć uwagę na to, **czym DataFrame różni się od listy słowników**: operacje idą na
   całych kolumnach naraz, tak jak w numpy z Sesji 20.
2. **Obejrzyj dane, zanim je wczytasz** — wejdź na
   [football-data.co.uk](https://www.football-data.co.uk/englandm.php), ściągnij jeden
   sezon Premier League i otwórz CSV w arkuszu. Pytanie do przemyślenia: które kolumny
   są **znane przed meczem**, a które powstają dopiero po nim? To rozróżnienie decyduje
   o tym, czego wolno użyć jako cechy.

### 🟡 Priorytet 2 — dlaczego czas wszystko zmienia
3. **Wyciek danych (data leakage)** w zadaniach czasowych: dlaczego `train_test_split`
   z `shuffle=True` na meczach daje model, który wygląda świetnie i jest bezwartościowy.
   Wystarczy jeden dobry artykuł — szukaj „time series train test split leakage".
4. **Przypomnij sobie `app/prediction/base.py`** z Sesji 20. Model ML będzie musiał
   spełnić **ten sam kontrakt** (`probabilities()`, `sample()`), żeby wpiąć się
   w rejestr i działać w symulacji bez zmiany jednej linijki w routerze. Zastanów się,
   co w tym kontrakcie będzie trudne dla modelu trenowanego offline.

### 🟢 Priorytet 3 — CI (przeniesione z Sesji 20 i 21)
5. **GitHub Actions — podstawy** —
   [dokumentacja](https://docs.github.com/en/actions/writing-workflows/quickstart).
   Pułapka tego projektu bez zmian: `app/config.py` wymaga `DATABASE_URL`,
   `API_FOOTBALL_KEY` i `IMPORT_TOKEN` przy samym imporcie aplikacji, więc workflow musi
   podać atrapy tych zmiennych.

---

## Dopisek po sesji — odświeżenie danych (27 grudnia)

Subskrypcja API-Football **odnowiona** (Pro, ważna do 2027-01-27). Klucz się nie zmienił —
subskrypcja wisi na koncie, nie na kluczu, więc ani `.env`, ani zmienne na Renderze nie
wymagały zmiany.

Odświeżenie obu baz to **21 zapytań na środowisko**: `POST /import-standings?season=2026`
(6, po jednym na ligę) + `POST /import-fixtures?season=2026` (15: ligi, puchary krajowe,
europejskie). Jawny `?season=` jest konieczny, bo `DEFAULT_SEASON` w `constants.py` to
wciąż 2024.

| | Przed (stan z końca września) | Po |
|---|---|---|
| La Liga: rozegranych kolejek | 7 | **18** |
| La Liga: meczów do symulacji | 311 (prod) / 348 (lokalnie) | **208** w obu |
| Lider La Liga | Barcelona, 21 pkt | Barcelona, **51 pkt** |

Rozjazd między lokalną bazą a produkcją zniknął — oba środowiska mają ten sam stan.

### Decyzja: siły drużyn zostają z poprzedniego sezonu

Przy 18 rozegranych kolejkach argument z Sesji 20 („drużyna bez gola dostanie
`attack = 0`") już nie obowiązuje, więc sprawdziliśmy, co dałaby zmiana. Ta sama liga,
to samo ziarno, 1000 iteracji:

| Siły z sezonu | Barcelona | Real Madrid | 4. miejsce |
|---|---|---|---|
| 2025 (domyślne) | 97.5 pkt, 95.1% na tytuł | 86.1 pkt, 4.9% | Villarreal |
| 2026 (bieżący) | 104.3 pkt, 98.4% | 93.0 pkt, 1.6% | Sevilla |

**Zostaje 2025**, czyli obecne zachowanie — decyzja właściciela, żadna zmiana w kodzie.
Temat wraca przy modelu numer dwa: Dixon-Coles miesza oba sezony z wagą zależną od
liczby rozegranych kolejek, zamiast wybierać jeden z nich.

### Nowy dług

**Dane znów zamarzną 27 stycznia 2027**, tym razem w środku sezonu — a to dla symulatora
gorsze niż zamrożenie po sezonie. Automatyczne odświeżanie (GitHub Actions z
harmonogramem, uderzające w dwa endpointy importu z sekretem `X-Import-Token`) załatwia
to razem z długiem „CI", który wisi od Sesji 20.
