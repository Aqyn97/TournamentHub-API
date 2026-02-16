from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List

app = FastAPI(title="TournamentHub API")

# =========================================================
# MODELS (declare first so OpenAPI works)
# =========================================================
class TeamCreate(BaseModel):
    name: str
    game: str

class Team(TeamCreate):
    id: int


class PlayerCreate(BaseModel):
    nickname: str
    email: str
    team_id: Optional[int] = None

class Player(PlayerCreate):
    id: int


class TournamentCreate(BaseModel):
    title: str
    game: str
    status: str  # planned / ongoing / finished

class Tournament(TournamentCreate):
    id: int


class TournamentTeam(BaseModel):
    id: int
    tournament_id: int
    team_id: int


# =========================================================
# STORAGE (in memory)
# =========================================================
teams: List[Team] = []
players: List[Player] = []
tournaments: List[Tournament] = []
tournament_teams: List[TournamentTeam] = []

next_team_id = 1
next_player_id = 1
next_tournament_id = 1
next_link_id = 1


# =========================================================
# HELPERS
# =========================================================
def find_team(team_id: int):
    for t in teams:
        if t.id == team_id:
            return t
    return None

def find_player(player_id: int):
    for p in players:
        if p.id == player_id:
            return p
    return None

def find_tournament(tournament_id: int):
    for tr in tournaments:
        if tr.id == tournament_id:
            return tr
    return None


# =========================================================
# ROOT (only one)
# =========================================================
@app.get("/")
def root():
    return {"message": "TournamentHub API is running"}


# =========================================================
# TEAMS CRUD
# =========================================================
@app.post("/teams", response_model=Team)
def create_team(payload: TeamCreate):
    global next_team_id
    new_team = Team(id=next_team_id, **payload.model_dump())
    teams.append(new_team)
    next_team_id += 1
    return new_team

@app.get("/teams", response_model=List[Team])
def get_teams():
    return teams

@app.get("/teams/{team_id}", response_model=Team)
def get_team(team_id: int):
    team = find_team(team_id)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    return team

@app.put("/teams/{team_id}", response_model=Team)
def update_team(team_id: int, payload: TeamCreate):
    for i, t in enumerate(teams):
        if t.id == team_id:
            updated = Team(id=team_id, **payload.model_dump())
            teams[i] = updated
            return updated
    raise HTTPException(status_code=404, detail="Team not found")

@app.delete("/teams/{team_id}")
def delete_team(team_id: int):
    team = find_team(team_id)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")

    teams.remove(team)

    for p in players:
        if p.team_id == team_id:
            p.team_id = None

    remove_links = [x for x in tournament_teams if x.team_id == team_id]
    for x in remove_links:
        tournament_teams.remove(x)

    return {"message": f"Team {team_id} deleted"}

@app.get("/teams/{team_id}/players", response_model=List[Player])
def get_team_players(team_id: int):
    team = find_team(team_id)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    return [p for p in players if p.team_id == team_id]


# =========================================================
# PLAYERS CRUD
# =========================================================
@app.post("/players", response_model=Player)
def create_player(payload: PlayerCreate):
    global next_player_id

    if payload.team_id is not None:
        if not find_team(payload.team_id):
            raise HTTPException(status_code=404, detail="Team not found")

    new_player = Player(id=next_player_id, **payload.model_dump())
    players.append(new_player)
    next_player_id += 1
    return new_player

@app.get("/players", response_model=List[Player])
def get_players():
    return players

@app.get("/players/{player_id}", response_model=Player)
def get_player(player_id: int):
    player = find_player(player_id)
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")
    return player

@app.put("/players/{player_id}", response_model=Player)
def update_player(player_id: int, payload: PlayerCreate):
    if payload.team_id is not None:
        if not find_team(payload.team_id):
            raise HTTPException(status_code=404, detail="Team not found")

    for i, p in enumerate(players):
        if p.id == player_id:
            updated = Player(id=player_id, **payload.model_dump())
            players[i] = updated
            return updated
    raise HTTPException(status_code=404, detail="Player not found")

