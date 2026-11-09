# Tableau build guide: Marketplace Performance Dashboard

This guide builds the four-page management dashboard in **Tableau Public** (free) or Tableau Desktop, using the files in this folder. Allow about 2–3 hours the first time. Each step says exactly what to drag where.

The finished web version at `docs/index.html` shows the target design for each page.

---

## 0. Files and setup

| File | Use |
|---|---|
| `data/orders.csv` | **Main source.** One row per order (99,441 rows) |
| `data/seller_scorecard.csv` | One row per seller, with tier and status |
| `data/cohort_retention.csv` | Customer retention by first-purchase month |
| `data/review_drivers.csv` | Review score by delivery outcome (pre-aggregated) |
| `data/order_items.csv` | One row per item (category analysis) |
| `marketplace_analytics.hyper` | All tables in one Tableau extract (Tableau Desktop) |

1. Install **Tableau Public** from public.tableau.com (free), and create a free account.
2. Open Tableau, then choose **Connect → Text file → `orders.csv`**.
3. Add a **data source filter** (top right of the Data Source page → *Filters → Add*): `In Analysis Period` = **True**.
   This keeps the 20 complete months (Jan 2017 – Aug 2018).
4. Repeat steps 2–3 for `order_items.csv`. Then connect `seller_scorecard.csv` and `cohort_retention.csv`, which don't need the filter.
5. On the Orders source, check the field types:
   - **Purchase Date** and **Month** should be *Date*.
   - **Customer State** should be *Geographic Role → State/Province*. Set the country to Brazil through *Map → Edit Locations*.

**Colours used throughout:**

| Colour | Hex | Used for |
|---|---|---|
| Blue | `#2a78d6` | Main measures |
| Orange | `#eb6834` | Comparison or attention |
| Green | `#1baf7a` | Positive |
| Status: good | `#0ca30c` | |
| Status: warning | `#fab219` | |
| Status: critical | `#d03b3b` | |
| Background | `#f4f3ef` | Dashboard background |
| Cards | `#fcfcfb` | |

---

## 1. Calculated fields (Orders data source)

Create these with **Analysis → Create Calculated Field**, copying the name and formula exactly.

| Name | Formula | Format |
|---|---|---|
| `Orders (count)` | `COUNTD([Order ID])` | Number, 0 dp |
| `GMV (BRL)` | `SUM([GMV])` | Currency R$, 0 dp, K/M units |
| `Average Order Value` | `SUM([GMV]) / COUNTD([Order ID])` | Currency R$, 2 dp |
| `Customers` | `COUNTD([Customer ID])` | Number |
| `On-time Rate` | `SUM(IIF([Delivered] AND NOT [Late], 1, 0)) / SUM(IIF([Delivered], 1, 0))` | Percentage, 1 dp |
| `Late Rate` | `1 - [On-time Rate]` | Percentage, 1 dp |
| `Avg Delivery Days` | `AVG([Delivery Days])` | Number, 1 dp |
| `Avg Promised Days` | `AVG([Promised Days])` | Number, 1 dp |
| `Avg Review` | `AVG([Review Score])` | Number, 2 dp |
| `Low Review Rate` | `SUM(IIF([Low Review], 1, 0)) / COUNT([Review Score])` | Percentage, 1 dp |
| `Repeat Order Share` | `SUM(IIF([Repeat Order], 1, 0)) / COUNTD([Order ID])` | Percentage, 1 dp |
| `Freight Share` | `SUM([Freight]) / SUM([GMV])` | Percentage, 1 dp |
| `Cancel Rate` | `SUM(IIF([Canceled], 1, 0)) / COUNTD([Order ID])` | Percentage, 1 dp |
| `GMV vs Previous Month` | `(SUM([GMV]) - LOOKUP(SUM([GMV]), -1)) / ABS(LOOKUP(SUM([GMV]), -1))` | Percentage, 1 dp *(table calculation, compute along Month)* |
| `On-time Target` | `0.95` | Percentage |

**Parameters:** right-click in the Data pane → *Create Parameter*.
- `Target On-time Rate`: float, current value 0.95. It's used as a reference line.

---

## 2. Worksheets

Name each sheet exactly as shown. **"Rows"** and **"Columns"** refer to the shelves at the top.

### Page 1 · Executive overview

| Sheet | How to build |
|---|---|
| **KPI · GMV** | Drag `GMV (BRL)` to *Text*. Mark type: Text. Font 28 bold. Add `Orders (count)` and `Average Order Value` to *Tooltip*. Repeat to make **KPI · Orders**, **KPI · AOV**, **KPI · Customers**, **KPI · On-time**, **KPI · Avg Review** |
| **GMV trend** | Columns: `MONTH(Month)` (continuous, green pill). Rows: `GMV (BRL)`. Mark: Area, colour blue `#2a78d6`, opacity 30%; then duplicate the measure as a line if wanted. Add annotation *"Nov 2017: Black Friday peak"* on Nov 2017 |
| **Orders trend** | Same as GMV trend with `Orders (count)`, Mark: Bar |
| **GMV by state (map)** | Double-click `Customer State`. Colour: `GMV (BRL)`, sequential blue. Tooltip: GMV, Orders, On-time Rate, Avg Review |
| **Top categories** | Rows: `Category` (from Order Items: `SUM([Price])` sorted descending; Top 10 filter by `SUM(Price)`). Mark: Bar, blue. Label: on |

### Page 2 · Delivery and operations

