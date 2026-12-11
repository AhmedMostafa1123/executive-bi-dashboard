# Executive Sales Dashboard — Online Retail

An interactive Streamlit dashboard that turns a year of online retail orders into a
management view: how much we sold, where it came from, what people bought and when.
It was built for the BIDM Section 5, Assignment 3 brief ("Build & Deploy Your Executive
BI Dashboard").

**Published report:** https://ahmedmostafa1123.github.io/executive-bi-dashboard/ — a static
snapshot of this analysis built with Plotly. The charts there are interactive (hover for figures,
zoom and pan, and click a treemap block to drill into the products), but the sidebar filters, the
period deltas on the KPI cards and the CSV download only exist in the Streamlit app.

**Run the Streamlit app:** `pip install -r requirements.txt` then `streamlit run app.py`.

## What the dashboard does

Everything on the page reacts to the filters in the sidebar, so a manager can move from
the whole business down to one market in two clicks.

**Filters**
- Reporting period (date range, defaults to the last six months of the data)
- Markets (multi-select on the billing country)
- Product category (multi-select)
- Customer type (all / registered only / guest only)
- Number of products to list in the ranking table

If a filter combination returns no orders, the app says so and stops instead of drawing
empty charts.

**KPI cards**
Revenue, orders, average order value, registered customers and units sold. Each card shows
the change against the previous period of the same length, so the numbers have context and
not just a total.

**Charts** (all Plotly, all interactive)
1. Revenue trend by month, with orders on a second axis, so volume and value can be read together.
2. Market comparison: the ten biggest countries by revenue.
3. Treemap of category to product: click a block to drill into the products inside a category.
4. Heatmap of revenue by day of week and hour of day, which shows when customers actually order.

**Automated insight** — a short written callout above the charts that recalculates with the
filters: strongest month, biggest market, leading category, latest month versus the one before,
and how much of the business is guest checkout versus repeat customers.

**Download** — the filtered rows as a CSV, ready for Excel or a pivot table.

## The dataset

[Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) from the UCI Machine
Learning Repository: every transaction of a UK online gift retailer. I used the
`Year 2010-2011` sheet, which covers 01 Dec 2010 to 09 Dec 2011.

Source, licence and citation — the dataset is published openly by the UCI Machine Learning
Repository under the Creative Commons Attribution 4.0 International (CC BY 4.0) licence:

> Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning Repository.
> https://doi.org/10.24432/C5CG6D

Changes I made to it, as the licence requires me to state: I used only the `Year 2010-2011` sheet,
removed cancellations, non-merchandise lines and rows with a non-positive quantity or price, added
a `Revenue` column, a guest/registered flag and my own product categories, and saved the result as
a gzipped CSV. Nothing was added from another source.

The `CustomerID` column is kept as published: these are the retailer's anonymous five-digit customer
numbers, with no names, addresses, emails or payment details anywhere in the dataset.

Cleaning applied before saving the working file:
- dropped rows with no invoice, stock code, description or date
- removed cancelled invoices (invoice numbers starting with `C`) and their negative quantities
- removed non-merchandise lines: postage, manual adjustments, bank charges, gift vouchers and
  the bad-debt adjustment row
- kept only rows with a positive quantity and a positive unit price
- added `Revenue = Quantity × UnitPrice`
- flagged guest orders (no customer ID) as `Guest` and the rest as `Registered`
- grouped the ~4,000 products into 13 categories with keyword rules on the description, because
  the dataset has no category field

The cleaned file is committed as `data/retail_sales_2011.csv.gz` (527,507 rows, 38 markets,
£10.27M of revenue). It is gzipped only to keep the repository light — `pandas.read_csv` reads
it directly, and it is loaded through a relative path with `@st.cache_data`.

## What the data says

- Revenue is heavily seasonal: **November 2011 was the peak month at £1.46M**, roughly three
  times February 2011 (£0.51M), and the run-up to Christmas drives most of the year.
- The business is **85% United Kingdom**. The next markets (Netherlands, Ireland, Germany,
  France) are each under 3%, so international growth is still small.
- **Kitchen & Dining (22%) and Bags & Cases (16%)** are the strongest categories, and the single
  best-selling product is the Regency Cake Stand 3 Tier at £174K.
- **Tuesday and Thursday are the busiest trading days** (about 21% of revenue each) and Sunday is
  the quietest at 8%; there are no Saturday orders at all.
- About **15% of revenue comes from guest checkouts**, which is a useful reminder that a
  meaningful share of buyers never become identified customers.

## Run it locally

```bash
git clone <this repository>
cd executive-bi-dashboard
pip install -r requirements.txt
streamlit run app.py
```

The app opens on http://localhost:8501.

## Project structure

```
.
├── app.py                        # the dashboard
├── data/
│   └── retail_sales_2011.csv.gz  # cleaned sales extract
├── docs/
│   └── index.html                # interactive Plotly report published on GitHub Pages
├── scripts/
│   └── prepare_data.py           # rebuilds the cleaned dataset from the raw workbook
├── .streamlit/
│   └── config.toml               # custom dark theme
├── requirements.txt
└── README.md
```

## Notes and limitations

- Amounts are in GBP, the currency of the source data, and revenue is gross of returns because
  cancellations were removed during cleaning.
- The product categories are my own keyword rules, so a few descriptions fall into `Other`.
- Customer analysis only covers orders that carry a customer ID; guest orders are counted in
  revenue and orders but cannot be attributed to a person.
- The extract covers one trading year, so month-on-month comparisons are seasonal and should not
  be read as year-on-year growth.

## Author

Ahmed Mostafa — BIDM Section 5, Assignment 3.
