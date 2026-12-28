# Step 3: work out the numbers of the report from the events. The 360 numbers are in build_360.py.
# Saves data/tables/: one table per chart, teams (one row per team, for the rankings)
# and facts (the single numbers quoted in the report, by name).

import os                      # makes folders
import pandas as pd            # tables

os.makedirs("data/tables", exist_ok=True)
events = pd.read_parquet("data/clean/events.parquet")

# facts = a dictionary: a name and its value.
facts = {}

passes = events[events["type"] == "Pass"]
completed = passes[passes["is_completed"]]
all_shots = events[events["type"] == "Shot"]
# Without penalties. A penalty is worth 0.78 xG, which hides how good a team is at creating.
shots = all_shots[all_shots["shot_type"] != "Penalty"]


# ---------- Final third entries (pages 4, 5 and 8) ----------

# Open-play passes and carries that start outside the final third and end inside it.
moves = pd.concat([completed[completed["open_play"]], events[events["type"] == "Carry"]])
entries = moves[(moves["x"] < 80) & (moves["end_x"] >= 80)].copy()     # copy() = a new table, safe to add columns to
entries["progressive"] = entries["start_distance"] - entries["end_distance"] >= 10

# Five channels, each 16 wide. Side = the first word: Left, Centre or Right.
channels = ["Left wing", "Left half-space", "Centre", "Right half-space", "Right wing"]
entries["channel"] = "Centre"
entries.loc[entries["end_y"] < 32, "channel"] = "Left half-space"
entries.loc[entries["end_y"] < 16, "channel"] = "Left wing"
entries.loc[entries["end_y"] > 48, "channel"] = "Right half-space"
entries.loc[entries["end_y"] > 64, "channel"] = "Right wing"
entries["side"] = entries["channel"].str.split(" ").str[0]

# Shots after an entry: each shot belongs to the last entry before it in the same possession.
later_shots = shots[["id", "match_id", "possession", "team", "index", "shot_statsbomb_xg"]]
entry_shots = entries[["id", "match_id", "possession", "team", "opponent", "side", "index"]]
entry_shots = entry_shots.merge(later_shots, on=["match_id", "possession", "team"], suffixes=("", "_shot"))
entry_shots = entry_shots[entry_shots["index_shot"] > entry_shots["index"]]
entry_shots = entry_shots.sort_values("index").drop_duplicates("id_shot", keep="last")
xg_after = entry_shots.groupby("id")["shot_statsbomb_xg"].sum()
entries["xg_after"] = entries["id"].map(xg_after).fillna(0)

# By England = the "team" column, against England = the "opponent" column.
for direction, column in [("for", "team"), ("against", "opponent")]:
    england_entries = entries[entries[column] == "England"]
    for channel in channels:
        in_channel = england_entries[england_entries["channel"] == channel]
        name = direction + "_" + channel.lower().replace(" ", "_").replace("-", "_")     # such as for_left_half_space
        facts[name + "_count"] = len(in_channel)
        facts[name + "_percent"] = f"{len(in_channel) / len(england_entries) * 100:.0f}"
        facts[name + "_xg"] = f"{in_channel['xg_after'].sum():.1f}"

    # Share of entries and shots per side, with the rank among the 24 teams. Rank 1 = highest.
    for side in ["Left", "Centre", "Right"]:
        side_shots = entry_shots[entry_shots["side"] == side].groupby(column).size()
        entries_share = (entries["side"] == side).groupby(entries[column]).mean() * 100
        shots_share = side_shots / entry_shots.groupby(column).size()
        name = direction + "_" + side.lower()
        facts[name + "_entries_share"] = f"{entries_share['England']:.0f}"
        facts[name + "_entries_rank"] = int(entries_share.rank(ascending=False, method="min")["England"])
        facts[name + "_shots"] = side_shots["England"]
        facts[name + "_shots_rank"] = int(shots_share.rank(ascending=False, method="min")["England"])


# ---------- Progressive passes and carries (page 4) ----------

progressive = entries[(entries["team"] == "England") & entries["progressive"]]
progressive_passes = progressive[progressive["type"] == "Pass"]
facts["progressive_passes"] = len(progressive_passes)
facts["progressive_carries"] = (progressive["type"] == "Carry").sum()

