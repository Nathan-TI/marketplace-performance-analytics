"""Download the public Olist Brazilian e-commerce dataset (9 tables, ~1.5M rows) into data/raw/.

Source: Olist, "Brazilian E-Commerce Public Dataset by Olist", published by Olist on GitHub
(github.com/olist/work-at-olist-data) and Kaggle. Licence: CC BY-NC-SA 4.0.
Real, anonymised orders from 2016-2018 across Brazilian marketplaces.

    python scripts/download_data.py
"""
from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

BASE = "https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets/"
FILES = [
    "olist_customers_dataset.csv", "olist_geolocation_dataset.csv", "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv", "olist_order_reviews_dataset.csv", "olist_orders_dataset.csv",
    "olist_products_dataset.csv", "olist_sellers_dataset.csv", "product_category_name_translation.csv",
]


def main(dest: str = "data/raw") -> None:
    out = Path(dest)
    out.mkdir(parents=True, exist_ok=True)
    for f in FILES:
        target = out / f
        if target.exists() and target.stat().st_size > 0:
            print(f"already present  {f}")
            continue
        print(f"downloading      {f}", flush=True)
        urllib.request.urlretrieve(BASE + f, target)
    print(f"done: {len(FILES)} files in {out}/")


if __name__ == "__main__":
    main(*sys.argv[1:])
