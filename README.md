# Strona akademicka — dr inż. Grzegorz Radzki

Dwujęzyczna strona akademicka (`PL` / `EN`) zbudowana w oparciu o **Jekyll** oraz motyw **multi-language-al-folio** (`jekyll-polyglot` + `jekyll-scholar`).

## Struktura treści

- `_pages/pl/`, `_pages/en/` — podstrony w języku polskim (domyślnym, `/`) oraz angielskim (`/en/`):
  - `about.md` — biogram, afiliacje, pasek wskaźników bibliometrycznych, wybrane publikacje
  - `publications.md` — pełna lista publikacji z wyszukiwarką
  - `talks.md` — wystąpienia konferencyjne
  - `service.md` — role w komitetach konferencyjnych i recenzje naukowe
- `_data/talks.yml` — lista wystąpień konferencyjnych (edytowana ręcznie)
- `_data/service_overrides.yml` — role konferencyjne i recenzje spoza ORCID (np. EasyChair)
- `_data/service.yml` — automatycznie łączona lista ról i recenzji (ORCID + Crossref + `service_overrides.yml`)
- `_data/socials.yml` — linki do profili (ORCID, Google Scholar, ResearchGate, LinkedIn)
- `_bibliography/papers.bib` — automatycznie generowana baza BibTeX
- `_bibliography/overrides.yml` — ręczne korekty publikacji (np. `selected: "true"`, dodatkowe DOI, ukrycie pozycji)
- `_data/metrics.yml` — automatycznie aktualizowane metryki z OpenAlex (liczba publikacji, cytowania, indeks h)

## Automatyczna aktualizacja publikacji

Workflow [`.github/workflows/update-publications.yml`](.github/workflows/update-publications.yml) uruchamia się automatycznie w każdy poniedziałek rano (oraz ręcznie przez **Actions → Update publications → Run workflow**):

1. Pobiera listę prac, recenzji i usług z publicznego API **ORCID** (`0000-0002-0688-1764`) oraz **OpenAlex**.
2. Pobiera i normalizuje rekordy BibTeX oraz nazwy czasopism (po ISSN dla recenzji) z **Crossref**.
3. Uzupełnia liczby cytowań, abstrakty oraz wskaźnik `h-index` z **OpenAlex**.
4. Nakłada ustawienia z `_bibliography/overrides.yml` oraz `_data/service_overrides.yml`.
5. Jeśli pojawiły się zmiany, commituje `_bibliography/papers.bib`, `_data/metrics.yml` i `_data/service.yml`, po czym automatycznie przebudowuje i wdraża stronę na gałąź `gh-pages`.

*(Opcjonalnie)* Jeśli w przyszłości dodasz w **Settings → Secrets and variables → Actions** sekrety `SCOPUS_API_KEY` oraz `SCOPUS_INSTTOKEN`, skrypt automatycznie pobierze również cytowania ze Scopusa.

### Ręczne uruchomienie lokalnie

```bash
.venv/bin/python scripts/update_publications.py

# Import raportu aktywności z IFAC PaperPlaza (ActRpt-*.rtf):
.venv/bin/python scripts/update_publications.py --import-paperplaza ActRpt.rtf
```

## Budowanie i podgląd lokalny

```bash
export PATH="$HOME/micromamba/envs/jekyll/bin:$PATH"
bundle exec jekyll serve --lsi false
```

Lub przez Docker:

```bash
docker compose up
```

## Konfiguracja GitHub Pages (jednorazowo po wdrożeniu)

1. W ustawieniach repozytorium otwórz **Settings → Pages**.
2. W sekcji **Build and deployment → Source** wybierz **Deploy from a branch**, a jako gałąź ustaw **`gh-pages` / `/ (root)`**.