# Where the passes start (y) and end (end_y). y under 32 = left, over 48 = right.
for name, column in [("start", "y"), ("end", "end_y")]:
    facts[f"progressive_{name}_left"] = (progressive_passes[column] < 32).sum()
    facts[f"progressive_{name}_centre"] = progressive_passes[column].between(32, 48).sum()
    facts[f"progressive_{name}_right"] = (progressive_passes[column] > 48).sum()

# The five players after the one with the most.
for move_type in ["Pass", "Carry"]:
    counts = progressive[progressive["type"] == move_type].groupby("player").size().sort_values(ascending=False)
    next_players = counts[counts < counts.max()].head(5)
    next_text = []
    for player in next_players.index:
        next_text.append(player.split(" ")[-1] + " " + str(next_players[player]))     # [-1] = the last word of the name
    facts["progressive_next_" + move_type.lower()] = ", ".join(next_text)


# ---------- Goal kicks and passes per possession (page 2) ----------

# Short = ends inside the own box. Long = ends 45 yards or more from the middle of the own goal (0, 40). Mid = the rest.
goal_kicks = passes[passes["pass_type"] == "Goal Kick"].copy()
goal_distance = (goal_kicks["end_x"] ** 2 + (goal_kicks["end_y"] - 40) ** 2) ** 0.5
goal_kicks["zone"] = "Mid"
goal_kicks.loc[(goal_kicks["end_x"] <= 18) & goal_kicks["end_y"].between(18, 62), "zone"] = "Short"
goal_kicks.loc[goal_distance >= 45, "zone"] = "Long"

# A team's passes in its own possessions. A possession belongs to the scoreline at its first pass.
own_passes = passes[passes["team"] == passes["possession_team"]]
own_possessions = own_passes.drop_duplicates(["match_id", "possession"])
england_passes = own_passes[own_passes["team"] == "England"]
england_possessions = own_possessions[own_possessions["team"] == "England"]
state_passes = england_passes.groupby("state").size() / england_possessions.groupby("state").size()


# ---------- Set pieces and passes received in the box (pages 5, 8 and 10) ----------

# Set piece = within 15 seconds of a corner, or of a free kick or throw-in in the opposition half.
is_restart = passes["pass_type"].isin(["Corner", "Free Kick", "Throw-in"]) & (passes["x"] >= 60)
restarts = passes[is_restart].drop_duplicates(["match_id", "possession", "team"])
restarts = restarts[["match_id", "possession", "team", "clock", "pass_type"]]
restarts = restarts.rename(columns={"clock": "restart_clock", "pass_type": "restart_type"})

set_piece_shots = shots.merge(restarts, on=["match_id", "possession", "team"])
seconds_after = set_piece_shots["clock"] - set_piece_shots["restart_clock"]
set_piece_shots = set_piece_shots[seconds_after.between(0, 15)]

# A free kick shot straight at goal is a shot, not a pass, so add those.
direct_free_kicks = shots[shots["shot_type"] == "Free Kick"].copy()
direct_free_kicks["restart_type"] = "Free Kick"
set_piece_shots = pd.concat([set_piece_shots, direct_free_kicks]).drop_duplicates("id")

# Passes received in the opponent's box. A blank outcome means the ball was controlled.
receipts = events[(events["type"] == "Ball Receipt*") & events["ball_receipt_outcome"].isna()]
box_receptions = receipts[(receipts["x"] >= 102) & receipts["y"].between(18, 62)]
box_receptions = box_receptions.merge(restarts, on=["match_id", "possession", "team"], how="left")
seconds_after = box_receptions["clock"] - box_receptions["restart_clock"]
box_receptions["set_piece"] = seconds_after.between(0, 15)

