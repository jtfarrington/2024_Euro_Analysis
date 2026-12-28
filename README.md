# England pre-match report: UEFA Euro 2024

A 10-page opposition report on England, made with StatsBomb's free open data.

- **The report:** `outputs/england_pre_match_report.pdf`
- **What the code builds:** `outputs/report_visuals.docx`, a Word document with every chart and table of the report. The written lines and page design of the PDF are not in the code.

## Build it

Needs Python 3.12 or newer and an internet connection. No StatsBomb login needed.

**1. Get the code and install the packages**

```bash
git clone https://github.com/jtfarrington/2024_Euro_Analysis.git
cd 2024_Euro_Analysis
python -m venv .venv
source .venv/Scripts/activate      # Windows, Git Bash. Mac or Linux: source .venv/bin/activate
pip install -r requirements.txt
```

**2. Run the scripts in this order**

```bash
python src/get_data.py
python src/clean_data.py
python src/build_numbers.py
python src/build_360.py
python src/build_charts.py
python src/build_report.py
```

The download takes about a minute, the rest under a minute.

| Script | What it does |
|---|---|
| `get_data.py` | Downloads all 51 matches |
| `clean_data.py` | Removes shootouts, splits locations into x and y, adds the opponent and the scoreline |
| `build_numbers.py` | Counts the events into the numbers of the report, such as passes per possession |
| `build_360.py` | The same for the 360 data: block height, line-breaking passes and the back line before goals conceded |
| `build_charts.py` | Draws the charts |
| `build_report.py` | Puts the charts and tables in the Word document |

`outputs/report_numbers.csv` lists the numbers behind the tables and the written lines of the PDF. `notebooks/01_eda.ipynb` is the first look at the data and is not needed for the build.
