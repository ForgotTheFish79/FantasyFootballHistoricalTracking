from flask import Flask, render_template, request, jsonify, redirect, url_for, make_response
from espn_api.football import League
from dataclasses import dataclass, field

from numpy import sort

N_TEAMS = 12
#import matplotlib

currentYear = 2025
seen_ids = set()


@dataclass
class Record:
    def __init__(self):
        self.wins = 0
        self.losses = 0
        self.ties = 0

    def get_wins(self) -> int:
        return self.wins

    def get_losses(self) -> int:
        return self.losses

    def get_ties(self) -> int:
        return self.ties

    def add_wins(self):
        self.wins += 1

    def add_losses(self):
        self.losses += 1

    def add_ties(self):
        self.ties += 1

    def __repr__(self):
        return self.__str__()

    def __str__(self):
        return f"W:{self.wins} L:{self.losses} T:{self.ties}"


@dataclass
class Franchise:
    id: int  # franchise ID 1:12, tho espn shows a pereson to be 14, then it will change to 14
    logo_url: str
    slot: int = -1  #slot in the hashmap, used for head to head score tracking

    #
    #if 7 for example leaves, 14 replaces 7 as the ID
    wins: int = 0  #ALL wins ever
    losses: int = 0  # ALL Losses ever
    ties: int = 0  #ALL ties ever
    owners: list[str] = field(default_factory=list)  #list of owners : Example: ["Nolan","Patrick"] or ["Chris"]

    def get_owners(self):
        return self.owners

    def add_owner(self, name):
        self.owners.append(name)

    def get_wins(self) -> int:
        return self.wins

    def get_losses(self) -> int:
        return self.losses

    def get_ties(self) -> int:
        return self.ties

    def get_franchise_id(self) -> int:
        return self.id

    def stableID(self, x: int):
        self.slot = x

    def headsUP(self, opponent) -> Record:  # opponent is a Franchise
        if opponent.slot == self.slot:
            raise ValueError("A franchise cannot play itself.")
        return records[self.slot][opponent.slot]

    def __str__(self) -> str:  #to string, returns current owner
        if not self.owners:
            return f"Franchise {self.id}"  # should never happen, if it comes a number, it is an error
        # Use currOwnerPosInList to choose the current owner
        idx = len(self.owners) - 1
        return self.owners[idx] + "'s team"


franchises = list()
years = list()  # store all league information here before start up so it never repeats
team_to_slot = {}


# TODO: get win/loss for each franchise against another franchise
#for game in week1:
#   print(game.home_team,":" ,game.home_score , " to " ,game.away_team,":",game.away_score)
#print(game.matchup_type)


def update_owners(franchises: list[Franchise], year: int) -> None:
    base_year = years[0].year  # derive from data, not global
    league = years[year - base_year]
    #league = years[year - startYear]
    teams = league.teams
    for franchise in franchises:
        updated = False
        #update each franchise if needed
        for team in teams:
            name = team.owners[0]['firstName'] + " " + team.owners[0]['lastName']

            if franchise.id == team.team_id:
                #found owner
                if franchise.owners[len(franchise.owners) - 1] != name:
                    franchise.add_owner(name)
                    updated = True
                else:  # owner stayed the same, no change
                    updated = True
                if franchise.logo_url != team.logo_url:
                    franchise.logo_url = team.logo_url
        if updated == False:  #team has been replaced, new ID
            for team in teams:
                if (not seen_ids.__contains__(team.team_id)):
                    slot = team_to_slot.pop(franchise.id, None)
                    if slot is None:
                        # if we somehow lost the mapping, fall back to franchise.slot
                        slot = franchise.slot
                    team_to_slot[team.team_id] = slot

                    seen_ids.discard(franchise.id)
                    seen_ids.add(team.team_id)
                    franchise.id = team.team_id
                    franchise.logo_url = team.logo_url
                    name = team.owners[0]['firstName'] + " " + team.owners[0]['lastName']
                    franchise.add_owner(name)

        for team in teams:
            if franchise.id == team.team_id:
                franchise.wins += team.wins
                franchise.losses += team.losses
                franchise.ties += team.ties


