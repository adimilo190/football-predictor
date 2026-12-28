# Sesja 23 — 28 grudnia 2026

> **Drugi model predykcji: Elo.** Powstał od wzorów po produkcję: ratingi ze wszystkich
> meczów od 2022 roku, szanse 1/X/2 z różnicy ratingów, bramki losowane z podobnych meczów
> z przeszłości. Działa w przewidywaniu meczu (także między ligami) i w symulatorze.
> Pierwsze porównanie z Poissonem **wygrywa Elo**.

## Decyzje (i dlaczego)

- **Start od 1000, K = 40 przez pierwsze 30 meczów drużyny, potem 20.** Nowa drużyna ma
  rating wzięty z sufitu, więc na początku powinien zmieniać się szybciej.
- **Remis z własnego wzoru: `1.2 * E * (1 - E)`.** Elo zna tylko oczekiwany wynik `E`.
  Remis jest najczęstszy, gdy drużyny są równe, i ten wzór dokładnie tak działa. Jeden
  mnożnik dla wszystkich lig, bo osobne nie dały lepszych wyników.
- **Bramki z historii, bez Poissona.** Model najpierw losuje, kto wygra, a potem wynik
  z 1000 meczów o najbliższym `E`, które skończyły się tak samo. Każdy mecz jest w historii
  dwa razy: raz oczami gospodarza, raz gościa.
- **Które mecze się liczą:** ligi bez baraży, Liga Mistrzów i Liga Europy od fazy
  grupowej/ligowej, Liga Konferencji i puchary krajowe od ćwierćfinałów.
- **Ratingów nie zapisujemy w bazie.** Liczą się z meczów, a gotowe zostają w pamięci do
  następnego importu, więc nowe mecze wchodzą do rankingu same.
- **Elo porównuje ligi** (`supports_cross_league = True`), bo łączą je europejskie puchary.
- **Model mówi, z którego sezonu korzysta** (`uses_current_season`). Poisson potrzebuje
  zakończonego sezonu, Elo bieżącego.

## Co zostało zrobione

1. **Import historii 2022–2025** lokalnie i na produkcji. Obie bazy mają po 21 558 meczów
   i zgadzają się mecz po meczu.
2. **`elo_math.py`** — wzory: oczekiwany wynik, K, zmiana ratingu, szanse 1/X/2.
3. **`elo_ratings.py`** — przejście po meczach w kolejności dat.
4. **`elo_model.py`** — model zgodny z `model_interface.py`, wpis w `model_registry.py`.
5. **Podłączenie** — wybór sezonu w symulatorze i na stronie, osobna liga dla każdej
   drużyny przy Elo, sekcja „Most likely scores" ukryta, gdy model jej nie podaje.
6. **Przyspieszenie** — na produkcji przewidywanie z 2,4–3,1 s do 0,1–0,2 s (pierwsze po
   imporcie: 1,8 s), symulacja z 5,1–5,5 s do 1,7–2,1 s.
7. **Zmiana nazw**: `team_strength.py` → `poisson_team_strength.py`, `HOME_ADVANTAGE` →
   `POISSON_HOME_ADVANTAGE`, bo Elo ma własną przewagę boiska.

Testów jest 60 (było 37).

## Czego się nauczyliśmy

- **Elo** — rating zmienia się o `K * (wynik - oczekiwany wynik)`, więc wygrana z silnym
  daje więcej niż wygrana ze słabym.
- **Lokalnie szybko nie znaczy szybko.** Darmowy Render jest około 10 razy wolniejszy od
  naszego komputera. Czas trzeba mierzyć tam, gdzie aplikacja naprawdę działa.
- **Pobieraj tylko potrzebne kolumny.** Całe obiekty z bazy zajmowały 184 ms, sześć kolumn
  31 ms.
- **Pamięć podręczna wymaga odpowiedzi na pytanie „kiedy to wyrzucić".** U nas: po imporcie.
- **Flaga w modelu to nie gotowa funkcja.** `supports_cross_league` było ustawione, ale
  strona i endpoint dalej wymagały jednej ligi.
- **Model ocenia się po prawdopodobieństwach, nie po samych trafieniach.** Log-loss karze
  za pewność siebie, gdy model się myli.

## Pomiar: Elo kontra Poisson

Jednorazowy skrypt poza repo, tylko odczyt z bazy. 2159 meczów ligowych z sezonów 2025
i 2026. Każdy mecz przewidywany bez znajomości jego wyniku: Elo ratingami sprzed meczu,
Poisson tabelą poprzedniego sezonu, czyli tak jak w aplikacji.

| Wariant | Log-loss | Brier | Trafione 1/X/2 |
|---|---|---|---|
| **Elo** | **0.979** | **0.582** | **52.9%** |
| Poisson | 0.996 | 0.593 | 51.6% |

Log-loss w podziale na sezony:

| Wariant | 2025 (1505 meczów) | 2026 (654 mecze) |
|---|---|---|
| Elo | 0.985 | 0.967 |
| Elo zamrożone przed sezonem | 0.989 | 0.972 |
| Poisson | 1.002 | 0.981 |
| to samo dla każdego meczu (częstości ligowe) | 1.070 | 1.075 |

