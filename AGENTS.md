# AGENTS.md — wcs-cv

Publiczne, 1-stronicowe (A4) sędziowskie CV West Coast Swing Mateusza Zaborskiego publikowane przez GitHub Pages (`https://mpzaborski.github.io/wcs-cv/`).

## Źródło prawdy i pliki
- `index.html` — jedyne źródło treści i stylów (wariant **Vivid Cobalt `#2563EB`**). Używa wyłącznie względnej ścieżki `headshot.jpg`. Przycisk `.download-btn` jest widoczny tylko w `@media screen` i ukrywany w `@media print`.
- `headshot.jpg` — portret w przykucu (640×800, 4:5, ciemne tło studyjne).
- `cv.pdf` — gotowy artefakt A4 generowany z `index.html` przez `python render.py`.
- `render.py` — renderuje `cv.pdf` przez Playwright + Chrome/Edge w trybie `media="print"`, weryfikuje dokładnie **1 stronę**, brak overflow (`pageScrollH <= pageClientH`) oraz obecność klikalnych linków `/URI`.

## Zasady bezpieczeństwa (repo publiczne!)
- **Nigdy** nie umieszczaj tu prywatnych danych z repo `mateusz-cv` (adres domowy, numer telefonu, dane finansowe, klucze/tokeny).
- Przed każdym commitem sprawdzaj `git status` i `git diff --cached` i dodawaj pliki jawnie (`git add index.html cv.pdf ...`, bez `git add -A`).

## Weryfikacja przed pushem
1. `python render.py` (musi zwrócić `Rendered pages: 1`, `Missing URIs: []`, brak overflow).
2. Wizualnie sprawdź wyeksportowany PNG podglądu (ukryty przycisk *Download PDF*, ostre zdjęcie, równy margines stopki).
