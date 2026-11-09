#!/usr/bin/env bash
# Full rebuild: download data -> dbt warehouse + tests -> Tableau extracts -> web dashboard + dbt docs.
set -euo pipefail
cd "$(dirname "$0")"
python scripts/download_data.py
(cd dbt && dbt build --profiles-dir . && dbt docs generate --profiles-dir . --static && cp target/static_index.html ../docs/dbt-docs.html)
python scripts/export_tableau.py "$@"
python scripts/build_dashboard.py
echo "Done. Dashboard: docs/index.html · Tableau files: tableau/ · dbt docs: docs/dbt-docs.html"
