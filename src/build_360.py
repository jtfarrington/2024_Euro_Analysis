# Step 4: work out the numbers that use the 360 data: block height, line-breaking passes
# and the back line before the goals England conceded.
# 360 data = where the players in camera view stood at the moment of an event.
# Saves data/tables/: blocks, block_regains, line_breaking, goals_conceded and facts_360 (the single numbers, by name).
#
# Low, mid and high block are not in the StatsBomb data. Definition used here:
#     back line = average distance to the own goal of the 4 deepest outfield players in view
#     low  = less than 36 yards from the own goal
#     mid  = 36 to 45 yards
#     high = more than 45 yards
# Settled defending only: open-play passes, from the opponent's 4th pass of a possession on.
# Frames with fewer than 8 outfield defenders in view are left out.

import pandas as pd            # tables

events = pd.read_parquet("data/clean/events.parquet")
frames = pd.read_parquet("data/clean/frames.parquet")
facts = {}          # a name and its value, as in build_numbers.py


# ---------- Passes with a usable frame ----------

# Pass number within the possession of the team. Then open play only.
passes = events[events["type"] == "Pass"].copy()
passes["pass_number"] = passes.groupby(["match_id", "possession", "team"]).cumcount() + 1
passes = passes[passes["open_play"]]

# The actor (the passer) should stand at the event location.
# Leave out frames where the two are more than 2 yards apart in x or y.
actors = frames[frames["actor"]][["id", "x", "y"]]
passes = passes.merge(actors, on="id", suffixes=("", "_actor"))
is_close = ((passes["x_actor"] - passes["x"]).abs() <= 2) & ((passes["y_actor"] - passes["y"]).abs() <= 2)
passes = passes[is_close]

# Outfield opponents of the passer = the defending team.
all_defenders = frames[(frames["teammate"] == False) & (frames["keeper"] == False)]
defenders = all_defenders[all_defenders["id"].isin(passes["id"])]


# ---------- Height of the back line (page 7) ----------

# The passing team attacks towards x = 120, so the defenders' own goal is at x = 120. The 4 with the highest x = back line.
all_defenders = all_defenders.sort_values(["id", "x"], ascending=[True, False])
line_heights = 120 - all_defenders.groupby("id").head(4).groupby("id")["x"].mean()
defenders_seen = all_defenders.groupby("id").size()

block_passes = passes.copy()
block_passes["line_height"] = block_passes["id"].map(line_heights)
block_passes["defenders_seen"] = block_passes["id"].map(defenders_seen)
block_passes = block_passes[(block_passes["pass_number"] >= 4) & (block_passes["defenders_seen"] >= 8)]

block_passes["block"] = "Mid"
block_passes.loc[block_passes["line_height"] < 36, "block"] = "Low"
block_passes.loc[block_passes["line_height"] > 45, "block"] = "High"

# Scoreline seen from the defending team. When the passing team is ahead, the defending team is behind.
block_passes["state"] = block_passes["state"].replace({"Ahead": "Behind", "Behind": "Ahead"})


# ---------- Share of each block (page 7) ----------

# The same passes counted twice: by scoreline and all together. opponent = the defending team.
all_passes = block_passes.copy()
all_passes["state"] = "All"
counted = pd.concat([all_passes, block_passes])

# One row per team and split. unstack() turns the blocks into columns: Low, Mid and High.
blocks = counted.groupby(["opponent", "state", "block"]).size().unstack(fill_value=0).reset_index()
blocks = blocks.rename(columns={"opponent": "team", "state": "split"})
blocks["passes"] = blocks["Low"] + blocks["Mid"] + blocks["High"]
for block in ["Low", "Mid", "High"]:
    blocks[block + "_share"] = blocks[block] / blocks["passes"] * 100

england_block_passes = counted[counted["opponent"] == "England"]
for state in ["All", "Ahead", "Level", "Behind"]:
    in_state = england_block_passes[england_block_passes["state"] == state]
    name = state.lower()          # lower() = small letters
    facts["low_" + name] = f"{(in_state['block'] == 'Low').mean() * 100:.0f}"
    facts["block_passes_" + name] = len(in_state)
    facts["line_height_" + name] = f"{in_state['line_height'].mean():.0f}"


