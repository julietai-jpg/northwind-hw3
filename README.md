# Northwind Business Analysis

Python analysis of the Northwind database that answers three business questions:

1. **Markets:** Which countries are growing or declining, and where should sales focus?
2. **Customer concentration:** How dependent is Northwind on a few customers?
3. **Discounts:** Do discounts lead to larger orders, and are deep discounts worth it?

Webpage: `docs/index.html` (published with GitHub Pages: **[https://julietai-jpg.github.io/northwind-hw3/]**)

## Repository layout

```
analysis.py                 All analysis code (one script)
requirements.txt            Python dependencies
data/Northwind_Database.xlsx  Course dataset (input)
docs/index.html             Webpage with findings
docs/figures/*.png          Charts used on the webpage (generated)
outputs/tables/*.csv        Tables behind each chart (generated)
outputs/results.json        Every number quoted on the webpage (generated)
```

## How to reproduce

Requires Python 3.10 or later.

```bash
git clone <this-repo-url>
cd <repo-folder>
pip install -r requirements.txt
python analysis.py
```

The script reads `data/Northwind_Database.xlsx`, then regenerates every figure in
`docs/figures/`, every table in `outputs/tables/`, and `outputs/results.json`.
It also prints the results. Re-running it gives the same numbers each time.

## Where each webpage element comes from

| Webpage element | Function in `analysis.py` | Output file |
|---|---|---|
| Q1 monthly revenue chart | `q1_markets` | `docs/figures/q1_monthly_revenue.png` |
| Q1 country growth chart and table | `q1_markets` | `docs/figures/q1_country_growth.png`, `outputs/tables/q1_country_growth.csv` |
| Q2 Pareto curve and table | `q2_concentration` | `docs/figures/q2_customer_pareto.png`, `outputs/tables/q2_customer_revenue.csv` |
| Q3 discount chart and table | `q3_discounts` | `docs/figures/q3_discount_quantity.png`, `outputs/tables/q3_discount_levels.csv` |
| Summary numbers in the text | all of the above | `outputs/results.json` |

## Method notes

- **Net revenue** = `UnitPrice × Quantity × (1 − Discount)` from `Orders Details`, using the
  price on each order line rather than the current product price. Freight is excluded.
- **Growth comparison (Q1)** uses two matched 10-month periods with the same calendar months:
  Jul 1996–Apr 1997 vs. Jul 1997–Apr 1998. This avoids seasonal effects and the partial
  final month (orders end on 6 May 1998).
- **Discounts (Q3)** are rounded to 2 decimals before grouping, to avoid floating-point
  mismatches. Eight lines with non-standard discounts (1–6%) are left out of the
  by-level chart but included in the overall discount totals.
- 21 orders have no ship date. They are counted because the revenue was booked.
- Columns added to the `Product` sheet in earlier assignments (`Cheap`, `NewPrice`, etc.)
  are not used.

## Documentation

All functions have Google-style docstrings (PEP 257) written with the course
`SKILL.md` (python-docstrings skill).
