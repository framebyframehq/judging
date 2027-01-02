# AGENTS.md — framebyframe

Taneczna strona i portfolio Mateusza Zaborskiego (West Coast Swing). Dziś jest to 1-stronicowe CV sędziowskie, robocza marka to **framebyframe** (rama w tańcu + analiza klatka po klatce).

- **Folder lokalny:** `framebyframe` (wcześniej `framebyframe-webpage`, a jeszcze wcześniej `wcs-cv`). To jedyna kopia robocza, nie twórz drugiej.
- **Repo:** `framebyframehq/judging` (publiczne, wcześniej `mpzaborski/wcs-cv`), gałąź `main`, GitHub Pages: https://framebyframehq.github.io/judging/
- **Hub:** `framebyframehq/framebyframehq.github.io` (lokalnie podfolder `hub/`: osobne repo git z własnym commitem i pushem, ignorowane przez to repo), https://framebyframehq.github.io/ linkuje do `/judging/`.
- Ścieżki w HTML są względne. Pełne adresy są tylko w tagach `canonical` i `og:*`. Zmiana nazwy repo zmieniłaby adres strony i linki do PDF, rób to tylko na wyraźną prośbę Mateusza.

## Praca na zmianę: Gemini (Antigravity) i Claude

Nad projektem pracują na zmianę dwaj agenci. Traktuj pracę drugiego jak pracę kolegi z zespołu.

**Start zmiany**
1. Przeczytaj ten plik, a potem `NOTES.local.md` (lokalny dziennik: stan, decyzje, następne kroki).
2. Uruchom `git fetch origin`, `git status -sb` i `git log --oneline -10`.
3. Niezacommitowane pliki mogą być pracą drugiego agenta w toku. Nie usuwaj ich, nie cofaj ani nie nadpisuj bez sprawdzenia dziennika, a w razie wątpliwości zapytaj Mateusza.

**W trakcie**
- Rozwijaj istniejące rozwiązania zamiast pisać je od nowa. Jeśli coś trzeba zmienić, zapisz w dzienniku co i dlaczego, rzeczowo, bez oceniania autora.
- Nie odwracaj decyzji Mateusza zapisanych w dzienniku.
- Jeden agent naraz edytuje pliki.

**Koniec zmiany**
1. Zostaw działający stan po weryfikacji z sekcji niżej.
2. Dopisz wpis na górze dziennika w `NOTES.local.md`: data, agent, co zrobione, co niedokończone, następny krok.
3. Trwałe zasady i zmiany struktury dopisz do tego pliku w tym samym commicie.

## Pliki
- `index.html` — jedyne źródło treści, stylów i animacji (bez bibliotek). Akcent: Vivid Cobalt `#2563EB`.
- `logo.svg` — znak framebyframe (01H Stretch): `currentColor` + `--logo-accent`. Ta sama geometria jest w `<symbol id="fbf-mark">` w `index.html`, więc zmieniaj oba. Na stronie tylko przy eyebrow i w stopce; nazwisko zostaje głównym punktem.
- `design/logo/framebyframe.vectorcraft` — źródło znaku 01H w VectorCraft.
- `favicon.svg`, `favicon.ico` — uproszczony znak bez narożników, czytelny w 16 px.
- `headshot-cutout.webp` — zdjęcie w hero i PDF: 1200×1500 (4:5), przezroczyste tło.
- `headshot.jpg` — poprzednia wersja tego samego kadru z tłem, obecnie nieużywana.
- `og-image.jpg` — podgląd linku (1200×630), zrzut hero. Odśwież po większej zmianie hero.
- `cv.pdf` — A4 generowane z `index.html` przez `python render.py`. Nie edytuj ręcznie.
- `render.py` — render PDF (Playwright + Chrome/Edge) i kontrola: 1 strona, brak overflow, linki, wartości liczników.
- `tools/prep-portrait.py` — usuwanie tła z portretów (autor: Gemini).
- Tylko lokalnie, poza git: `NOTES.local.md`, `tools/raw/`, `tools/out/`, wszystkie `*.png`. Szkice logo leżą w `design/logo/archive/` (nieśledzone).

## Układ i ograniczenia
- Trzy niezależne widoki: PDF/print (1 strona A4), mobile (`max-width: 640px`), desktop (`min-width: 768px`). Zmiana jednego nie może zepsuć pozostałych.
- Tło hero na ekranie to dokładnie `#050809`. Zdjęcie nie może mieć widocznej krawędzi, a szwów nie maskujemy w CSS, tylko poprawiamy plik zdjęcia.
- Animacje: w HTML zostają wartości docelowe (`24`, `12`, `11 yrs`) i `opacity: 1`. Stan początkowy nadaje wyłącznie klasa `.js-motion`. Print i `prefers-reduced-motion` pokazują od razu stan końcowy.
- Zmiana liczb w statystykach wymaga aktualizacji asercji w `render.py`.
- Treść strony jest po angielsku, z Mateuszem rozmawiamy po polsku.

## Zdjęcia: usuwanie tła
Uruchamiaj w Pythonie z ComfyUI (torch + CUDA, model `ZhengPeng7/BiRefNet-portrait` jest już w cache):

```powershell
& "$env:USERPROFILE\ComfyUI-Installs\ComfyUI\ComfyUI\.venv\Scripts\python.exe" tools\prep-portrait.py WEJSCIE.jpg --out-dir tools\out --name NAZWA
```

Zawsze obejrzyj `NAZWA_diagnostic.png` (podbita jasność na trzech tłach). Na jasnym tle krawędzie czarnych ubrań bywają nierówne; na ciemnym hero tego nie widać.

## Bezpieczeństwo (repo publiczne!)
- Nie publikuj adresu domowego, telefonu, danych finansowych, kluczy ani tokenów. Nie czytaj `.env` i plików z poświadczeniami.
- Surowe zdjęcia z sesji zostają lokalnie.
- Dodawaj pliki jawnie (`git add index.html cv.pdf ...`). Zakaz `git add -A` i `git push --force`. Przed commitem sprawdź `git diff --cached`.
- Push na `main` to publikacja strony. Rób go, gdy Mateusz o to poprosi.

## Weryfikacja przed pushem
1. `python render.py` musi dać `Rendered pages: 1`, `Missing URIs: []` i brak overflow.
2. Obejrzyj zrzuty: mobile 390×844, desktop 1440×900 lub 1920×1080 oraz PDF. Sprawdź zdjęcie, przycisk *Download PDF* i brak poziomego przewijania.
3. Po pushu odczekaj około minuty i sprawdź stronę online.