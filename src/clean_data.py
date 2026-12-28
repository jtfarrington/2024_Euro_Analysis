# Step 2: clean the data. Saves data/clean/: events and frames.
# The cleaning rules come from notebooks/01_eda.ipynb.

import os                      # makes folders
import pandas as pd            # tables

os.makedirs("data/clean", exist_ok=True)
matches = pd.read_parquet("data/raw/matches.parquet")
events = pd.read_parquet("data/raw/events.parquet")
frames = pd.read_parquet("data/raw/frames.parquet")


# ---------- Events ----------

# Shootout kicks (period 5) are stored as normal shots. Leave them out, and put the events in match order.
events = events[events["period"] <= 4]
events = events.sort_values(["match_id", "index"]).reset_index(drop=True)

# A location such as [61.0, 40.1] becomes two columns. The pitch is 120 by 80, about one yard per unit.
# Every team attacks towards x = 120. y = 0 is the attacking team's left.
events["x"] = events["location"].str[0]
events["y"] = events["location"].str[1]

# An event has a pass end or a carry end, never both. fillna() fills the gaps from the second one.
end_location = events["pass_end_location"].fillna(events["carry_end_location"])
events["end_x"] = end_location.str[0]
events["end_y"] = end_location.str[1]

# Distance to the middle of the opponent's goal (120, 40), at the start and at the end.
events["start_distance"] = ((120 - events["x"]) ** 2 + (40 - events["y"]) ** 2) ** 0.5
events["end_distance"] = ((120 - events["end_x"]) ** 2 + (40 - events["end_y"]) ** 2) ** 0.5

# Passes: a blank outcome = completed, a blank cross = not a cross, open play = none of these restarts.
restart_types = ["Corner", "Free Kick", "Throw-in", "Goal Kick", "Kick Off"]
events["is_completed"] = (events["type"] == "Pass") & events["pass_outcome"].isna()
events["pass_cross"] = events["pass_cross"] == True
events["open_play"] = events["pass_type"].isin(restart_types) == False

# The report uses last names. Konsa is listed as Ezri Konsa Ngoyo.
events["player"] = events["player"].replace("Ezri Konsa Ngoyo", "Ezri Konsa")
events["pass_recipient"] = events["pass_recipient"].replace("Ezri Konsa Ngoyo", "Ezri Konsa")

# Clock in seconds.
events["clock"] = events["minute"] * 60 + events["second"]


# ---------- Opponent and scoreline ----------

events = events.merge(matches, on="match_id")
is_home = events["team"] == events["home_team"]
events["opponent"] = events["home_team"]
events.loc[is_home, "opponent"] = events["away_team"]

# A goal is a shot with the outcome "Goal", or an own goal by the other team.
events["is_goal"] = (events["shot_outcome"] == "Goal") | (events["type"] == "Own Goal For")

# +1 for a goal by the home team, -1 for a goal by the away team. The running total = lead of the home team.
events["goal_value"] = 0
events.loc[events["is_goal"] & is_home, "goal_value"] = 1
events.loc[events["is_goal"] & (is_home == False), "goal_value"] = -1
home_lead = events.groupby("match_id")["goal_value"].cumsum() - events["goal_value"]   # score before the goal itself

# Lead of the team doing the event, and the scoreline in words.
events["lead"] = home_lead
events.loc[is_home == False, "lead"] = -home_lead
events["state"] = "Level"
events.loc[events["lead"] > 0, "state"] = "Ahead"
events.loc[events["lead"] < 0, "state"] = "Behind"


# ---------- 360 frames ----------

frames["x"] = frames["location"].str[0]
frames["y"] = frames["location"].str[1]


# ---------- Check and save ----------

# England played 7 matches and scored 8 goals, without the shootout.
england = events[events["team"] == "England"]
if events["team"].nunique() != 24 or england["match_id"].nunique() != 7 or england["is_goal"].sum() != 8:
    raise ValueError("The teams, England's matches or England's goals are wrong")

events = events.drop(columns=["location", "pass_end_location", "carry_end_location", "home_team", "away_team", "goal_value", "lead"])
frames = frames.drop(columns=["location"])
events.to_parquet("data/clean/events.parquet", index=False)
frames.to_parquet("data/clean/frames.parquet", index=False)
print("Saved", len(events), "events and", len(frames), "player positions")
