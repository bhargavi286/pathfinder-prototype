# PathFinder AI — Personalized Learning Path Recommender

AI-powered learning roadmap generator: takes a natural-language career goal,
matches it against a course catalog (TF-IDF cosine similarity), resolves
prerequisites with a DAG topological sort, and presents a milestone-based
dashboard with an in-app chat assistant.

## What's included

- `backend/app.py` — Flask API (`/api/profile`, `/api/chat`, `/api/courses`)
- `backend/recommender.py` — TF-IDF/embedding-based course recommender + DAG prereq resolver
- `backend/build_db.py` — builds `courses_db.json` from a Coursera-style `train.csv`
- `backend/courses_db.json` — a small sample catalog (15 courses) so the app runs out of the box
- `frontend/index.html`, `style.css`, `app.js` — glassmorphic dashboard + chat UI

> Note: `courses_db.json` here is a small hand-written sample, not the full
> catalog generated from your original `train.csv`. Run `build_db.py` with
> your dataset to regenerate the full ~80-course database.

## Manual setup (cross-platform)

```bash
cd backend
pip install -r requirements.txt

# Optional: regenerate the full course database from your dataset
# (only needed if you have train.csv with 'Course' and 'Reviews' columns)
TRAIN_CSV_PATH=/path/to/train.csv python build_db.py

python app.py
```

In a second terminal:

```bash
cd frontend
python -m http.server 8000
```

Then open: http://localhost:8000/index.html

## Notes

- The frontend expects the backend at `http://localhost:5000` (see `API_URL`
  in `app.js`) — update it if you deploy the backend elsewhere.
- If `sentence-transformers` isn't installed, the recommender automatically
  falls back to scikit-learn's TF-IDF vectorizer (no code changes needed).
