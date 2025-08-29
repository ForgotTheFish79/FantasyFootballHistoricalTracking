from espn_api.football import League


def find_league_ids(start_id: int, end_id: int, year: int): # returns valid iDs from a range of ids
    found = []
    for league_id in range(start_id, end_id + 1):
        try:
            league = League(league_id=league_id, year=year)
            print(f" Found league {league_id}: {league.settings.team_count} teams")
            found.append(league_id)

        except Exception as e:
            #print(league_id,"is invalid")
            pass

    return found
# 39(10 from 12 to 10 in 2021),109(10), 164 (10), 173(12), 200(12) ,203(10), 207(12), 209(14),308: 10, 349: 10,401: 12,402: 14,406: 12

#found_ids = find_league_ids(275, 100000, 2025)
def earliest_year(league_id: int, current_year: int = 2025):# find the earliest year that the league has a record for

    earliest = None
    for year in range(current_year, 1999, -1):  # fantasy football started around 2000s
        try:
            league = League(league_id=league_id, year=year)
            print(f" Found {league_id} in {year} ({league.settings.team_count} teams)")
            earliest = year

        except Exception as e:
            print(f" Cannot find {year}: {e}")
            break
    return earliest

earliest_year(406)