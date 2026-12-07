# Sahulat Data Pack Insights

Interactive Streamlit dashboard for the Sahulat bookings, customers, and payments data described in `Sahulat_Data_Pack.ipynb`.

## Run locally

The project-local `.venv` is set up with Python 3.14 and access to the installed Streamlit, pandas, and Plotly packages. From this folder, run:

```powershell
& ".\.venv\Scripts\python.exe" -m streamlit run app.py --server.address=127.0.0.1 --server.port=8765
```

To activate it in PowerShell, run `& .\.venv\Scripts\Activate.ps1`. For another machine, install Python 3.10 or newer, create a virtual environment, and install the dependencies with `python -m pip install -r requirements.txt`. If the `py` launcher does not detect Python, use the full path to that machine's `python.exe`.

The dashboard looks for these files in a `data/` subfolder (or the project root):

- `bookings_messy.csv`
- `customers_messy.csv`
- `payments_messy.csv`

The original messy CSVs are available in the project's `data/` folder, so the dashboard loads the full records automatically. You can replace them or load another dataset by uploading all three CSVs in the app sidebar. If any file is unavailable, the app opens in an interactive snapshot mode built from figures saved in the notebook; date filtering, individual rows, and payment amount totals require all three full files.

## Dashboard sections

- **Overview:** filtered booking KPIs, outcome mix, activity over time, area demand, channels, and recorded payment totals.
- **Bookings:** completion rates by channel, quoted price distributions, filtered rows, and CSV export.
- **Customers:** language preferences, customer areas, and signup trend. Personal contact columns are omitted.
- **Payments:** recorded methods and amounts, time trend, and fraud flags.
- **Data quality:** missing values, row counts, duplicate checks, and cleaning notes.

The app standardizes common area and status variants and drops duplicate record IDs for analysis. Missing prices and payment amounts remain missing. Payment-table amounts are labeled as recorded amounts; they should not be treated as audited revenue or proof of settlement.