| Sheet | How to build |
|---|---|
| **On-time trend** | Columns: `MONTH(Month)`. Rows: `On-time Rate`. Mark: Line, blue. *Analytics pane →* Reference Line → Value: parameter `Target On-time Rate`, dashed grey, label "Target" |
| **Delivery days by state** | Rows: `Customer State` (sort by `Avg Delivery Days` desc). Columns: `Avg Delivery Days`, then drag `Avg Promised Days` onto the same axis (Measure Names/Values). Mark: Circle (size 8). Colours: actual = blue, promised = grey `#b5b4ad`. Add a Line mark on Measure Names via *Path* to make a dumbbell |
| **On-time by state (map)** | Map of `Customer State`. Colour: `On-time Rate`, diverging orange–blue centred on 0.93 (the overall rate), stepped 5 |
| **Late rate by region** | Rows: `Customer Region`. Columns: `Late Rate`. Mark: Bar, orange `#eb6834`, sorted descending, labels on |
| **Seller dispatch late** | Columns: `MONTH(Month)`. Rows: `SUM(IIF([Seller Dispatch Late],1,0)) / COUNT([Seller Dispatch Late])`. Mark: Line, orange |

### Page 3 · Customer experience

| Sheet | How to build |
|---|---|
| **Review by delivery outcome** *(key chart)* | Rows: `Delivery Outcome` (sort ascending: the names start 1–5). Columns: `Avg Review`. Mark: Bar. Colour: `Avg Review`, diverging red `#d03b3b` to green `#0ca30c` centred on 3, stepped. Labels on (2 dp). Title: *"Late deliveries are the main cause of low ratings"* |
| **Low review rate by delivery outcome** | Same rows, Columns: `Low Review Rate`, orange bars |
| **Review trend** | Columns: `MONTH(Month)`. Rows: `Avg Review`. Mark: Line. Reference line at 4.0 |
| **Low ratings by category** | Order Items source. Rows: `Category`. Columns: `AVG([Review Score])`. Filter: categories with `COUNTD([Order ID]) >= 300`. Sort ascending, show bottom 12 |
| **Retention cohorts** | Cohort Retention source. Columns: `Months Since` (dimension). Rows: `MONTH(Cohort Month)`. Colour: `AVG([Retention Rate])`, sequential blue. Filter: `Months Since` between 1 and 12. Mark: Square. Label: on (1 dp %) |

### Page 4 · Seller performance

| Sheet | How to build |
|---|---|
| **Seller status summary** | Seller Scorecard source. Rows: `Status`. Columns: `CNTD(Seller ID)` and `SUM(GMV)` side by side. Colour by Status: Performing well = `#0ca30c`, Watch = `#fab219`, At risk = `#d03b3b`, Too few orders = `#b5b4ad` |
| **Late rate vs rating** | Filter: `Orders >= 20`. Columns: `AVG(Late Rate)`. Rows: `AVG(Avg Review)`. Detail: `Seller ID`. Size: `SUM(GMV)`. Colour: Status (same colours). Reference lines: x = 0.15, y = 3.8, dashed (the thresholds behind the status) |
| **Seller scorecard table** | Rows: `Seller ID`, `State`, `Tier`, `Status`. Measure Values: Orders, GMV, Avg Review, Late Rate, Dispatch Late Rate, Cancel Rate. Filter: Orders >= 20. Sort by GMV desc. Format percentages |
| **GMV by seller tier** | Rows: `Tier`. Columns: `SUM(GMV)`, labels as % of total (*Quick table calculation → Percent of Total*) |

---

## 3. Dashboards

For each page: **Dashboard → New Dashboard**, Size **Fixed 1366 × 900**, background `#f4f3ef`.

**Common layout:**
1. Title text at the top: page name, plus one sentence on what the page answers.
2. A row of KPI sheets, Page 1 only.
3. A 2 × 2 grid of the main charts.
4. Filters on the right: `Month` (range of dates), `Customer Region`, `Category`.

| Dashboard | Charts | Headline (title text) |
|---|---|---|
| **1 · Executive overview** | 6 KPI tiles; GMV trend; Orders trend; GMV by state map; Top categories | *R$13.5M GMV from 99k orders: up 137% year on year, but down 12% in Jun–Aug 2018 vs Mar–May* |
| **2 · Delivery and operations** | On-time trend; On-time map; Delivery days by state; Late rate by region | *93% of orders arrive on time, but the Northeast waits nearly twice as long* |
| **3 · Customer experience** | Review by delivery outcome; Low review rate; Review trend; Retention cohorts | *Late deliveries cut the average rating from 4.3 to 1.7; only 3% of customers return* |
| **4 · Seller performance** | Status summary; Late rate vs rating scatter; Scorecard table; GMV by tier | *34 sellers are at risk; 688 sellers perform well and deliver 72% of GMV* |

**Interactivity (each dashboard):**
- Select a filter's drop-down → *Apply to Worksheets → All Using This Data Source*.
- **Dashboard → Actions → Add Action → Filter**: source = the map, run on *Select*, target = all sheets. Clicking a state then filters the page.
- Add tooltips in plain language. For example: *"<State>: <On-time Rate> on time, average <Avg Delivery Days> days"*.

**Story (optional):** *Story → New Story*, with one point per dashboard, so the four pages can be presented in sequence.

---

## 4. Publish and share

1. **File → Save to Tableau Public As…**, then name it *Marketplace Performance Dashboard*.
2. In your browser, open the workbook → **Edit Details**. Add the description from the README and a link to the GitHub repo.
3. Copy the share link. Add it to the README (*Live Tableau dashboard*), your CV and LinkedIn (Featured section).

**Check before sharing:**
- [ ] KPIs match the web version: GMV R$13.54M, 99,092 orders, AOV R$136.66, on-time 93.2%, average review 4.09
- [ ] Every filter applies to all sheets on its page
- [ ] Titles state the finding, not just the measure name
- [ ] Data source note in the footer: *"Source: Olist Brazilian E-Commerce Public Dataset (CC BY-NC-SA 4.0), Jan 2017 – Aug 2018"*