# ---------- Winning the ball back, by block (page 7) ----------

# One row per opponent possession: its last settled pass gives the block at the end.
own_block_passes = block_passes[block_passes["team"] == block_passes["possession_team"]]
own_block_passes = own_block_passes.sort_values(["match_id", "index"])
last_passes = own_block_passes.drop_duplicates(["match_id", "possession"], keep="last")
last_passes = last_passes[["match_id", "possession", "period", "opponent", "block"]]

# The possession after it, from StatsBomb's possession number. possession - 1 makes the numbers match.
next_possessions = events.drop_duplicates(["match_id", "possession"])
next_possessions = next_possessions[["match_id", "possession", "possession_team", "play_pattern", "period"]].copy()
next_possessions["possession"] = next_possessions["possession"] - 1
next_possessions = next_possessions.rename(columns={"possession_team": "next_team", "play_pattern": "next_start", "period": "next_period"})
last_passes = last_passes.merge(next_possessions, on=["match_id", "possession"], how="left")

# Won back in open play = the defending team has the next possession, in the same period, and it does not start
# from a goal kick, throw-in, free kick, corner, kick-off or the goalkeeper's hands.
is_next = (last_passes["next_team"] == last_passes["opponent"]) & (last_passes["next_period"] == last_passes["period"])
last_passes["won_back"] = is_next & last_passes["next_start"].isin(["Regular Play", "From Counter"])

# size = number of possessions, sum = how many were won back (True counts as 1).
block_regains = last_passes.groupby(["opponent", "block"])["won_back"].agg(["size", "sum"]).reset_index()
block_regains = block_regains.rename(columns={"opponent": "team", "size": "possessions", "sum": "won_back"})
block_regains["share"] = block_regains["won_back"] / block_regains["possessions"] * 100
block_regains["rank"] = block_regains.groupby("block")["share"].rank(ascending=False, method="min")

england_regains = block_regains[block_regains["team"] == "England"].set_index("block")
for block in ["Low", "Mid", "High"]:
    name = "regains_" + block.lower()
    facts[name] = england_regains.loc[block, "won_back"]
    facts[name + "_total"] = england_regains.loc[block, "possessions"]
    facts[name + "_rank"] = int(england_regains.loc[block, "rank"])


# ---------- Line-breaking passes (page 4) ----------

# StatsBomb's own line-breaking numbers are not in the free data, so this is my version of its public description:
#     open-play pass that ends at least 10% closer to the middle of the opponent's goal
#     and goes between two defenders who stand in the same line
# Same line, my own limits = at most 5 yards apart in x and at most 20 yards apart in y.
# Limits: only defenders in camera view count, and a blocked pass ends where it was blocked,
# so it only counts if it had already passed the line.

forward = passes[(passes["end_distance"] <= passes["start_distance"] * 0.9) & (passes["end_x"] > passes["x"])]
forward = forward[["id", "team", "player", "x", "y", "end_x", "end_y", "is_completed"]]

# Every pair of defenders in the same frame. _left has the lower y, _right the higher y.
places = defenders[defenders["id"].isin(forward["id"])][["id", "x", "y"]]
defender_pairs = places.merge(places, on="id", suffixes=("_left", "_right"))
defender_pairs = defender_pairs[defender_pairs["y_left"] < defender_pairs["y_right"]]
gap_x = (defender_pairs["x_left"] - defender_pairs["x_right"]).abs()
gap_y = defender_pairs["y_right"] - defender_pairs["y_left"]
defender_pairs = defender_pairs[(gap_x <= 5) & (gap_y <= 20)]
defender_pairs["line_x"] = (defender_pairs["x_left"] + defender_pairs["x_right"]) / 2

# Where is the ball (y) when the pass reaches the height of the pair? Straight line from start to end.
crossings = defender_pairs.merge(forward, on="id")
share_of_pass = (crossings["line_x"] - crossings["x"]) / (crossings["end_x"] - crossings["x"])
crossings["ball_y"] = crossings["y"] + share_of_pass * (crossings["end_y"] - crossings["y"])
reaches_line = (crossings["line_x"] > crossings["x"]) & (crossings["line_x"] < crossings["end_x"])
goes_between = (crossings["ball_y"] > crossings["y_left"]) & (crossings["ball_y"] < crossings["y_right"])
line_ids = crossings[reaches_line & goes_between]["id"]
line_passes = forward[forward["id"].isin(line_ids)]
completed_lines = line_passes[line_passes["is_completed"]]