- **Przewaga Elo jest pewna, ale nieduża**: 0.017 log-loss, przedział 95% od 0.006 do 0.027.
- **Większość przewagi nie bierze się z bieżącego sezonu.** Elo zamrożone przed sezonem też
  wygrywa z Poissonem. Możliwe powody: kilka lat historii i uwzględnianie siły rywali.
- **Poisson zawyża szanse gospodarza**: gdy daje mu średnio 49%, wygrywa 42% meczów. Elo
  przy 49% trafia w 47%.
- **Zastrzeżenia:** pominięte są 789 meczów beniaminków, bo Poisson nie ma dla nich danych.
  Przewaga boiska i mnożnik remisu w Elo były dobierane częściowo na tych samych meczach,
  co mu trochę pomaga.

### Elo między ligami

509 meczów pucharowych od 2022 roku między drużynami z różnych lig z naszych tabel.

| Mecze | Log-loss Elo | Te same szanse dla każdego meczu |
|---|---|---|
| w jednej lidze (2024–2026) | 0.982 | 1.074 |
| między ligami (2022–2026) | 1.021 | 1.035 |

- **Między ligami Elo jest niewiele lepsze od zgadywania**: przewaga 0.014 mieści się
  w granicy przypadku (przedział 95% od -0.017 do 0.045).
- **Premier League jest oceniana za nisko, Portugalia za wysoko.** Punkty zdobyte minus
  oczekiwane, na mecz: Anglia +0.12, Hiszpania 0.00, Włochy +0.01, Niemcy -0.03,
  Francja -0.06, Portugalia -0.13. Poza przypadkiem są tylko Anglia i Portugalia.
- **Powód:** każdy startuje z 1000, a mecze ligowe prawie nie zmieniają średniej ligi.
  Przesuwają ją dopiero puchary, a tych jest mało.
- Gospodarze w pucharach zdobywają 0.605 punktu na mecz, Elo oczekuje 0.558.

## Długi techniczne

- **Plan Pro kończy się 27 stycznia 2027** — potem dane zamarzną w środku sezonu.
- **Pamięć ratingów znika po restarcie serwera** i nie wie o zmianach zrobionych w bazie
  z pominięciem importu.
- **Tabele i mecze importują się osobno**, więc świeżo rozegrany mecz bywa w meczach, a nie
  ma go jeszcze w tabeli. Symulator nie dolicza wtedy za niego punktów.
- **Sezon bieżący jest wpisany na sztywno** w `frontend/src/shared/currentSeason.ts`.
- Mecz Rennes – PSG (2026) jest w API dwa razy z Rennes jako gospodarzem.
- Z poprzednich sesji: liczba spadkowiczów per liga, `.gitattributes` (pliki dalej zapisują
  się z CRLF), `DEFAULT_SEASON = 2024`, `KNOCKOUT_ROUNDS` bez wczesnych rund, brak obsługi
  błędów w `POST /import-leagues`, zrzuty ekranu do README, GitHub Actions, automatyczne
  odświeżanie danych.

## TODO na Sesję 24

> Poprawka na siłę ligi w Elo, potem Elo i rangi w interfejsie, na końcu Dixon-Coles. Kolejność z `roadmap.md`, Blok 6.

1. **Siła ligi w Elo.** Inny rating startowy dla każdej ligi zamiast 1000 dla wszystkich.
   Wartości dobrać na starszych meczach pucharowych, a sprawdzić na nowszych. Musi się
   poprawić wynik między ligami, a wynik wewnątrz lig nie może się pogorszyć. Do
   rozstrzygnięcia: rating startowy drużyn spoza naszych sześciu lig i to, czy puchary
   potrzebują większej przewagi boiska. **Przed rangami**, bo zmieni ratingi, a od nich
   zależą progi.
2. **Progi rang.** Ustalone jest tylko Elite od 1300 i to, że 3 to najwyższy stopień.
   Trzeba rozpisać Bronze, Silver, Gold i Diamond 1–3, patrząc na to, jak rozkładają się
   ratingi 262 drużyn.
3. **Funkcja `rating → ranga`** w osobnym pliku w `backend/app/prediction/` + testy progów.
   Unranked, gdy drużyna ma mniej niż 30 meczów.
4. **Rating, liczba meczów i ranga w odpowiedziach API**: `GET /teams?search=` i
   `GET /leagues/{id}/standings`. Ratingi brać z `get_elo_ratings()`, nie liczyć od nowa.
   Tabela sezonu S używa ratingów z sezonów ≤ S. Poniżej 30 meczów rating i liczba meczów
   są ukryte.
5. **Wygląd rang** w wyszukiwarce i tabelach (frontend, robi asystent).
6. Jeśli starczy czasu: **teoria Dixona-Colesa**. Razem z nim wraca ważenie nowszych meczów,
   a zaraz po nim kursy bukmacherskie (`1 / szansa`).