# By side of the box: three equal parts of 44 yards.
box_receptions["side"] = "centre"
box_receptions.loc[box_receptions["y"] < 18 + 44 / 3, "side"] = "left"
box_receptions.loc[box_receptions["y"] >= 18 + 88 / 3, "side"] = "right"
for direction, column in [("for", "team"), ("against", "opponent")]:
    for side in ["left", "centre", "right"]:
        in_side = box_receptions[(box_receptions[column] == "England") & (box_receptions["side"] == side)]
        facts[f"box_{direction}_{side}"] = len(in_side)
        facts[f"box_{direction}_{side}_set"] = in_side["set_piece"].sum()

# Passes England receive in the final third, by side.
third_receipts = receipts[(receipts["x"] >= 80) & (receipts["team"] == "England")]
facts["third_receipts"] = len(third_receipts)
facts["third_receipts_left"] = (third_receipts["y"] < 32).sum()
facts["third_receipts_centre"] = third_receipts["y"].between(32, 48).sum()
facts["third_receipts_right"] = (third_receipts["y"] > 48).sum()


# ---------- Crosses (pages 1 and 9) ----------

crosses = passes[passes["pass_cross"] & passes["open_play"]]
cross_shots = crosses[crosses["pass_assisted_shot_id"].isin(shots["id"])]     # the last pass before a shot

# Crosses followed by a corner for the same team, within 5 events.
all_corners = passes[passes["pass_type"] == "Corner"][["match_id", "team", "index"]]
cross_corners = crosses.merge(all_corners, on=["match_id", "team"], suffixes=("", "_corner"))
events_later = cross_corners["index_corner"] - cross_corners["index"]
cross_corners = cross_corners[events_later.between(1, 5)].drop_duplicates("id")

# Against England, by side. y under 40 = the opponents' left = England's right.
crosses_against = crosses[crosses["opponent"] == "England"]
facts["crosses"] = len(crosses_against)
facts["crosses_completed"] = crosses_against["is_completed"].sum()
crosses_left = crosses_against[crosses_against["y"] < 40]
crosses_right = crosses_against[crosses_against["y"] >= 40]
for name, table in [("crosses_left", crosses_left), ("crosses_right", crosses_right)]:
    facts[name] = len(table)
    facts[name + "_completed"] = table["is_completed"].sum()
    facts[name + "_share"] = f"{table['is_completed'].mean() * 100:.0f}"


# ---------- PPDA and pressures (page 7) ----------

# PPDA = opponent passes per tackle, interception, foul or dribbled past. Low number = presses more.
# The defending team's own 40% of the pitch is left out: x over 48 for them, x under 72 for the passing team.
passes_built_up = passes[passes["x"] < 72]
is_defending = (events["duel_type"] == "Tackle") | events["type"].isin(["Interception", "Foul Committed", "Dribbled Past"])
defensive_actions = events[is_defending & (events["x"] > 48)]

pressures = events[(events["type"] == "Pressure") & (events["team"] == "England")]
pressure_counts = pressures.groupby("player").size().sort_values(ascending=False)
facts["pressures_total"] = len(pressures)
facts["pressures_own_half"] = (pressures["x"] < 60).sum()
facts["pressures_opposition_half"] = (pressures["x"] >= 60).sum()
facts["pressures_first_third"] = (pressures["x"] < 40).sum()
facts["pressures_middle_third"] = ((pressures["x"] >= 40) & (pressures["x"] < 80)).sum()
facts["pressures_last_third"] = (pressures["x"] >= 80).sum()
facts["pressures_player"] = pressure_counts.index[0].split(" ")[-1]
facts["pressures_player_count"] = pressure_counts.iloc[0]


# ---------- England's corners and free kicks (page 10) ----------

# All corners, and free kicks from the opposition half that end in the box.
ends_in_box = (passes["end_x"] >= 102) & passes["end_y"].between(18, 62)
is_free_kick = (passes["pass_type"] == "Free Kick") & (passes["x"] >= 60) & ends_in_box
is_corner = passes["pass_type"] == "Corner"
set_plays = passes[(is_corner | is_free_kick) & (passes["team"] == "England")].copy()

# Balls from the right are mirrored, so that every ball comes from the left.
set_plays["side"] = "left"
set_plays["mirrored_y"] = set_plays["end_y"]
set_plays.loc[set_plays["y"] > 40, "side"] = "right"
set_plays.loc[set_plays["y"] > 40, "mirrored_y"] = 80 - set_plays["end_y"]

