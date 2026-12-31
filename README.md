# Mateusz Zaborski — West Coast Swing Judging CV

Public single-page A4 judging CV published via GitHub Pages:

- **Live HTML:** https://framebyframehq.github.io/judging/
- **Direct PDF:** https://framebyframehq.github.io/judging/cv.pdf

## Jak edytować ręcznie

### 1. Edycja lokalna (HTML + aktualizacja PDF)
1. Edytuj [`index.html`](index.html) w dowolnym edytorze (VS Code, Notepad++, Cursor itp.). Każda sekcja jest oznaczona komentarzem HTML (`<!-- HEADER -->`, `<!-- KEY METRICS -->`, `<!-- JUDGING EXPERIENCE -->`, `<!-- COMPETITIVE HIGHLIGHTS -->`, itd.).
2. Wygeneruj nowy `cv.pdf`:
   ```powershell
   python render.py
   ```
   *(Wymaga `playwright` i lokalnego Chrome/Edge; alternatywnie otwórz `index.html` w Chrome → `Ctrl+P` → **Save as PDF**, skala 100%, marginesy: brak, zaznacz **Background graphics**).*
3. Wypchnij zmiany na GitHub Pages:
   ```powershell
   git add index.html cv.pdf
   git commit -m "Update WCS judging CV"
   git push
   ```
   GitHub Pages odświeży stronę w ~30–60 sekund.

### 2. Szybka edycja w przeglądarce (bez komputera)
Możesz kliknąć `index.html` bezpośrednio na GitHubie i użyć ikony ołówka (*Edit this file*). Pamiętaj jednak, że `cv.pdf` nie przebudowuje się automatycznie — po powrocie do komputera uruchom `python render.py` i wypchnij nowy PDF.

## Pliki w repo
- `index.html` — jedyne źródło prawdy (layout, style, treść, przycisk *Download PDF* ukryty przy druku).
- `headshot-cutout.webp` — zdjęcie profilowe bez tła (1200×1500 px, 4:5).
- `og-image.jpg` — podgląd linku (1200×630, zrzut hero).
- `cv.pdf` — wygenerowany 1-stronicowy PDF A4 z klikalnymi linkami.
- `render.py` — skrypt generujący i weryfikujący `cv.pdf` (sprawdza liczbę stron, brak overflow i obecność linków).
