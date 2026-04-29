# Volleyball Stats Web App

# Render deployed link
https://sideline-analytics.onrender.com

## What This App Does

This project is a web app for recording and reviewing volleyball player stats
during a match. Coaches or team managers can:

- create and manage a player roster,
- start matches and sets,
- record live actions (kills, assists, digs, serves, passing, and blocks),
- undo the last action,
- end an active match when play is complete,
- review set-level and match-level summaries,
- review a Match Results view that lists completed matches only,
- export roster stats as CSV.

The app uses a Flask backend with a browser-based single-page frontend.

## Installation

1. Create and activate a virtual environment.
   - Windows PowerShell:
     - `python -m venv .venv`
     - `.venv\Scripts\Activate.ps1`
2. Install dependencies:
   - `pip install flask pytest`

## Run the App

Option 1 (module entry point):

- `python -m volleyball_app.app`

Option 2 (`flask run`):

- PowerShell:
  - `$env:FLASK_APP = "volleyball_app.app"`
  - `flask run`

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser.

## Run Tests

- `pytest tests/`

## Match Flow

1. Add players to the roster.
2. Start a new match.
3. Start sets and record stats during play.
4. Use **End Match** to mark the current match as finished.
5. Open the **Match Results** tab to view finished matches only.

## Project Structure

- `volleyball_app/app.py`
  - Flask app factory and API route definitions.
  - Route-level input handling and JSON error responses.
- `volleyball_app/models.py`
  - Dataclasses for `Player`, `Game`/`MatchStats`, `PlayerSetStats`, and
    `StatLine`.
- `volleyball_app/player_manager.py`
  - Roster operations, player lookup, duplicate checks, and persistence flow.
- `volleyball_app/game_manager.py`
  - Score update logic for player points.
- `volleyball_app/stats_engine.py`
  - Match lifecycle, stat aggregation, per-set/total calculations, undo history,
    and summary payload generation.
- `volleyball_app/storage.py`
  - Context-managed JSON storage through `StorageManager`.
- `volleyball_app/validators.py`
  - Validation decorators and stat update validation utilities.
- `volleyball_app/exceptions.py`
  - Custom exception definitions and error code constants.
- `volleyball_app/templates/index.html`
  - Main app HTML shell. Data interactions are handled through fetch calls.
- `volleyball_app/static/js/app.js`
  - Frontend app state and API-driven UI behavior.
- `volleyball_app/static/css/app.css`
  - Styling and responsive layout rules.
- `tests/`
  - Unit and API tests for models, validation, engine logic, persistence, and
    routes.

## Design Decisions

- **Why Flask**
  - Lightweight framework that keeps routes explicit and easy to test.
  - Good fit for an API + simple server-rendered shell architecture.
- **Why JSON storage**
  - Human-readable and portable for a class project.
  - No external database setup needed.
  - Easy to inspect and persist between restarts.
- **Why dataclasses**
  - Clear domain modeling for players, sets, and stat lines.
  - Built-in representation support and type-friendly structure.
  - Less boilerplate for data-centric objects.

## API Highlights

- `GET /api/players`
- `POST /api/players`
- `GET /api/players/<name>`
- `PATCH /api/players/<name>/score`
- `GET /api/stats`
- `POST /api/match/start`
- `POST /api/match/<match_id>/set/start`
- `POST /api/match/<match_id>/stat`
- `POST /api/match/<match_id>/end`
- `DELETE /api/match/<match_id>/stat/last`
- `GET /api/match/results`
- `GET /api/match/<match_id>/history`
- `GET /api/match/<match_id>/live`
- `GET /api/match/<match_id>/set/<set_number>`
- `GET /api/match/<match_id>/totals`
- `GET /api/match/<match_id>/roster`
- `GET /api/match/<match_id>/efficiency`
- `GET /api/match/<match_id>/summary`