# Led to a shot = an England shot within 15 seconds, in the same possession.
set_play_shots = set_plays[["id", "match_id", "possession", "team", "clock"]].merge(shots, on=["match_id", "possession", "team"], suffixes=("", "_shot"))
seconds_after = set_play_shots["clock_shot"] - set_play_shots["clock"]
set_play_shots = set_play_shots[seconds_after.between(0, 15)]
set_plays["led_to_shot"] = set_plays["id"].isin(set_play_shots["id"])
set_plays["xg"] = set_plays["id"].map(set_play_shots.groupby("id")["shot_statsbomb_xg"].sum()).fillna(0)

# StatsBomb marks the swing of a corner. No mark = a short corner along the ground. Free kicks never have a mark.
corners = set_plays[set_plays["pass_type"] == "Corner"].copy()
corners["swing"] = corners["pass_technique"].fillna("Short").str.lower()
corners["taker"] = corners["player"].str.split(" ").str[-1]
for swing in ["outswinging", "inswinging"]:
    table = corners[corners["swing"] == swing]
    facts["corner_" + swing] = len(table)
    facts["corner_" + swing + "_led"] = table["led_to_shot"].sum()
    facts["corner_" + swing + "_xg"] = f"{table['xg'].sum():.2f}"

# Most productive corner = the taker, swing and side with the most corners that led to a shot.
# size = number of corners, sum = how many led to a shot (True counts as 1).
corner_types = corners.groupby(["taker", "swing", "side"])["led_to_shot"].agg(["size", "sum"])
corner_types = corner_types.sort_values("sum", ascending=False).reset_index()
for number, name in [(0, "corner_first"), (1, "corner_second")]:
    for column, ending in [("taker", "_taker"), ("swing", "_swing"), ("side", "_side"), ("size", "_total"), ("sum", "_led")]:
        facts[name + ending] = corner_types.loc[number, column]


# ---------- One row per team ----------

# Minutes: 120 for a match with extra time (period 3 or 4), otherwise 90.
team_matches = events.groupby(["team", "match_id"])["period"].max().reset_index()
team_matches["minutes"] = 90
team_matches.loc[team_matches["period"] > 2, "minutes"] = 120
teams = team_matches.groupby("team")[["minutes"]].sum()
matches_90 = teams["minutes"] / 90          # dividing by this = per 90 minutes

# groupby("team") = by the team itself. groupby("opponent") = by the teams it played against.
long_kicks = goal_kicks[goal_kicks["zone"] == "Long"]
teams["long_kicks_completed"] = long_kicks.groupby("team")["is_completed"].mean() * 100     # mean of True/False = share of True
teams["passes_per_possession"] = own_passes.groupby("team").size() / own_possessions.groupby("team").size()
teams["ppda"] = passes_built_up.groupby("opponent").size() / defensive_actions.groupby("team").size()
teams["box_receptions_per90"] = box_receptions.groupby("team").size() / matches_90
teams["box_receptions_against_per90"] = box_receptions.groupby("opponent").size() / matches_90
teams["cross_shots_per90"] = cross_shots.groupby("team").size() / matches_90
teams["cross_corners_per90"] = cross_corners.groupby("team").size() / matches_90
teams["crosses_against_per90"] = crosses.groupby("opponent").size() / matches_90
teams["crosses_against_completed_per90"] = crosses.groupby("opponent")["is_completed"].sum() / matches_90

for restart, name in [("Corner", "corner"), ("Free Kick", "free_kick")]:
    of_type = set_piece_shots[set_piece_shots["restart_type"] == restart]
    teams[name + "_xg_per90"] = of_type.groupby("team")["shot_statsbomb_xg"].sum() / matches_90
    teams[name + "_xg_against_per90"] = of_type.groupby("opponent")["shot_statsbomb_xg"].sum() / matches_90

