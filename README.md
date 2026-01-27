# Process Autopsy Analyzer

Interní mini-aplikace pro rychlou procesní analýzu (čas, čekání, rework, náklady, priorita automatizace). Postaveno na Streamlit (rychlé MVP). Ukládání je lokální přes JSON import/export.

## Setup

```bash
poetry install
```

## Spuštění

```bash
poetry run streamlit run app.py
```

## Process DSL formát

Každý řádek reprezentuje jeden krok:

```
Název | role | time_min | freq_per_week | manual(0/1) | wait_min | error_rate%
```

Příklad (demo dataset):

```
Poptávka | Sales | 30 | 10 | 1 | 60 | 5
Kvalifikace | Sales | 45 | 10 | 1 | 120 | 10
Analýza potřeb | Consultant | 120 | 6 | 1 | 180 | 8
Návrh řešení | Consultant | 180 | 4 | 1 | 240 | 6
Delivery | Engineer | 240 | 3 | 0 | 60 | 3
Předání | PM | 60 | 3 | 1 | 90 | 4
```

## Funkce

- Parser DSL s validací a chybami po řádcích.
- Ruční tabulkový editor kroků.
- Výpočty metrik (touch/wait/rework, náklady) a automation score.
- TOP 5 sekce (náklady, čekání, rework, automatizace).
- What-if simulace se slidery na úsporu času a chyb.
- Export CSV + JSON, import JSON.

## Testy

```bash
poetry run pytest
```
