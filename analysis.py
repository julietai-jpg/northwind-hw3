"""Northwind business analysis for HW 3: markets, customers, discounts.

Run ``python analysis.py`` to write figures, tables, and results.json.
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "Northwind_Database.xlsx"
FIG = ROOT / "docs" / "figures"
TAB = ROOT / "outputs" / "tables"

BLUE, ORANGE, GRAY, INK = "#257de0", "#f47230", "#9c9c9c", "#191919"

# Matched 10-month windows (same calendar months) for growth comparison.
# May 1998 is partial and May-Jun 1997 have no counterpart, so they are
# left out of the growth comparison only.
P1 = ("1996-07-01", "1997-04-30")
P2 = ("1997-07-01", "1998-04-30")


def style_axes(ax, title, xlabel, ylabel):
    """Apply the shared chart style to a matplotlib Axes.

    Args:
        ax (matplotlib.axes.Axes): Axes to style; modified in place.
        title (str): Left-aligned chart title.
        xlabel (str): X-axis label, including units.
        ylabel (str): Y-axis label, including units; may be empty.

    Returns:
        None.
    """
    ax.set_title(title, loc="left", fontsize=13, color=INK, pad=12)
    ax.set_xlabel(xlabel, color=INK)
    ax.set_ylabel(ylabel, color=INK)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRAY)
    ax.tick_params(colors="#666666")
    ax.grid(axis="y", color="#e6e6e6", linewidth=0.8)
    ax.set_axisbelow(True)


def save(fig, name):
    """Save a figure to the figures folder and close it.

    Args:
        fig (matplotlib.figure.Figure): Figure to save at 150 dpi.
        name (str): File name inside ``docs/figures``, e.g. ``a.png``.

    Returns:
        None. Writes the PNG and frees the figure's memory.
    """
    fig.tight_layout()
    fig.savefig(FIG / name, dpi=150)
    plt.close(fig)


def load_data(path=DATA):
    """Load the workbook and build one row per order line with revenue.

    Args:
        path (pathlib.Path): Northwind Excel workbook.

    Returns:
        pandas.DataFrame: Order lines joined to their order and customer,
        with ``Discount`` rounded to 2 decimals and added columns
        ``GrossRevenue``, ``NetRevenue``, and ``DiscountGiven`` in USD.
    """
    sheets = pd.read_excel(path, sheet_name=None)
    orders = sheets["Orders"]
    details = sheets["Orders Details"]
    customers = sheets["Customers"][["CustomerID", "CompanyName", "Country"]]

    lines = details.merge(orders, on="OrderID", how="left")
    lines = lines.merge(customers, on="CustomerID", how="left")
    lines["Discount"] = lines["Discount"].round(2)
    lines["GrossRevenue"] = lines["UnitPrice"] * lines["Quantity"]
    lines["NetRevenue"] = lines["GrossRevenue"] * (1 - lines["Discount"])
    lines["DiscountGiven"] = lines["GrossRevenue"] - lines["NetRevenue"]
    return lines


def q1_markets(lines):
    """Compare country revenue across matched 10-month periods.

    Saves the monthly revenue and country growth charts and the
    country growth table.

    Args:
        lines (pandas.DataFrame): Order lines from ``load_data``.

    Returns:
        dict: Period totals, overall growth (%), top five gaining
        countries, declining countries, and the top three gainers'
        share of total growth (%).
    """
    monthly = (
        lines.groupby(lines["OrderDate"].dt.to_period("M"))["NetRevenue"]
        .sum()
    )
    fig, ax = plt.subplots(figsize=(9, 4))
    full = monthly.iloc[:-1]  # drop partial May 1998
    x = full.index.to_timestamp()
    ax.plot(x, full.values / 1000, color=BLUE, linewidth=2)
    ax.plot(x, full.values / 1000, "o", color=BLUE, markersize=4)
    style_axes(ax, "Monthly net revenue, Jul 1996 - Apr 1998",
               "Order month", "Net revenue ($ thousands)")
    save(fig, "q1_monthly_revenue.png")

    def window(start, end):
        """Sum net revenue by country for orders in a date range.

        Args:
            start (str): First order date, ``YYYY-MM-DD``, inclusive.
            end (str): Last order date, ``YYYY-MM-DD``, inclusive.

        Returns:
            pandas.Series: Net revenue (USD) indexed by country.
        """
        mask = lines["OrderDate"].between(start, end)
        return lines[mask].groupby("Country")["NetRevenue"].sum()

    growth = pd.DataFrame({"Period1": window(*P1), "Period2": window(*P2)})
    growth = growth.fillna(0)
    growth["Change"] = growth["Period2"] - growth["Period1"]
    growth["PctChange"] = 100 * growth["Change"] / growth["Period1"]
    growth = growth.sort_values("Change")
    growth.round(0).to_csv(TAB / "q1_country_growth.csv")

    fig, ax = plt.subplots(figsize=(9, 6.5))
    colors = [BLUE if v >= 0 else ORANGE for v in growth["Change"]]
    ax.barh(growth.index, growth["Change"] / 1000, color=colors, height=0.7)
    ax.axvline(0, color=GRAY, linewidth=1)
    style_axes(ax, "Change in net revenue by country\n"
               "(Jul 97-Apr 98 vs. Jul 96-Apr 97)",
               "Change in net revenue ($ thousands)", "")
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color="#e6e6e6", linewidth=0.8)
    save(fig, "q1_country_growth.png")

    total1, total2 = growth["Period1"].sum(), growth["Period2"].sum()
    top = growth.sort_values("Change", ascending=False)
    return {
        "period1_total": round(total1),
        "period2_total": round(total2),
        "total_growth_pct": round(100 * (total2 / total1 - 1), 1),
        "top_gainers": top.head(5)[["Period1", "Period2", "Change"]]
        .round(0).reset_index().to_dict("records"),
        "decliners": growth[growth["Change"] < 0][
            ["Period1", "Period2", "Change"]
        ].round(0).reset_index().to_dict("records"),
        "top3_share_of_growth_pct": round(
            100 * top.head(3)["Change"].sum() / (total2 - total1), 1
        ),
    }


def q2_concentration(lines):
    """Measure how concentrated revenue is among customers.

    Saves the cumulative-share chart and the customer revenue table.

    Args:
        lines (pandas.DataFrame): Order lines from ``load_data``.

    Returns:
        dict: Customer count, total revenue, the top 20% of customers'
        count and revenue share (%), top-10 share (%), the top three
        customers, and the bottom half's share (%).
    """
    by_cust = (
        lines.groupby(["CustomerID", "CompanyName", "Country"])["NetRevenue"]
        .sum()
        .sort_values(ascending=False)
        .reset_index()
    )
    total = by_cust["NetRevenue"].sum()
    by_cust["Share"] = 100 * by_cust["NetRevenue"] / total
    by_cust["CumShare"] = by_cust["Share"].cumsum()
    by_cust["Rank"] = range(1, len(by_cust) + 1)
    by_cust.round(2).to_csv(TAB / "q2_customer_revenue.csv", index=False)

    n = len(by_cust)
    fig, ax = plt.subplots(figsize=(9, 4.5))
    pct_customers = 100 * by_cust["Rank"] / n
    ax.plot(pct_customers, by_cust["CumShare"], color=BLUE, linewidth=2)
    ax.plot([0, 100], [0, 100], color=GRAY, linestyle="--", linewidth=1)
    k20 = round(0.2 * n)
    y20 = by_cust.loc[k20 - 1, "CumShare"]
    ax.plot(100 * k20 / n, y20, "o", color=BLUE, markersize=8)
    ax.annotate(f"Top 20% of customers ({k20}) = {y20:.0f}% of revenue",
                (100 * k20 / n, y20), xytext=(42, 22),
                textcoords="data", color=INK,
                arrowprops={"arrowstyle": "-", "color": GRAY})
    ax.text(72, 60, "Equal-share line", color="#666666")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 102)
    style_axes(ax, "Cumulative share of net revenue by customer",
               "Customers ranked by revenue (% of all customers)",
               "Cumulative share of revenue (%)")
    save(fig, "q2_customer_pareto.png")

    return {
        "n_customers": n,
        "total_revenue": round(total),
        "top20pct_count": k20,
        "top20pct_share": round(y20, 1),
        "top10_share": round(by_cust.loc[9, "CumShare"], 1),
        "top3": by_cust.head(3)[["CompanyName", "Country", "Share"]]
        .round(1).to_dict("records"),
        "bottom_half_share": round(
            by_cust.iloc[n // 2:]["Share"].sum(), 1
        ),
    }


def q3_discounts(lines):
    """Relate discount level to order-line quantity and discount cost.

    Uses only the standard levels (0-25% in 5-point steps). Saves the
    quantity-by-discount chart and the discount level table.

    Args:
        lines (pandas.DataFrame): Order lines from ``load_data``.

    Returns:
        dict: Average quantity with and without a discount and by
        level, share of lines discounted (%), total discount (USD),
        discount as % of gross revenue, and lines excluded.
    """
    std = lines[lines["Discount"].isin([0, 0.05, 0.10, 0.15, 0.20, 0.25])]
    by_level = std.groupby("Discount").agg(
        Lines=("Quantity", "size"),
        AvgQuantity=("Quantity", "mean"),
        MedianQuantity=("Quantity", "median"),
        NetRevenue=("NetRevenue", "sum"),
        DiscountGiven=("DiscountGiven", "sum"),
    )
    by_level.round(2).to_csv(TAB / "q3_discount_levels.csv")

    fig, ax = plt.subplots(figsize=(8, 4.5))
    labels = [f"{int(d * 100)}%" for d in by_level.index]
    colors = [GRAY] + [BLUE] * (len(labels) - 1)
    ax.bar(labels, by_level["AvgQuantity"], color=colors, width=0.6)
    for i, v in enumerate(by_level["AvgQuantity"]):
        ax.text(i, v + 0.5, f"{v:.1f}", ha="center", color=INK, fontsize=9)
    style_axes(ax, "Average units per order line, by discount level",
               "Discount on the order line", "Average quantity (units)")
    save(fig, "q3_discount_quantity.png")

    no_disc = by_level.loc[0.0, "AvgQuantity"]
    disc = std[std["Discount"] > 0]["Quantity"].mean()
    return {
        "avg_qty_no_discount": round(no_disc, 1),
        "avg_qty_any_discount": round(disc, 1),
        "avg_qty_by_level": by_level["AvgQuantity"].round(1).to_dict(),
        "share_lines_discounted_pct": round(
            100 * (lines["Discount"] > 0).mean(), 1
        ),
        "total_discount_given": round(lines["DiscountGiven"].sum()),
        "discount_pct_of_gross": round(
            100 * lines["DiscountGiven"].sum()
            / lines["GrossRevenue"].sum(), 1
        ),
        "nonstandard_lines_excluded": int(len(lines) - len(std)),
    }


def main():
    """Run all three analyses and save their outputs.

    Args:
        None.

    Returns:
        None. Writes figures, CSV tables, and ``outputs/results.json``,
        and prints the results.
    """
    FIG.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)
    lines = load_data()
    results = {
        "q1_markets": q1_markets(lines),
        "q2_concentration": q2_concentration(lines),
        "q3_discounts": q3_discounts(lines),
    }
    out = ROOT / "outputs" / "results.json"
    out.write_text(json.dumps(results, indent=2, default=str))
    print(json.dumps(results, indent=2, default=str))


if __name__ == "__main__":
    main()
