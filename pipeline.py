"""
Student Data Pipeline
=====================
Big Data Engineering Lab — University of Baghdad
College of Artificial Intelligence, Dept. of Big Data

Run:  python pipeline.py
      → Processes data, saves outputs, opens dashboard in browser.
"""

import pandas as pd
import sqlite3
import os
import json
import webbrowser
import http.server
import threading

# ── paths ──────────────────────────────────────────
RAW_CSV    = "data/students_raw.csv"
DB_FILE    = "outputs/students.db"
CLEAN_CSV  = "outputs/students_clean.csv"
JSON_FILE  = "outputs/dashboard_data.json"
HTML_FILE  = "dashboard.html"
PORT       = 5500
os.makedirs("outputs", exist_ok=True)


# ══════════════════════════════════════════════════
# STEP 1 — EXTRACT
# ══════════════════════════════════════════════════
def extract():
    print("\n╔══════════════════════════════════════════╗")
    print("║  STEP 1 — EXTRACT                        ║")
    print("╚══════════════════════════════════════════╝")
    df = pd.read_csv(RAW_CSV)
    print(f"  ✔ Loaded       : {df.shape[0]} rows × {df.shape[1]} columns")
    print(f"  ✔ Columns      : {list(df.columns)}")
    print(f"  ✔ Dtypes       : {dict(df.dtypes.astype(str))}")
    return df


# ══════════════════════════════════════════════════
# STEP 2 — TRANSFORM
# ══════════════════════════════════════════════════
def transform(df):
    print("\n╔══════════════════════════════════════════╗")
    print("║  STEP 2 — TRANSFORM                      ║")
    print("╚══════════════════════════════════════════╝")

    raw_count = len(df)

    # Veracity — report missing
    missing = df.isnull().sum()
    print("  ✔ Missing values:")
    for col, cnt in missing.items():
        mark = "⚠" if cnt > 0 else "✓"
        print(f"       {mark}  {col}: {cnt}")

    # Drop rows missing name or grade
    df = df.dropna(subset=["name", "grade"])
    dropped_missing = raw_count - len(df)

    # Fill missing score with mean
    mean_score = round(df["score"].mean(), 1)
    df["score"] = df["score"].fillna(mean_score)

    # Remove duplicates
    before_dup = len(df)
    df = df.drop_duplicates()
    dropped_dup = before_dup - len(df)

    # Reset index, add id
    df = df.reset_index(drop=True)
    df.insert(0, "id", df.index + 1)
    df["score"] = df["score"].astype(float).round(1)

    # Feature engineering — Value
    grade_map = {"A": 4.0, "B": 3.0, "C": 2.0, "D": 1.0, "F": 0.0}
    df["gpa"]    = df["grade"].map(grade_map)
    df["status"] = df["score"].apply(lambda s: "Pass" if s >= 60 else "Fail")

    print(f"\n  ✔ Dropped (missing)    : {dropped_missing}")
    print(f"  ✔ Dropped (duplicates) : {dropped_dup}")
    print(f"  ✔ Clean dataset        : {len(df)} rows × {df.shape[1]} columns")

    return df, raw_count, dropped_missing + dropped_dup