#NO CODE ABOVE THIS POINT THAT IS NOT IN THE FRANCHISE CLASS OR OTHER CLASSES---------------------------------------------
#league23 = League(league_id=878274844, year=2023)
def franchise_by_winrate(franchises: list[Franchise]):
    def winrate(franchise):
        total = franchise.wins + franchise.losses + franchise.ties
        return (franchise.wins + 0.5 * franchise.ties) / total if total > 0 else 0

    sorted_list = sorted(franchises, key=winrate, reverse=True)
    for f in sorted_list:
        print(f, f.wins, f.losses, f.ties)


def initialize(leagueID: int, start: int, end: int):
    startYear = start
    for i in range(startYear, end + 1):
        currLeague = League(league_id=leagueID, year=i)
        years.append(currLeague)
    #start year to end year
    #League(league_id=878274844, year=2023)

    teamsFirst = years[0].teams

    # NEW: dynamic matrix sizing
    global N_TEAMS, records
    N_TEAMS = len(teamsFirst)
    records = [[Record() for _ in range(N_TEAMS)] for _ in range(N_TEAMS)]

    stableID = 0
    for team in teamsFirst:  #iniate franchisesdef update_owners(franchises: list[Franchise], year: int) -> None:

        #print(team.team_name, team.owners[0]['firstName'], team.owners[0]['lastName'], "TEAM ID: ", team.team_id)
        curr_franchise = Franchise(team.team_id, team.logo_url)
        seen_ids.add(team.team_id)
        name = team.owners[0]['firstName'] + " " + team.owners[0]['lastName']
        curr_franchise.add_owner(name)
        curr_franchise.stableID(stableID)
        stableID += 1
        franchises.append(curr_franchise)
    for franchise in franchises:
        for team in teamsFirst:
            if franchise.id == team.team_id:
                franchise.wins += team.wins
                franchise.losses += team.losses
                franchise.ties += team.ties
    for slot, franchise in enumerate(franchises):
        team_to_slot[franchise.id] = slot
    #TODO add Head to head
    for team in teamsFirst:
        me = team_to_slot.get(team.team_id)
        if me is None:
            continue

        for opponent, outcome in zip(team.schedule, team.outcomes):
            # skip byes/unplayed/unknown
            if opponent is None or outcome not in ("W", "L", "T"):
                continue

            you = team_to_slot.get(opponent.team_id)
            if you is None or you == me:  #can't update if no sides
                continue

            # update ONLY one row to prevent double counting
            cell = records[me][you]
            if outcome == "W":
                cell.wins += 1
            elif outcome == "L":
                cell.losses += 1
            else:  # "T"
                cell.ties += 1

    for i in range(startYear + 1, end + 1):
        update_owners(franchises, i)
        teamsCurr = years[i - startYear].teams
        for team in teamsCurr:
            me = team_to_slot.get(team.team_id)
            if me is None:
                continue

            for opponent, outcome in zip(team.schedule, team.outcomes):
                # skip byes/unplayed/unknown
                if opponent is None or outcome not in ("W", "L", "T"):
                    continue

                you = team_to_slot.get(opponent.team_id)
                if you is None or you == me:  #can't update if no sides
                    continue

                # update ONLY one row to prevent double counting
                cell = records[me][you]
                if outcome == "W":
                    cell.wins += 1
                elif outcome == "L":
                    cell.losses += 1
                else:  # "T"
                    cell.ties += 1


#878274844
#initialize(leagueID=16016, start=2023,end=2025)
#years[0].box_scores(1)[0].home_team.team_id (this is how to access team id from  a boxscore)
app = Flask(__name__)
app.jinja_env.globals.update(enumerate=enumerate)
_initialized = False
_current_league_id = None
_start_year = None
_current_year = 2025


def reset_state():
    #resets teh data so we can reinitialize a differnt league
    global franchises, years, team_to_slot, seen_ids, records, N_TEAMS
    franchises = []
    years = []
    team_to_slot = {}
    seen_ids = set()
    records = []
    N_TEAMS = 0


def run_initialize(league_id: int, start_year: int, end_year: int):
    #use reset state to initialize in a new league to display
    reset_state()
    initialize(leagueID=league_id, start=start_year, end=end_year)


def is_true(x: str | None) -> bool:
    return (x or '').lower() in ('1', 'true', 'yes', 'y')