# Per 90 for every team. Minutes from build_numbers.py.
line_breaking = pd.read_parquet("data/tables/teams.parquet")[["team", "minutes"]]
line_breaking["attempted"] = line_breaking["team"].map(line_passes.groupby("team").size())
line_breaking["completed"] = line_breaking["team"].map(completed_lines.groupby("team").size())
line_breaking["attempted_per90"] = line_breaking["attempted"] / line_breaking["minutes"] * 90
line_breaking["completed_per90"] = line_breaking["completed"] / line_breaking["minutes"] * 90
line_breaking["completed_share"] = line_breaking["completed"] / line_breaking["attempted"] * 100
line_breaking["rank"] = line_breaking["attempted_per90"].rank(ascending=False)

england_lines = line_breaking[line_breaking["team"] == "England"].iloc[0]
facts["lines_attempted"] = f"{england_lines['attempted_per90']:.1f}"
facts["lines_completed"] = f"{england_lines['completed_per90']:.1f}"
facts["lines_share"] = f"{england_lines['completed_share']:.0f}"
facts["lines_rank"] = int(england_lines["rank"])

# The England player with the most line-breaking passes attempted.
player_lines = line_passes[line_passes["team"] == "England"].groupby("player")["is_completed"].agg(["size", "sum"])
top_player = player_lines.sort_values("size", ascending=False).reset_index().iloc[0]
facts["lines_player"] = top_player["player"].split(" ")[-1]
facts["lines_player_attempted"] = top_player["size"]
facts["lines_player_completed"] = top_player["sum"]
facts["lines_player_share"] = f"{top_player['sum'] / top_player['size'] * 100:.0f}"


# ---------- Back line before the goals conceded (page 10) ----------

goals = events[events["is_goal"] & (events["opponent"] == "England")]
opponent_passes = events[(events["type"] == "Pass") & (events["opponent"] == "England")].copy()
opponent_passes["line_height"] = opponent_passes["id"].map(line_heights)
opponent_passes["defenders_seen"] = opponent_passes["id"].map(defenders_seen)

goal_rows = []
for number in range(len(goals)):
    goal = goals.iloc[number]

    # The opponent's passes 6 to 14 seconds before the goal, with 9 or 10 of England's outfield players in view.
    before = opponent_passes[(opponent_passes["match_id"] == goal["match_id"]) & (opponent_passes["period"] == goal["period"])].copy()
    before["seconds"] = goal["clock"] - before["clock"]
    before = before[before["seconds"].between(6, 14) & (before["defenders_seen"] >= 9)]

    # The pass closest to 10 seconds before the goal. Stays empty if there is none.
    row = {"team": goal["team"], "minute": goal["minute"] + 1, "at_shot": line_heights[goal["id"]], "seen_at_shot": defenders_seen[goal["id"]]}
    name = f"goal_{goal['team'].lower()}_{row['minute']}"          # such as goal_spain_86
    if len(before) > 0:
        closest = before.loc[(before["seconds"] - 10).abs().idxmin()]
        row["seconds"] = closest["seconds"]
        row["before"] = closest["line_height"]
        facts[name + "_before"] = f"{row['before']:.0f}"
    goal_rows.append(row)
    facts[name + "_at_shot"] = f"{row['at_shot']:.0f}"
    facts[name + "_seen_at_shot"] = row["seen_at_shot"]
goals_conceded = pd.DataFrame(goal_rows)


# ---------- Save ----------

blocks.to_parquet("data/tables/blocks.parquet", index=False)
block_regains.to_parquet("data/tables/block_regains.parquet", index=False)
goals_conceded.to_parquet("data/tables/goals_conceded.parquet", index=False)
line_breaking.to_parquet("data/tables/line_breaking.parquet", index=False)

facts_table = pd.DataFrame(facts.items(), columns=["name", "value"]).astype(str)
facts_table.to_parquet("data/tables/facts_360.parquet", index=False)
print("Saved", len(facts_table), "numbers from the 360 data")
