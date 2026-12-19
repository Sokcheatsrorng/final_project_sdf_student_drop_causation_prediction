# Student Dropout Risk Analysis

This capstone project explores why students consider dropping out of their major. It uses an original survey with 375 responses and Python for data cleaning and analysis.

## Project layout

- `data/raw/` contains the original survey workbook, which is kept unchanged.
- `data/cleaned/` contains the cleaned survey, cleaning audit, quality metrics, and model outputs.
- `data/sdf_dropout.db` is the SQLite database with normalized and star schemas.
- `notebooks/` contains the cleaning, exploratory analysis, regression, and machine learning notebooks.
- `sql/` contains the database schemas, window function queries, and database build script.
- `excel/` contains the project workbook and its build script.
- `powerbi/` contains the star schema exports, measures, and Power BI setup notes.
- `docs/` contains project findings, query results, and figures.

## Run the project

Install the dependencies:

```bash
pip install -r requirements.txt
```

Run the notebooks in order, starting with `01_data_cleaning.ipynb`, followed by the analysis and modeling notebooks. Then build the database and workbook:

```bash
python sql/build_database.py
python excel/build_workbook.py
```

## Remaining manual work

- Build and publish the Power BI `.pbix` file using `powerbi/POWER_BI_STEPS.md`.
- Fill in the code meanings in the workbook's `8_Data_Dictionary` tab.
- Push the project folder to GitHub.
