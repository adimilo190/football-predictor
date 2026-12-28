# Sesja 24 — 28 grudnia 2026

> **Siła ligi w Elo i rangi.** Każda liga ma teraz własny rating startowy, co wyraźnie
> poprawiło przewidywania między ligami. Drużyny mają rangi od Bronze do Elite, widoczne
> jako odznaki w tabelach, wyszukiwarce i na stronie drużyny.

## Decyzje (i dlaczego)

- **Osobny rating startowy dla każdej ligi**: Anglia 1080, Hiszpania, Włochy i Niemcy 1030,
  Francja 1000, Portugalia 930, drużyny spoza naszych lig 920. Mecze ligowe prawie nie
  zmieniają średniej ligi, więc różnica między ligami musi być od początku.
- **Małe poprawki zamiast największych możliwych.** Dobór doliczał opłatę za oddalanie się
  od 1000. Bez niej Anglia wychodziła na 1130, ale takie wartości gorzej przewidywały sezon
  pominięty przy doborze.
- **Przewaga boiska w pucharach zostaje 45.** Przy 75 zysk mieścił się w granicy przypadku,
  a kod musiałby odróżniać puchary od ligi.
- **Rangi co 40 punktów w dół od Elite (1300).** Przy 35 co trzecia drużyna miała Bronze,
  przy 45 i 50 Bronze prawie znikał.
- **Platinum zamiast Diamond**, w kolorze morskim, bo prawdziwa platyna wygląda jak srebro.
- **Ranga liczona z zaokrąglonego ratingu**, żeby przy widocznym 1300 nie stało Platinum 3.
- **Poniżej 30 meczów drużyna jest Unranked**, a rating i liczba meczów są ukryte. To ta
  sama granica, do której działa większe K.
- **Tabela sezonu S pokazuje ratingi z sezonów ≤ S**, a wyszukiwarka i strona drużyny
  najnowsze.
- **Bez nazw z podłogą z przodu** (`_nazwa`). Zamiast tego zwykła nazwa i krótki komentarz.

## Co zostało zrobione

1. **`constants.py`** — `ELO_LEAGUE_START_RATINGS`, `ELO_OTHER_START_RATING`, `ELO_RANKS`.
2. **`elo_ratings.py`** — osobna pętla ustala ligę każdej drużyny, `start_rating()` daje
   rating startowy.
3. **`elo_ranks.py`** — `elo_rank(rating, matches_played)` zwraca np. `"Gold 3"`.
4. **API** — obiekt `elo` (ranga, rating, liczba meczów) w `GET /teams?search=`
   i `GET /leagues/{id}/standings`, nowy endpoint `GET /teams/{id}`. Wspólny kod jest
   w `frontend_endpoints/team_elo.py`.
5. **Odznaki** — `EloRankBadge.tsx`: kolor to ranga, liczba gwiazdek to stopień, Elite ma
   jedną dużą rubinową gwiazdę, Unranked znak zapytania. Własny rysunek SVG w stylu CS:GO.
6. **Zmiana nazw** — `_saved_ratings` → `saved_ratings`, `_lambdas` → `expected_goals`,
   `_matrix` → `score_matrix`.

Testów jest 71 (było 60).

## Czego się nauczyliśmy

- **Elo wewnątrz ligi to układ zamknięty.** Co jedna drużyna zyska, druga mniej więcej
  traci, więc o sile całej ligi mówią tylko mecze z innymi ligami.
- **Parametry dobiera się na jednych meczach, a sprawdza na innych.** Na tych samych
  poprawa wychodzi prawie zawsze, nawet przypadkowa.
- **Nie ma wzoru na „właściwą” wartość.** Próbuje się różnych i patrzy, przy której
  log-loss jest najniższy. Dla Anglii 1080 i 1140 są prawie równie dobre.
- **Pamięć podręczna w Elo**: import tylko kasuje ratingi, a liczy je pierwsze zapytanie
  po imporcie.
- **`.get()` w słowniku** zwraca wartość domyślną zamiast błędu, gdy klucza nie ma.
- **Dobry test musi umieć nie przejść.** Nowe testy sprawdziliśmy na celowo zepsutym kodzie.

## Pomiar: nowe ratingi startowe

Jednorazowy skrypt poza repo, tylko odczyt z bazy. Dobór na 757 meczach pucharowych
z sezonów 2022–2024 (320 między naszymi ligami, 437 z drużynami spoza nich), sprawdzenie na
sezonach 2025–2026. Log-loss:

| Mecze 2025–2026 | Przed | Po | Zysk (przedział 95%) |
|---|---|---|---|
| między naszymi ligami (189) | 0.985 | **0.963** | 0.022 (0.003 do 0.041) |
| nasza drużyna z drużyną spoza lig (272) | 0.921 | 0.909 | 0.012 (-0.012 do 0.036) |
| wewnątrz lig (2948) | 0.981 | 0.980 | 0.001 (0.000 do 0.002) |

- **Porównanie z Poissonem się nie zmieniło**: na tych samych 2159 meczach co w sesji 23
  Elo ma dalej 0.979 i 52.9% trafień.
- **Zastrzeżenie:** o tym, że Anglia jest za nisko, a Portugalia za wysoko, wiedzieliśmy
  z pomiaru, który obejmował też sezony 2025–2026. Test nie jest więc w pełni niezależny.
- **Słaby punkt:** w 9 meczach Anglia – Portugalia z lat 2022–2024 nowe wartości wypadają
  gorzej w 6.

Rangi 114 drużyn z obecnych lig: 5 Elite, 13 Platinum, 32 Gold, 39 Silver, 16 Bronze,
9 Unranked.

Szybkość na produkcji: pierwsze otwarcie tabeli danego sezonu 0,7–0,8 s, następne 0,1–0,2 s.

## Długi techniczne

- **Wyszukiwarka gubi znane drużyny**: pokazuje 20 pierwszych wyników alfabetycznie, więc
  po wpisaniu „ar” nie ma Arsenalu. Można sortować po ratingu.
- **Tabela ligowa nie mieści się na telefonie**, a kolumna z odznaką jeszcze ją poszerzyła.
- **Beniaminek dostaje rating startowy swojej ligi**, choć zwykle jest od niej słabszy.
- **Plan Pro kończy się 27 stycznia 2027** — potem dane zamarzną w środku sezonu.
- Z poprzednich sesji: sezon bieżący wpisany na sztywno w `currentSeason.ts`, tabele i mecze
  importowane osobno, liczba spadkowiczów per liga, `.gitattributes`, `DEFAULT_SEASON = 2024`,
  brak obsługi błędów w `POST /import-leagues`, zrzuty ekranu do README, GitHub Actions,
  automatyczne odświeżanie danych.

## TODO na Sesję 25

> Trzeci model: Dixon-Coles. Kolejność z `roadmap.md`, Blok 6.

1. **Teoria Dixona-Colesa.** Czym różni się od naszego Poissona: siły ataku i obrony
   wszystkich drużyn dopasowane razem, więc liczy się jakość rywali. Do tego ważenie
   nowszych meczów i poprawka na niskie wyniki.
2. **Decyzje przed kodem**: z ilu sezonów korzystać, jak szybko stare mecze tracą na
   znaczeniu, co z beniaminkami, czym dopasować parametry.
3. **Wzory w osobnym pliku** w `backend/app/prediction/`, bez bazy, z testami.
4. **Model zgodny z `model_interface.py`** i wpis w `model_registry.py`.
5. **Porównanie z Elo i Poissonem** na tych samych 2159 meczach.
6. Jeśli starczy czasu: **kursy bukmacherskie** (`1 / szansa`).
