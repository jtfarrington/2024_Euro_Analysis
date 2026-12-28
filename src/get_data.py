# Step 1: download the data of Euro 2024 from StatsBomb's free open data.
# Saves data/raw/: matches (one row per match), events (one row per event),
# frames (360 data: one row per player in camera view, for passes and shots).

import os                      # makes folders
import warnings                # controls warning messages
import pandas as pd            # tables
from statsbombpy import sb     # StatsBomb data reader

warnings.filterwarnings("ignore")          # hides the "no login" warning of the free data
os.makedirs("data/raw", exist_ok=True)

# Euro 2024 = competition 55, season 282.
matches = sb.matches(competition_id=55, season_id=282)
matches = matches[["match_id", "home_team", "away_team"]]

events_list = []
frames_list = []
for match_id in matches["match_id"]:
    print("Downloading match", match_id)
    match_events = sb.events(match_id=match_id)
    match_frames = sb.frames(match_id=match_id)

    # Only the frames of passes and shots are used.
    used_events = match_events[match_events["type"].isin(["Pass", "Shot"])]
    match_frames = match_frames[match_frames["id"].isin(used_events["id"])]

    events_list.append(match_events)
    frames_list.append(match_frames)

# Stack the matches into one table. Keep only the columns the report needs.
events = pd.concat(events_list, ignore_index=True)
frames = pd.concat(frames_list, ignore_index=True)
events = events[["id", "match_id", "index", "period", "minute", "second", "type", "team", "player",
                 "possession", "possession_team", "play_pattern",
                 "location", "pass_end_location", "carry_end_location",
                 "pass_type", "pass_technique", "pass_outcome", "pass_recipient", "pass_assisted_shot_id", "pass_cross",
                 "shot_type", "shot_outcome", "shot_statsbomb_xg",
                 "duel_type", "ball_receipt_outcome", "foul_committed_card", "bad_behaviour_card"]]
frames = frames[["id", "location", "teammate", "actor", "keeper"]]

matches.to_parquet("data/raw/matches.parquet", index=False)
events.to_parquet("data/raw/events.parquet", index=False)
frames.to_parquet("data/raw/frames.parquet", index=False)
print("Saved", len(matches), "matches,", len(events), "events and", len(frames), "player positions")