# Completed passes in each possession with a shot by the same team.
shot_possessions = shots[["match_id", "possession", "team"]].drop_duplicates()
pass_counts = completed.groupby(["match_id", "possession", "team"]).size().reset_index(name="completed_passes")
shot_possessions = shot_possessions.merge(pass_counts, on=["match_id", "possession", "team"], how="left").fillna(0)
teams["passes_per_shot_possession"] = shot_possessions.groupby("team")["completed_passes"].mean()
teams = teams.fillna(0)

# England's value, rank and the average. Rank 1 = highest of the 24 teams.
for column in teams.columns:
    decimals = 1
    if "xg" in column or column == "passes_per_possession":
        decimals = 2
    if column == "long_kicks_completed":
        decimals = 0
    facts[column] = f"{teams.loc['England', column]:.{decimals}f}"
    facts[column + "_average"] = f"{teams[column].mean():.{decimals}f}"
    facts[column + "_rank"] = int(teams[column].rank(ascending=False, method="min")["England"])
facts["ppda_rank_low"] = int(teams["ppda"].rank(method="min")["England"])     # 1 = lowest = presses most


# ---------- Summary table (page 1) ----------

# Penalties are included here.
goals = events[events["is_goal"]]
on_target = all_shots[all_shots["shot_outcome"].isin(["Goal", "Saved", "Saved to Post"])]
yellow_names = ["Yellow Card", "Second Yellow"]
yellows = events[events["foul_committed_card"].isin(yellow_names) | events["bad_behaviour_card"].isin(yellow_names)]

summary = pd.DataFrame(index=teams.index)
summary["goals"] = goals.groupby("team").size()
summary["goals_against"] = goals.groupby("opponent").size()
summary["xg"] = all_shots.groupby("team")["shot_statsbomb_xg"].sum()
summary["xg_against"] = all_shots.groupby("opponent")["shot_statsbomb_xg"].sum()
summary["shots"] = all_shots.groupby("team").size()
summary["shots_against"] = all_shots.groupby("opponent").size()
summary["on_target"] = on_target.groupby("team").size()
summary["on_target_against"] = on_target.groupby("opponent").size()
summary["set_piece_xg"] = set_piece_shots.groupby("team")["shot_statsbomb_xg"].sum()
summary["set_piece_xg_against"] = set_piece_shots.groupby("opponent")["shot_statsbomb_xg"].sum()
summary["box"] = box_receptions.groupby("team").size()
summary["box_against"] = box_receptions.groupby("opponent").size()
summary["yellows"] = yellows.groupby("team").size()
summary = summary.fillna(0)

# England's total, England per 90 and the average of the 24 teams per 90.
for column in summary.columns:
    per_90 = summary[column] / matches_90
    total_decimals = 0
    if "xg" in column:
        total_decimals = 1
    rate_decimals = 2          # two decimals for small rates, one for bigger ones
    if per_90.mean() >= 3:
        rate_decimals = 1
    facts["sum_" + column] = f"{summary.loc['England', column]:.{total_decimals}f}"
    facts["sum_" + column + "_per90"] = f"{per_90['England']:.{rate_decimals}f}"
    facts["sum_" + column + "_average"] = f"{per_90.mean():.{rate_decimals}f}"


# ---------- Save ----------

# Entries and receptions: only the ones by and against England.
entries = entries[(entries["team"] == "England") | (entries["opponent"] == "England")]
box_receptions = box_receptions[(box_receptions["team"] == "England") | (box_receptions["opponent"] == "England")]
goal_kicks = goal_kicks[goal_kicks["team"] == "England"]

teams.reset_index().to_parquet("data/tables/teams.parquet", index=False)
entries.to_parquet("data/tables/entries.parquet", index=False)
goal_kicks.to_parquet("data/tables/goal_kicks.parquet", index=False)
state_passes.reset_index(name="passes_per_possession").to_parquet("data/tables/state_passes.parquet", index=False)
box_receptions.to_parquet("data/tables/box_receptions.parquet", index=False)
crosses_against.to_parquet("data/tables/crosses.parquet", index=False)
set_plays.to_parquet("data/tables/set_plays.parquet", index=False)

facts_table = pd.DataFrame(facts.items(), columns=["name", "value"]).astype(str)
facts_table.to_parquet("data/tables/facts.parquet", index=False)
print("Saved", len(facts_table), "numbers")
