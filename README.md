# TournamentHub API (Assignment 2)

## How to run
1. Create and activate venv
2. Install requirements:
   pip install -r requirements.txt

3. Run server:
   uvicorn main:app --reload

## Open Swagger
http://127.0.0.1:8000/docs

## Entities
- Team
- Player
- Tournament
- TournamentTeam (relationship: many-to-many between Tournament and Team)