@app.route('/init', methods=['GET', 'POST'])
def init_page():
    global _initialized, _current_league_id, _start_year

    if request.method == 'POST':
        # Reinitalizing
        league_id = (request.form.get('league_id') or '').strip()
        start_year = (request.form.get('start_year') or '').strip()
        if not league_id.isdigit() or not start_year.isdigit():
            return render_template('init.html', error="Please enter numeric League ID and Start Year.", force=True)

        league_id = int(league_id);
        start_year = int(start_year)
        try:
            run_initialize(league_id, start_year, _current_year) #try to initialize the league
            _current_league_id = league_id
            _start_year = start_year
            _initialized = True
        except Exception as e:
            return render_template('init.html', error=f"Failed to initialize: {e}", force=True)

        resp = make_response(redirect(url_for('home'), code=303))
        resp.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0' # don't cachce the initialzie page
        resp.headers['Pragma'] = 'no-cache'
        return resp

    # else GET
    force = is_true(request.args.get('force'))
    if _initialized and not force:
        return redirect(url_for('home'))
    resp = make_response(render_template('init.html', force=force))#force controls whether the page is reinit or bounce back to home
    resp.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    resp.headers['Pragma'] = 'no-cache'#again don't cache
    return resp


def require_initialized(): #force initializtaion as it is neede for the rest of the website to work
    if not _initialized:
        return redirect(url_for('init_page'))


@app.route("/")
def home():
    guard = require_initialized() #use guard pattern
    if guard: return guard
    return render_template("index.html")


@app.route("/lookup", methods=["POST"])
def lookup():
    guard = require_initialized()
    if guard: return guard
    data = request.get_json(silent=True) or {}
    team_id = data.get("team_id")
    if team_id is None:
        return jsonify(error="Missing team id"), 400
    try:
        team_id = int(team_id)
    except ValueError:
        return jsonify(error="team id must be integer"), 400
    f = next((x for x in franchises if x.id == team_id), None) #find the franchise with the team ID we have
    if f is None:
        return jsonify(error=f"No franchise with team ID:{team_id} found."), 404 #can't find it
    latest_league = years[-1] if years else None #find the latest year
    team_name = str(f) if f.owners else f"Franchise {f.id}"
    logo_url = None # set up defaul values
    season_wins = season_losses = season_ties = None
    points_for = points_against = standing = None
    latest_year = getattr(latest_league, "year", None) if latest_league else None

    t = None # TEAM object
    if latest_league:
        # try to match by current team_id
        t = next((t for t in latest_league.teams if getattr(t, "team_id", None) == f.id), None)
        # if the Id is not found, team may have changed id
        if not t and f.owners: #match owners
            curr_owner = f.owners[-1]
            for cand in latest_league.teams:
                o = cand.owners[0] if cand.owners else {}
                cand_owner = f'{o.get("firstName", "")} {o.get("lastName", "")}'.strip()
                if cand_owner and cand_owner == curr_owner:
                    t = cand
                    break

    if t: #if the team is found, set hte information to the found team's infos
        team_name = getattr(t, "team_name", team_name) or team_name
        logo_url = getattr(t, "logo_url", None)
        season_wins = getattr(t, "wins", None)
        season_losses = getattr(t, "losses", None)
        season_ties = getattr(t, "ties", None)
        points_for = getattr(t, "points_for", None)
        points_against = getattr(t, "points_against", None)
        standing = getattr(t, "standing", None)


    total_games = f.wins + f.losses + f.ties
    win_pct = (f.wins + 0.5 * f.ties) / total_games if total_games > 0 else None
    end_year = latest_year
    base_year = years[0].year if years else None
    return jsonify(
        #three objects
        franchise={
            "franchise_id": f.id,
            "current_owner": (f.owners[-1] if f.owners else "Unknown"),
            "owners_history": f.owners or [],
            "total_wins": f.wins,
            "total_losses": f.losses,
            "total_ties": f.ties,
            "total_games": total_games,
            "win_pct": round(win_pct, 3) if win_pct is not None else None,
            "seasons_covered": {"start": base_year, "end": end_year},
        },
        team_visual={
            "display_name": team_name or f"Franchise {f.id}",
            "logo_url": logo_url
        },
        latest_season={
            "wins": season_wins,
            "losses": season_losses,
            "ties": season_ties,
            "points_for": points_for,
            "points_against": points_against,
            "standing": standing,
            "year": latest_year
        }
    )