# ══════════════════════════════════════════════════
# STEP 3 — LOAD: SQLite
# ══════════════════════════════════════════════════
def load_sqlite(df):
    print("\n╔══════════════════════════════════════════╗")
    print("║  STEP 3 — LOAD → SQLite                  ║")
    print("╚══════════════════════════════════════════╝")

    conn = sqlite3.connect(DB_FILE)
    cur  = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id      INTEGER PRIMARY KEY,
            name    TEXT NOT NULL,
            age     INTEGER,
            grade   TEXT,
            score   REAL,
            gpa     REAL,
            status  TEXT
        )""")
    cur.execute("DELETE FROM students")

    for _, r in df.iterrows():
        cur.execute(
            "INSERT INTO students VALUES (?,?,?,?,?,?,?)",
            (int(r.id), r["name"], int(r.age),
             r.grade, r.score, r.gpa, r.status)
        )
    conn.commit()
    print(f"  ✔ {len(df)} records saved → {DB_FILE}")

    # SQL queries
    print("\n  ── Avg score by grade ──────────────────")
    res = pd.read_sql_query(
        "SELECT grade, ROUND(AVG(score),1) avg, COUNT(*) n "
        "FROM students GROUP BY grade ORDER BY grade", conn)
    print(res.to_string(index=False))

    print("\n  ── Top 5 students ──────────────────────")
    top = pd.read_sql_query(
        "SELECT name, grade, score FROM students "
        "ORDER BY score DESC LIMIT 5", conn)
    print(top.to_string(index=False))
    conn.close()


# ══════════════════════════════════════════════════
# STEP 4 — EXPORT
# ══════════════════════════════════════════════════
def export(df):
    print("\n╔══════════════════════════════════════════╗")
    print("║  STEP 4 — EXPORT (Reverse ETL)           ║")
    print("╚══════════════════════════════════════════╝")
    df.to_csv(CLEAN_CSV, index=False)
    print(f"  ✔ Clean CSV saved → {CLEAN_CSV}  ({os.path.getsize(CLEAN_CSV):,} bytes)")


# ══════════════════════════════════════════════════
# STEP 5 — ANALYTICS + JSON for dashboard
# ══════════════════════════════════════════════════
def analytics(df, raw_count, dropped):
    print("\n╔══════════════════════════════════════════╗")
    print("║  STEP 5 — ANALYTICS                      ║")
    print("╚══════════════════════════════════════════╝")

    dist      = df["grade"].value_counts().sort_index()
    pass_cnt  = int((df["status"] == "Pass").sum())
    fail_cnt  = int((df["status"] == "Fail").sum())
    pass_rate = round(pass_cnt / len(df) * 100, 1)

    print("\n  ── Grade distribution ──────────────────")
    for g, c in dist.items():
        print(f"    {g}  {'█'*c}  ({c})")

    print(f"\n  ── Score stats ─────────────────────────")
    print(f"    Max  : {df['score'].max()}")
    print(f"    Min  : {df['score'].min()}")
    print(f"    Mean : {df['score'].mean():.1f}")
    print(f"    Std  : {df['score'].std():.1f}")
    print(f"\n  ── Pass/Fail ────────────────────────────")
    print(f"    Pass : {pass_cnt}   Fail : {fail_cnt}   Rate : {pass_rate}%")

    # age distribution buckets
    age_dist = df.groupby(
        pd.cut(df["age"], bins=[18,20,22,24,27],
               labels=["19-20","21-22","23-24","25-26"])
    ).size().to_dict()
    age_dist = {str(k): int(v) for k, v in age_dist.items()}

    # score histogram buckets
    score_hist = df.groupby(
        pd.cut(df["score"], bins=[0,39,54,69,84,100],
               labels=["0-39","40-54","55-69","70-84","85-100"])
    ).size().to_dict()
    score_hist = {str(k): int(v) for k, v in score_hist.items()}

    data = {
        "summary": {
            "raw_rows":   raw_count,
            "dropped":    dropped,
            "total":      len(df),
            "avg_score":  round(float(df["score"].mean()), 1),
            "max_score":  float(df["score"].max()),
            "min_score":  float(df["score"].min()),
            "avg_gpa":    round(float(df["gpa"].mean()), 2),
            "pass_count": pass_cnt,
            "fail_count": fail_cnt,
            "pass_rate":  pass_rate,
        },
        "grade_dist":      {g: int(c) for g, c in dist.items()},
        "avg_by_grade":    {
            g: round(float(df[df["grade"]==g]["score"].mean()), 1)
            for g in sorted(df["grade"].unique())
        },
        "age_dist":        age_dist,
        "score_histogram": score_hist,
        "students":        df.to_dict(orient="records"),
    }

    with open(JSON_FILE, "w") as f:
        json.dump(data, f, indent=2)
    print(f"\n  ✔ Dashboard data → {JSON_FILE}")
    return data


# ══════════════════════════════════════════════════
# OPEN DASHBOARD IN BROWSER
# ══════════════════════════════════════════════════
def open_dashboard():
    print("\n╔══════════════════════════════════════════╗")
    print("║  Opening dashboard in browser...         ║")
    print("╚══════════════════════════════════════════╝")

    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass   # silence server logs

    server = http.server.HTTPServer(("localhost", PORT), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    url = f"http://localhost:{PORT}/{HTML_FILE}"
    print(f"  ✔ Server started → {url}")
    webbrowser.open(url)
    print("  ✔ Dashboard opened in browser!")
    print("\n  Press Ctrl+C to stop the server.\n")

    try:
        while True:
            pass
    except KeyboardInterrupt:
        print("\n  Server stopped.")
        server.shutdown()


# ══════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════
if __name__ == "__main__":
    print("=" * 44)
    print("   STUDENT DATA PIPELINE")
    print("   Big Data Engineering — Univ. of Baghdad")
    print("=" * 44)

    raw_df              = extract()
    clean_df, raw_n, dr = transform(raw_df)
    load_sqlite(clean_df)
    export(clean_df)
    analytics(clean_df, raw_n, dr)

    print("\n" + "=" * 44)
    print("  Pipeline complete! Launching dashboard...")
    print("=" * 44)

    open_dashboard()