@app.delete("/players/{player_id}")
def delete_player(player_id: int):
    player = find_player(player_id)
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")
    players.remove(player)
    return {"message": f"Player {player_id} deleted"}


# =========================================================
# TOURNAMENTS CRUD
# =========================================================
@app.post("/tournaments", response_model=Tournament)
def create_tournament(payload: TournamentCreate):
    global next_tournament_id
    new_tournament = Tournament(id=next_tournament_id, **payload.model_dump())
    tournaments.append(new_tournament)
    next_tournament_id += 1
    return new_tournament

@app.get("/tournaments", response_model=List[Tournament])
def get_tournaments():
    return tournaments

@app.get("/tournaments/{tournament_id}", response_model=Tournament)
def get_tournament(tournament_id: int):
    tr = find_tournament(tournament_id)
    if not tr:
        raise HTTPException(status_code=404, detail="Tournament not found")
    return tr

@app.put("/tournaments/{tournament_id}", response_model=Tournament)
def update_tournament(tournament_id: int, payload: TournamentCreate):
    for i, tr in enumerate(tournaments):
        if tr.id == tournament_id:
            updated = Tournament(id=tournament_id, **payload.model_dump())
            tournaments[i] = updated
            return updated
    raise HTTPException(status_code=404, detail="Tournament not found")

@app.delete("/tournaments/{tournament_id}")
def delete_tournament(tournament_id: int):
    tr = find_tournament(tournament_id)
    if not tr:
        raise HTTPException(status_code=404, detail="Tournament not found")

    tournaments.remove(tr)

    remove_links = [x for x in tournament_teams if x.tournament_id == tournament_id]
    for x in remove_links:
        tournament_teams.remove(x)

    return {"message": f"Tournament {tournament_id} deleted"}


# =========================================================
# RELATIONSHIP: Tournament <-> Team (Many-to-Many)
# =========================================================
@app.post("/tournaments/{tournament_id}/teams/{team_id}")
def add_team_to_tournament(tournament_id: int, team_id: int):
    global next_link_id

    tr = find_tournament(tournament_id)
    if not tr:
        raise HTTPException(status_code=404, detail="Tournament not found")

    team = find_team(team_id)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")

    if team.game != tr.game:
        raise HTTPException(status_code=400, detail="Team game must match tournament game")

    for link in tournament_teams:
        if link.tournament_id == tournament_id and link.team_id == team_id:
            raise HTTPException(status_code=400, detail="Team already added to this tournament")

    new_link = TournamentTeam(id=next_link_id, tournament_id=tournament_id, team_id=team_id)
    tournament_teams.append(new_link)
    next_link_id += 1
    return {"message": "Team added to tournament", "link": new_link}

@app.get("/tournaments/{tournament_id}/teams", response_model=List[Team])
def get_teams_in_tournament(tournament_id: int):
    if not find_tournament(tournament_id):
        raise HTTPException(status_code=404, detail="Tournament not found")

    team_ids = [x.team_id for x in tournament_teams if x.tournament_id == tournament_id]
    return [t for t in teams if t.id in team_ids]

@app.get("/teams/{team_id}/tournaments", response_model=List[Tournament])
def get_tournaments_for_team(team_id: int):
    if not find_team(team_id):
        raise HTTPException(status_code=404, detail="Team not found")

    tournament_ids = [x.tournament_id for x in tournament_teams if x.team_id == team_id]
    return [tr for tr in tournaments if tr.id in tournament_ids]

@app.delete("/tournaments/{tournament_id}/teams/{team_id}")
def remove_team_from_tournament(tournament_id: int, team_id: int):
    for link in tournament_teams:
        if link.tournament_id == tournament_id and link.team_id == team_id:
            tournament_teams.remove(link)
            return {"message": "Team removed from tournament"}
    raise HTTPException(status_code=404, detail="Link not found")