@app.route("/h2h", methods=["POST"])
def h2h():
    guard = require_initialized()
    if guard: return guard
    data = request.get_json(silent=True) or {}
    a = data.get("team_id_a")
    b = data.get("team_id_b")

    if a is None or b is None:
        return jsonify(error="Missing team_id_a or team_id_b"), 400
    try:
        a = int(a)
        b = int(b)
    except ValueError:
        return jsonify(error="IDs must be integers"), 400
    if a == b:
        return jsonify(error="Choose two different teams"), 400

    fA = next((f for f in franchises if f.id == a), None)
    fB = next((f for f in franchises if f.id == b), None)
    if fA is None or fB is None:
        return jsonify(error="One or both team IDs not found"), 404

    slotA = team_to_slot.get(fA.id)
    slotB = team_to_slot.get(fB.id)
    if slotA is None or slotB is None:
        return jsonify(error="Slot mapping missing"), 500

    cell = records[slotA][slotB] #A vs B H2H
    meetings = cell.wins + cell.losses + cell.ties
    a_vs_b_win_pct = (cell.wins + 0.5 * cell.ties) / meetings if meetings > 0 else None

    latest_league = years[-1] if years else None
    nameA, nameB = str(fA), str(fB)
    logoA = logoB = None
    if latest_league:
        tA = next((t for t in latest_league.teams if t.team_id == fA.id), None)
        tB = next((t for t in latest_league.teams if t.team_id == fB.id), None)
        if tA:
            nameA = getattr(tA, "team_name", nameA);
            logoA = getattr(tA, "logo_url", None)
        if tB:
            nameB = getattr(tB, "team_name", nameB);
            logoB = getattr(tB, "logo_url", None)

    return jsonify(
        team_a={
            "id": fA.id,
            "slot": fA.slot,
            "name": nameA,
            "logo_url": logoA
        },
        team_b={
            "id": fB.id,
            "slot": fB.slot,
            "name": nameB,
            "logo_url": logoB
        },
        h2h={
            "wins": cell.wins,
            "losses": cell.losses,
            "ties": cell.ties,
            "meetings": meetings,
            "a_vs_b_win_pct": round(a_vs_b_win_pct, 3) if a_vs_b_win_pct is not None else None
        }
    )


@app.route("/teams", methods=["GET"]) #backend for the banner
def teams():
    guard = require_initialized()
    if guard: return guard

    latest_league = years[-1] if years else None
    if not latest_league:
        return jsonify(teams=[])

    data = []
    for t in latest_league.teams:
        data.append({
            "id": t.team_id,
            "name": getattr(t, "team_name", f"Team {t.team_id}"),
            "logo_url": getattr(t, "logo_url", None),
        })


    data.sort(key=lambda x: (x["name"] or "", x["id"])) #sort by name because most people don't know their ID immediately, the
    #banner is where they find out
    return jsonify(teams=data)


@app.route('/switch', methods=['GET', 'POST'])
def switch_page():
    if request.method == 'POST':

        return redirect(url_for('init_page', force=1), code=303)
    return render_template('switch.html')#force a switch


@app.route("/grid")
def grid():
    guard = require_initialized()
    if guard: return guard


    teams = sorted(franchises, key=lambda f: f.slot) # sort by slots
    latest = years[-1] if years else None


    labels = []
    for f in teams:
        name = str(f)
        logo = None
        if latest:
            t = next((t for t in latest.teams if getattr(t, "team_id", None) == f.id), None)
            if t:
                name = getattr(t, "team_name", name) or name
                logo = getattr(t, "logo_url", None)
        labels.append({
            "slot": f.slot,
            "id": f.id,
            "name": name,
            "logo": logo
        })


    matrix = [] #matrix of teams and their H2H records
    for i, _ in enumerate(teams):
        row = []
        for j, _ in enumerate(teams):
            if i == j:
                row.append({"w": 0, "l": 0, "t": 0, "meet": 0, "pct": None, "self": True})
            else:
                cell = records[i][j]
                meet = cell.wins + cell.losses + cell.ties
                pct = (cell.wins + 0.5 * cell.ties) / meet if meet > 0 else None
                row.append({
                    "w": cell.wins, "l": cell.losses, "t": cell.ties,
                    "meet": meet, "pct": pct, "self": False
                })
        matrix.append(row)

    return render_template("h2h_grid.html", labels=labels, matrix=matrix)


if __name__ == "__main__":
    app.run(debug=True)
