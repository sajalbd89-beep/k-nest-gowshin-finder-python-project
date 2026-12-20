# K-Nest Goshiwon Finder

A small Flask + SQLite web site that helps international students in Seoul compare goshiwons (Housing Score, lease-risk check, 6-month runway, KRW/BDT/USD converter).
Konkuk University - Basic Programming Using Python term project. Student: MD Rashedul Islam Sazal (202616321). All data is fictional.

## Runtime
- Python 3.11+
- Flask 3.x (only external package)
- SQLite 3 (Python standard library). The project guide's example mentions PostgreSQL 16; this project uses SQLite like the Week 15 sample (see `docs/sazal_report.pdf`, chapters 1 and 5).

## Run (copy and paste)
```bash
git clone https://github.com/sajalbd89-beep/k-nest-gowshin-finder-python-project.git
cd k-nest-gowshin-finder-python-project/src
python3 -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
flask --app app run --port 5000
```
Open http://127.0.0.1:5000

The database is created automatically on first start: `sql/schema.sql` (tables, constraints, indexes), then `sql/seed.sql` (fictional rooms and sample rates). To do it by hand: `sqlite3 knest.db < ../sql/schema.sql && sqlite3 knest.db < ../sql/seed.sql`.

Settings (optional): copy `.env.example`; the only setting is `KNEST_DB` (database file path). No password or key is needed.

## Tests
```bash
cd src && python3 -m unittest      # 44 tests
```

## The 4 demo situations
Each prints its result to the screen so it can be checked, and runs on a throw-away database. Your own data is not touched.
```bash
cd src
python3 demo.py normal       # 1. normal run: search, add a room
python3 demo.py concurrent   # 2. 20 parallel inserts + two users changing rates
python3 demo.py invalid      # 3. bad input -> HTTP 400/404, nothing saved
python3 demo.py rollback     # 4. Ctrl+C inside a transaction -> rollback
```
Saved sample output is in `docs/evidence/`.

## Structure
```
README.md   docs/ (scenario, ERD, spec.xlsx, report .tex/.pdf)   sql/ (schema, seed)
src/ (app.py, logic.py, storage.py, templates, static, tests, demo.py)   slides/
```

## Demo video
https://youtu.be/kPq-UCiem7g

(A copy of the video file is also in `demo/knest-demo.mp4`.)
