# Student Data Pipeline

Big Data Engineering Lab Project — University of Baghdad  
College of Artificial Intelligence, Department of Big Data

## How to run

```
pip install pandas
python pipeline.py
```

The dashboard opens automatically in your browser.

## Project structure

```
project/
├── data/
│   └── students_raw.csv       # raw input (200 students, with dirty data)
├── outputs/                   # generated after running
│   ├── students.db            # SQLite database
│   ├── students_clean.csv     # cleaned export
│   └── dashboard_data.json    # data for dashboard
├── dashboard.html             # web dashboard
├── pipeline.py                # ETL pipeline
├── requirements.txt
└── README.md
```

## What the pipeline does

| Step | Description |
|---|---|
| Extract | Reads raw CSV, reports shape and dtypes |
| Transform | Drops missing rows, fills scores, removes duplicates, adds GPA + status |
| Load | Saves to SQLite, runs SQL queries |
| Export | Writes clean CSV |
| Analytics | Computes stats, saves JSON for dashboard |

## Topics covered

5 Vs of Big Data · Pandas · ETL · SQLite · Feature Engineering · Data Quality
