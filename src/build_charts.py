# Step 5: draw the charts of the report. Saves outputs/report_charts/. Number at the start = page of the report.
# England = gold, other teams = green. Every pitch is dark green with white lines.
# StatsBomb pitch: 120 long, 80 wide, y = 0 is the attacking team's left.

import os                            # makes folders
import matplotlib.pyplot as plt      # charts
import matplotlib.patheffects as effects   # outlines around text
from matplotlib.colors import LinearSegmentedColormap   # makes my own colour scale
import pandas as pd                  # tables
from mplsoccer import Pitch, VerticalPitch   # football pitch drawings


# ---------- Settings ----------

chart_folder = "outputs/report_charts/"
os.makedirs(chart_folder, exist_ok=True)

picture_quality = {"quality": 92}   # of the .jpg files, up to 95

# Timbers colours, and lighter ones that can be seen on the dark green pitch.
green = "#0D421D"       # other teams
gold = "#CD9700"        # England
background = "#f0f2f0"  # light grey
line_grey = "#9aa69e"   # pitch lines, axes and average lines
light_blue = "#4fc3f7"
light_red = "#ff6b5e"
light_purple = "#c3a1f7"
pale_green = "#a9bcae"   # players or events in the background

plt.rcParams["font.family"] = ["Arial", "DejaVu Sans"]   # second font is used if the first is missing
plt.rcParams["font.size"] = 10
plt.rcParams["axes.titlesize"] = 13
plt.rcParams["axes.titleweight"] = "bold"
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False
plt.rcParams["figure.facecolor"] = background
plt.rcParams["axes.facecolor"] = background
plt.rcParams["axes.edgecolor"] = line_grey
plt.rcParams["savefig.dpi"] = 220                        # sharpness of the saved pictures

# The look of every pitch: dark green with a slightly lighter stripe and white lines.
# Pitch(**pitch_look) = the same as writing all these settings between the brackets.
# half=True shows only the attacking half. pad_... moves an edge of the picture: minus = cut off, plus = extra room.
pitch_look = {"pitch_type": "statsbomb", "pitch_color": green, "line_color": "white", "linewidth": 1.2, "stripe": True, "stripe_color": "#124d24"}

# Colours from few to many: green, gold, light yellow. The number = where on the scale the colour sits, from 0 to 1.
heat_colours = LinearSegmentedColormap.from_list("timbers", [(0, green), (0.3, "#4f6417"), (0.6, gold), (0.82, "#f7cf45"), (1, "#fff6c4")])

# Plain box behind the values of a ranking, so that the average line does not cross them.
value_box = {"facecolor": background, "edgecolor": "none", "pad": 0.8}

# Dark outline around white text on a pitch.
outline = [effects.withStroke(linewidth=2.5, foreground=green)]


# ---------- Load the tables ----------

events = pd.read_parquet("data/clean/events.parquet")
teams = pd.read_parquet("data/tables/teams.parquet")
set_plays = pd.read_parquet("data/tables/set_plays.parquet")
entries = pd.read_parquet("data/tables/entries.parquet")
goal_kicks = pd.read_parquet("data/tables/goal_kicks.parquet")
state_passes = pd.read_parquet("data/tables/state_passes.parquet")
box_receptions = pd.read_parquet("data/tables/box_receptions.parquet")
crosses = pd.read_parquet("data/tables/crosses.parquet")
blocks = pd.read_parquet("data/tables/blocks.parquet")
block_regains = pd.read_parquet("data/tables/block_regains.parquet")
line_breaking = pd.read_parquet("data/tables/line_breaking.parquet")
goals_conceded = pd.read_parquet("data/tables/goals_conceded.parquet")

# One table for all rankings, with the colour and letter weight of each team. England stands out.
teams = teams.merge(line_breaking, on=["team", "minutes"])
teams["colour"] = green
teams["weight"] = "normal"
teams.loc[teams["team"] == "England", "colour"] = gold
teams.loc[teams["team"] == "England", "weight"] = "bold"


# ---------- Page 2: corners and free kicks ----------

# First picture: xG created, rankings of the 24 teams, most at the top.
# Corners on the left, free kicks on the right. Throw-ins are not in this chart.
chart_columns = ["corner_xg_per90", "free_kick_xg_per90"]
restart_names = ["Corner", "Free kick"]

fig, axs = plt.subplots(nrows=1, ncols=2, figsize=(7.5, 4.6))
for panel in range(2):
    ax = axs[panel]
    column = chart_columns[panel]
    ranking = teams.sort_values(column, ascending=False).reset_index(drop=True)
    average = ranking[column].mean()
    largest = ranking[column].max()

    ax.axvline(average, color=line_grey, linestyle="--", linewidth=1, zorder=1)
    for row in range(24):
        team = ranking.loc[row]
        ax.barh(row, team[column], color=team["colour"], height=0.75, zorder=2)
        ax.text(team[column] + largest * 0.02, row, f"{team[column]:.2f}", va="center", fontsize=7.5, weight=team["weight"], zorder=4, bbox=value_box)
        ax.text(-largest * 0.02, row, team["team"], ha="right", va="center", fontsize=8, weight=team["weight"])
    rank = ranking[ranking["team"] == "England"].index[0] + 1          # rows start at 0, ranks at 1
    ax.text(average, -1.0, f"average {average:.2f}", ha="center", fontsize=8)
    ax.set_ylim(23.6, -0.8)
    ax.set_xlim(0, largest * 1.15)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title(f"{restart_names[panel]} xG created  (rank {rank} of 24)", fontsize=10, pad=16)

fig.suptitle("xG created from corners and free kicks, per 90", fontsize=13, weight="bold", y=0.98)
fig.subplots_adjust(left=0.14, right=0.98, top=0.86, bottom=0.03, wspace=0.42)
fig.savefig(chart_folder + "2a_set_piece_xg_created.jpg", pil_kwargs=picture_quality)

# Second picture: where England's corners and free kicks land. Every ball mirrored to come from the left.
# X = led to a shot, dot = did not.
landing_pitch = VerticalPitch(**pitch_look, half=True, pad_top=2, pad_bottom=-30, pad_left=-3, pad_right=-3)
landing_types = ["Corner", "Free Kick"]
landing_titles = ["Corners", "Free kicks into the box"]

fig, axs = plt.subplots(nrows=1, ncols=2, figsize=(7.5, 2.75))
for panel in range(2):
    ax = axs[panel]
    table = set_plays[set_plays["pass_type"] == landing_types[panel]]
    led = table[table["led_to_shot"]]
    other = table[table["led_to_shot"] == False]
    landing_pitch.draw(ax=ax)
    landing_pitch.scatter(other["end_x"], other["mirrored_y"], s=38, color="white", alpha=0.6, edgecolors=green, linewidth=0.5, ax=ax, zorder=3, label="No shot")
    landing_pitch.scatter(led["end_x"], led["mirrored_y"], s=75, color=gold, marker="x", linewidth=2.8, ax=ax, zorder=4, label="Led to a shot")
    ax.set_title(f"{landing_titles[panel]}  ({len(led)} of {len(table)} led to a shot)", fontsize=10)

handles, labels = axs[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="lower center", ncols=2, frameon=False, fontsize=10)
fig.suptitle("Corners and free kicks landing locations", fontsize=13, weight="bold", y=0.97)
fig.subplots_adjust(left=0.01, right=0.99, top=0.8, bottom=0.12, wspace=0.03)
fig.savefig(chart_folder + "2b_landing_spots.jpg", pil_kwargs=picture_quality)


# ---------- Page 3: build-up ----------

# Goal kicks in three zones (defined in build_numbers.py). Pitch on the left, recipients on the right.
zones = ["Short", "Mid", "Long"]
zone_text_x = [9, 32, 58]
zone_text_y = [12, 8, 8]

fig, axs = plt.subplots(nrows=1, ncols=2, figsize=(7.5, 4.3), width_ratios=[2.1, 1])
kick_pitch = Pitch(**pitch_look, line_zorder=2, pad_right=-6)
kick_pitch.draw(ax=axs[0])

# Mid zone = a circle around the goal, with the box (short) drawn on top.
mid_area = plt.Circle((0, 40), 45, color="#2c6239", zorder=0.96)
short_area = plt.Rectangle((0, 18), 18, 44, color="#4c8259", zorder=0.97)
axs[0].add_patch(mid_area)
axs[0].add_patch(short_area)
mid_area.set_clip_path(plt.Rectangle((0, 0), 120, 80, transform=axs[0].transData))   # cuts the circle off at the pitch edges

reached = goal_kicks[goal_kicks["is_completed"]]
missed = goal_kicks[goal_kicks["is_completed"] == False]
kick_pitch.scatter(reached["end_x"], reached["end_y"], s=30, color=gold, edgecolors="white", linewidth=0.6, ax=axs[0], zorder=3, label=f"Completed ({len(reached)})")
kick_pitch.scatter(missed["end_x"], missed["end_y"], s=26, facecolors="none", edgecolors=gold, linewidth=1.5, ax=axs[0], zorder=3, label=f"Not completed ({len(missed)})")
axs[0].legend(loc="upper center", ncols=2, bbox_to_anchor=(0.5, 0.005), frameon=False, fontsize=9)

axs[1].axis("off")
axs[1].set_xlim(0, 10)
axs[1].set_ylim(17.5, -0.5)
axs[1].text(0, 0, "Played to", weight="bold", fontsize=9.5)
row = 1
for number in range(3):
    in_zone = goal_kicks[goal_kicks["zone"] == zones[number]]
    axs[0].text(zone_text_x[number], zone_text_y[number], f"{zones[number]}\n{len(in_zone)}/{len(goal_kicks)}", ha="center", va="center", weight="bold", fontsize=11, color="white", path_effects=outline, zorder=4)

    # Kicks without a named recipient are left out of the list.
    recipients = in_zone.groupby("pass_recipient").size().sort_values(ascending=False)
    axs[1].axhline(row - 0.6, color=line_grey, linewidth=0.8)
    axs[1].text(0, row, zones[number], weight="bold", fontsize=8.5, va="center")
    for player in recipients.index:
        axs[1].text(3, row, player.split(" ")[-1], fontsize=8.5, va="center")
        axs[1].text(9.8, row, str(recipients[player]), fontsize=8.5, va="center", ha="right")
        row = row + 1
fig.suptitle(f"Build-up from goal kicks  ({len(goal_kicks)}, attacking →)", fontsize=12, weight="bold", y=0.97)
fig.text(0.985, 0.03, "Named recipients only", ha="right", fontsize=8)
fig.tight_layout()
fig.savefig(chart_folder + "3a_goal_kicks.jpg", pil_kwargs=picture_quality)

# Passes per possession: ranking of the 24 teams, highest on top. Dashed line = median.
ranking = teams.sort_values("passes_per_possession", ascending=False).reset_index(drop=True)
median = ranking["passes_per_possession"].median()

fig, ax = plt.subplots(figsize=(7.5, 4.6))
ax.axvline(median, color=line_grey, linestyle="--", linewidth=0.8, zorder=0)
for row in range(24):
    team = ranking.loc[row]
    ax.barh(row, team["passes_per_possession"], color=team["colour"])
    ax.text(team["passes_per_possession"] + ranking["passes_per_possession"].max() * 0.01, row, f"{team['passes_per_possession']:.2f}", va="center", fontsize=7.5, weight=team["weight"], zorder=4, bbox=value_box)

# England's own bar also shows the split by scoreline.
split = state_passes.set_index("state")["passes_per_possession"]
split_text = f"Ahead {split['Ahead']:.2f}  |  Level {split['Level']:.2f}  |  Behind {split['Behind']:.2f}"
england_row = ranking[ranking["team"] == "England"].index[0]
ax.text(ranking.loc[england_row, "passes_per_possession"] / 2, england_row, split_text, ha="center", va="center", fontsize=7.5, weight="bold", zorder=4)

ax.text(median, -1.1, f"median {median:.2f}", ha="center", fontsize=8)
ax.set_yticks(ranking.index, ranking["team"], fontsize=8)
ax.set_ylim(23.6, -0.8)
ax.set_xticks([])
ax.set_title("Passes per possession", pad=16, fontsize=11)
fig.tight_layout()
fig.savefig(chart_folder + "3b_passes_per_possession.jpg", pil_kwargs=picture_quality)


# ---------- Page 4: line-breaking passes ----------

# Definition in build_360.py. Dark part of the bar = completed, light part = not completed. Most attempts at the top.
ranking = teams.sort_values("attempted_per90", ascending=False).reset_index(drop=True)
average_attempted = ranking["attempted_per90"].mean()
average_completed = ranking["completed_per90"].mean()

fig, ax = plt.subplots(figsize=(7.5, 8.2))
for row in range(24):
    team = ranking.loc[row]
    attempted = team["attempted_per90"]
    completed = team["completed_per90"]
    ax.barh(row, completed, color=team["colour"], height=0.75, zorder=2)
    ax.barh(row, attempted - completed, left=completed, color=team["colour"], alpha=0.4, height=0.75, zorder=2)
    ax.text(completed - 0.8, row, f"{completed:.1f}", ha="right", va="center", color="white", fontsize=8.5, weight="bold", zorder=5)
    ax.text(attempted + 0.8, row, f"{attempted:.1f}   ({team['completed_share']:.0f}%)", va="center", fontsize=8.5, weight=team["weight"], zorder=5, bbox=value_box)
    ax.text(-1, row, team["team"], ha="right", va="center", fontsize=9.5, weight=team["weight"])

ax.axvline(average_completed, color="black", linestyle="--", linewidth=1, zorder=4)
ax.axvline(average_attempted, color="black", linestyle="--", linewidth=1, zorder=4)
ax.text(average_completed, -0.9, f"average completed {average_completed:.1f}", ha="center", fontsize=8.5)
ax.text(average_attempted, -0.9, f"average attempted {average_attempted:.1f}", ha="center", fontsize=8.5)

# Empty bars, only for the legend.
ax.barh(0, 0, color=green, label="Completed")
ax.barh(0, 0, color=green, alpha=0.4, label="Not completed")
ax.legend(loc="upper center", ncols=2, bbox_to_anchor=(0.45, 0.005), frameon=False, fontsize=10)
ax.set_xlim(0, ranking["attempted_per90"].max() * 1.16)
ax.set_ylim(23.6, -0.7)
ax.set_xticks([])
ax.set_yticks([])
ax.set_title("Line-breaking passes per 90  (open play, 360 data)", pad=20)
fig.subplots_adjust(left=0.16, right=0.98, top=0.92, bottom=0.05)
fig.savefig(chart_folder + "4a_line_breaking.jpg", pil_kwargs=picture_quality)


# ---------- Page 5: progressive passes and carries ----------

# Into the final third and at least 10 yards closer to goal, by England.
# One map each. The player with the most is in gold. With a tie, the second one is in light blue.
pitch = Pitch(**pitch_look)
progressive = entries[(entries["team"] == "England") & entries["progressive"]]
progressive_types = ["Pass", "Carry"]
progressive_titles = ["Progressive passes into the final third", "Progressive carries into the final third"]
progressive_files = ["5a_progressive_passes.jpg", "5b_progressive_carries.jpg"]
top_colours = [gold, light_blue]

for number in range(2):
    moves = progressive[progressive["type"] == progressive_types[number]]
    counts = moves.groupby("player").size().sort_values(ascending=False)
    top_players = counts[counts == counts.max()].index
    others = moves[moves["player"].isin(top_players) == False]

    fig, ax = plt.subplots(figsize=(7.5, 5))
    pitch.draw(ax=ax)
    ax.plot([80, 80], [0, 80], color="white", linestyle="--", linewidth=1.2)
    pitch.arrows(others["x"], others["y"], others["end_x"], others["end_y"], width=1.2, headwidth=5, headlength=5, color=pale_green, alpha=0.75, ax=ax, label=f"Other players ({len(others)})")
    for place in range(len(top_players)):
        own = moves[moves["player"] == top_players[place]]
        last_name = top_players[place].split(" ")[-1]          # [-1] = the last word of the name
        pitch.arrows(own["x"], own["y"], own["end_x"], own["end_y"], width=2.4, headwidth=5, headlength=5, color=top_colours[place], ax=ax, zorder=4, label=f"{last_name} ({len(own)}, the most)")
    ax.legend(loc="upper center", ncols=3, bbox_to_anchor=(0.5, 0.005), frameon=False, fontsize=10)
    ax.set_title(f"{progressive_titles[number]}  ({len(moves)}, attacking →)")
    fig.tight_layout()
    fig.savefig(chart_folder + progressive_files[number], pil_kwargs=picture_quality)


# ---------- Pages 6 and 9: final third entries and passes received in the box ----------

# The same two charts twice: by England (page 6) and against England (page 9).

# First chart: entries into the final third.
channel_pitch = VerticalPitch(**pitch_look, half=True, pad_bottom=-14, pad_top=3)
channel_names = ["Left wing", "Left half-space", "Centre", "Right half-space", "Right wing"]
channel_colours = [light_red, gold, "white", light_blue, light_purple]
entry_tables = [entries[entries["team"] == "England"], entries[entries["opponent"] == "England"]]
entry_titles = ["Final third entries by England", "Final third entries conceded"]
entry_files = ["6a_entries.jpg", "9a_entries_conceded.jpg"]

for number in range(2):
    table = entry_tables[number]
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    channel_pitch.draw(ax=ax)

    # Each dot = where the pass or carry arrived. The numbers of each channel go below the chart, in build_report.py.
    for channel in range(5):
        in_channel = table[table["channel"] == channel_names[channel]]
        channel_pitch.scatter(in_channel["end_x"], in_channel["end_y"], s=24, color=channel_colours[channel], edgecolors=green, linewidth=0.4, ax=ax, zorder=3)
    for limit in [16, 32, 48, 64]:
        ax.plot([limit, limit], [74, 120], color="white", linestyle="--", linewidth=1, alpha=0.5)

    ax.set_title(f"{entry_titles[number]}  ({len(table)} in open play)")
    # The pitch fills the picture, so that the text below it lines up with the channels.
    ax.set_position([0.02, 0.01, 0.96, 0.89])
    fig.savefig(chart_folder + entry_files[number], pil_kwargs=picture_quality)

# Second chart: passes received in the box.
# The box split into 9 zones: 3 across (y) and 3 deep (x). The last limits are a bit past the line,
# so that a ball exactly on the line still counts.
depth_limits = [102, 108, 114, 120.1]
width_limits = [18, 18 + 44 / 3, 18 + 88 / 3, 62.1]
box_pitch = VerticalPitch(**pitch_look, half=True, pad_top=2, pad_bottom=-36, pad_left=-8, pad_right=-8)
reception_tables = [box_receptions[box_receptions["team"] == "England"], box_receptions[box_receptions["team"] != "England"]]
reception_titles = ["England receptions in the opponent's box", "Opponent receptions in England's box"]
reception_files = ["6b_box_receptions.jpg", "9b_box_receptions_conceded.jpg"]

for number in range(2):
    receptions = reception_tables[number]
    open_play = receptions[receptions["set_piece"] == False]
    from_set_piece = receptions[receptions["set_piece"]]

    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    box_pitch.draw(ax=ax)
    box_pitch.scatter(open_play["x"], open_play["y"], s=38, color="white", alpha=0.6, edgecolors=green, linewidth=0.5, ax=ax, zorder=3, label=f"Open play ({len(open_play)})")
    box_pitch.scatter(from_set_piece["x"], from_set_piece["y"], s=38, color=gold, alpha=0.9, edgecolors="white", linewidth=0.5, ax=ax, zorder=3, label=f"Set piece ({len(from_set_piece)})")

    # Dashed lines between the zones. On a vertical pitch y goes across and x goes up.
    for limit in depth_limits[1:3]:
        ax.plot([18, 62], [limit, limit], color="white", linestyle="--", linewidth=1, alpha=0.5)
    for limit in width_limits[1:3]:          # [1:3] = the second and third number
        ax.plot([limit, limit], [102, 120], color="white", linestyle="--", linewidth=1, alpha=0.5)

    # Count in each zone, with a dark outline so that it can be read on top of the dots.
    for deep in range(3):
        for wide in range(3):
            in_depth = (receptions["x"] >= depth_limits[deep]) & (receptions["x"] < depth_limits[deep + 1])
            in_width = (receptions["y"] >= width_limits[wide]) & (receptions["y"] < width_limits[wide + 1])
            zone = receptions[in_depth & in_width]
            middle_y = 18 + 44 / 3 * (wide + 0.5)
            middle_x = 102 + 6 * (deep + 0.5)
            ax.text(middle_y, middle_x, str(len(zone)), ha="center", va="center", color="white", weight="bold", fontsize=21, zorder=6, path_effects=outline)

    ax.legend(loc="upper center", ncols=2, bbox_to_anchor=(0.5, 0), frameon=False, fontsize=10)
    ax.set_title(f"{reception_titles[number]}  ({len(receptions)})")
    fig.tight_layout()
    fig.savefig(chart_folder + reception_files[number], pil_kwargs=picture_quality)


# ---------- Page 7: block height ----------

# Tables made in build_360.py. low = back line under 36 yards from the own goal, mid = 36 to 45, high = more than 45.
# One pitch for all settled defending and one per scoreline, seen from England's goal at the bottom.
# The band of each block has the colour of its share: brighter = more often.
block_names = ["Low", "Mid", "High"]
block_starts = [0, 36, 45]
block_ends = [36, 45, 120]
text_heights = [18, 40.5, 52.5]
text_sizes = [15, 11, 15]          # the mid band is only 9 yards deep
splits = ["All", "Ahead", "Level", "Behind"]
england_blocks = blocks[blocks["team"] == "England"].set_index("split")
average_blocks = blocks.groupby("split")[["Low_share", "Mid_share", "High_share"]].mean()

# Own half and part of the other half, because a high block can be past the halfway line (60).
block_pitch = VerticalPitch(**pitch_look, line_zorder=2, line_alpha=0.45, pad_top=-42, pad_bottom=2, pad_left=1, pad_right=1)

# Top row = England, bottom row = average of the 24 teams.
row_names = ["England", "Tournament average"]
row_tables = [england_blocks, average_blocks]
fig, axs = plt.subplots(nrows=2, ncols=4, figsize=(7.5, 4.6))
for row in range(2):
    for panel in range(4):
        ax = axs[row][panel]
        block_pitch.draw(ax=ax)
        if row == 0:
            ax.set_title(splits[panel], fontsize=11)
        for number in range(3):
            share = row_tables[row].loc[splits[panel], block_names[number] + "_share"]
            # The colour scale runs from 0 to 100%.
            ax.fill_between([0, 80], block_starts[number], block_ends[number], color=heat_colours(share / 100), zorder=1)
            ax.text(40, text_heights[number], f"{block_names[number]}  {share:.0f}%", ha="center", va="center", color="white", weight="bold", fontsize=text_sizes[number], zorder=6, path_effects=outline)

        # Dashed lines at the limits between the blocks.
        for limit in [36, 45]:
            ax.plot([0, 80], [limit, limit], color="white", linestyle="--", linewidth=1, zorder=5)

    # Name of the row, on the left.
    axs[row][0].text(-7, 38, row_names[row], rotation=90, ha="center", va="center", fontsize=10.5, weight="bold")

fig.suptitle("Block height by scoreline  (share of settled defending, 360 data)", fontsize=12, weight="bold", y=0.975)
fig.subplots_adjust(left=0.05, right=0.99, top=0.86, bottom=0.02, wspace=0.04, hspace=0.05)
fig.savefig(chart_folder + "7a_block_height.jpg", pil_kwargs=picture_quality)

# Share of the opponent's possessions that England end by winning the ball in open play, by block.
fig, ax = plt.subplots(figsize=(7.5, 3.1))
england_regains = block_regains[block_regains["team"] == "England"].set_index("block")
average_regains = block_regains.groupby("block")["share"].mean()
for number in range(3):
    block = ["High", "Mid", "Low"][number]
    england_share = england_regains.loc[block, "share"]
    average_share = average_regains[block]
    ax.barh(number - 0.2, england_share, height=0.38, color=gold)
    ax.barh(number + 0.2, average_share, height=0.38, color=green)
    ax.text(england_share + 0.8, number - 0.2, f"{england_share:.0f}%", va="center", weight="bold", fontsize=11)
    ax.text(average_share + 0.8, number + 0.2, f"{average_share:.0f}%", va="center", fontsize=11)
ax.barh(0, 0, color=gold, label="England")
ax.barh(0, 0, color=green, label="Tournament average")
ax.set_yticks([0, 1, 2], ["High block", "Mid block", "Low block"], fontsize=11)
ax.set_ylim(2.55, -0.55)
ax.set_xlim(0, 75)
ax.set_xticks([])
ax.tick_params(length=0)
ax.spines["bottom"].set_visible(False)
ax.legend(loc="upper center", ncols=2, bbox_to_anchor=(0.45, 0.01), frameon=False, fontsize=10)
ax.set_title("Opponent possessions won back in open play, by block")
fig.tight_layout()
fig.savefig(chart_folder + "7b_block_regains.jpg", pil_kwargs=picture_quality)


# ---------- Page 8: pressing ----------

# PPDA: ranking of the 24 teams, lowest on top, because a low number = presses more. Dashed line = median.
ranking = teams.sort_values("ppda").reset_index(drop=True)
median = ranking["ppda"].median()

fig, ax = plt.subplots(figsize=(7.5, 4.6))
ax.axvline(median, color=line_grey, linestyle="--", linewidth=0.8, zorder=0)
for row in range(24):
    team = ranking.loc[row]
    ax.barh(row, team["ppda"], color=team["colour"])
    ax.text(team["ppda"] + ranking["ppda"].max() * 0.01, row, f"{team['ppda']:.1f}", va="center", fontsize=7.5, weight=team["weight"], zorder=4, bbox=value_box)
ax.text(median, -1.1, f"median {median:.1f}", ha="center", fontsize=8)
ax.set_yticks(ranking.index, ranking["team"], fontsize=8)
ax.set_ylim(23.6, -0.8)
ax.set_xticks([])
ax.set_title("PPDA: opponent passes allowed per defensive action  (low = presses more)", pad=16, fontsize=11)
fig.tight_layout()
fig.savefig(chart_folder + "8a_ppda.jpg", pil_kwargs=picture_quality)

# England's pressures as a heatmap.
# line_zorder=2 draws the lines on top of the colours.
heat_pitch = Pitch(**pitch_look, line_zorder=2)

pressures = events[(events["type"] == "Pressure") & (events["team"] == "England")]

fig, ax = plt.subplots(figsize=(7.5, 5.3))
heat_pitch.draw(ax=ax)
heat_pitch.kdeplot(pressures["x"], pressures["y"], ax=ax, fill=True, levels=60, thresh=0.05, cmap=heat_colours, zorder=0.95)
ax.axvline(60, color="white", linestyle="--", linewidth=1.2)

ax.set_title("Pressures heatmap  (brighter = more pressures, attacking →)")
fig.tight_layout()
fig.savefig(chart_folder + "8b_pressures.jpg", pil_kwargs=picture_quality)


# ---------- Page 10: crosses and goals conceded ----------

cross_pitch = VerticalPitch(**pitch_look, half=True, pad_top=3, pad_bottom=-19)

# One dot where the cross starts (blue) and one where it ends (red).
# Filled = completed, hollow = not completed.
completed_crosses = crosses[crosses["is_completed"]]
other_crosses = crosses[crosses["is_completed"] == False]

fig, ax = plt.subplots(figsize=(7.5, 4.6))
cross_pitch.draw(ax=ax)
cross_pitch.scatter(completed_crosses["x"], completed_crosses["y"], s=48, color=light_blue, edgecolors="white", linewidth=0.7, ax=ax, zorder=5, label="Start, completed")
cross_pitch.scatter(other_crosses["x"], other_crosses["y"], s=42, facecolors="none", edgecolors=light_blue, linewidth=1.4, ax=ax, zorder=3, label="Start, not completed")
cross_pitch.scatter(completed_crosses["end_x"], completed_crosses["end_y"], s=48, color=light_red, edgecolors="white", linewidth=0.7, ax=ax, zorder=6, label="End, completed")
cross_pitch.scatter(other_crosses["end_x"], other_crosses["end_y"], s=42, facecolors="none", edgecolors=light_red, linewidth=1.4, ax=ax, zorder=4, label="End, not completed")

ax.legend(loc="upper center", ncols=4, bbox_to_anchor=(0.5, 0.01), frameon=False, fontsize=9, columnspacing=1.2, handletextpad=0.2)
ax.set_title(f"Crosses against England: start and end  ({len(crosses)} in open play)")
fig.tight_layout()
fig.savefig(chart_folder + "10a_crosses.jpg", pil_kwargs=picture_quality)

# Back line before each goal conceded, from build_360.py. One strip of the pitch per goal, England's goal at the bottom.
# White = shortly before the goal, gold = at the shot. Dashed lines = limits between low, mid and high block.
goal_pitch = VerticalPitch(**pitch_look, line_zorder=1, line_alpha=0.3, pad_top=-56, pad_bottom=0, pad_left=0, pad_right=0)
fig, ax = plt.subplots(figsize=(7.5, 5.3))
goal_pitch.draw(ax=ax)
for limit in [36, 45]:
    ax.plot([0, 80], [limit, limit], color="white", linestyle="--", linewidth=1, alpha=0.7, zorder=2)
for number in range(3):
    ax.text(0.8, [33, 40.5, 57][number], block_names[number], color="white", fontsize=9, weight="bold", va="center", alpha=0.85, zorder=6, path_effects=outline)

for number in range(len(goals_conceded)):
    goal = goals_conceded.loc[number]
    middle = 80 / 6 * (number + 0.5)          # middle of the strip
    before = goal["before"]
    at_shot = goal["at_shot"]
    ax.plot([middle - 5, middle + 5], [at_shot, at_shot], color=gold, linewidth=5, solid_capstyle="round", zorder=5)
    ax.text(middle, at_shot - 2.6, f"{at_shot:.0f}", ha="center", va="center", color=gold, fontsize=13, weight="bold", path_effects=outline, zorder=6)

    timing = "no earlier frame"
    if pd.notna(before):          # notna = there is a value
        timing = f"from {goal['seconds']:.0f} s before"
        ax.plot([middle - 5, middle + 5], [before, before], color="white", linewidth=5, solid_capstyle="round", zorder=5)
        ax.text(middle, before + 2.8, f"{before:.0f}", ha="center", va="center", color="white", fontsize=13, weight="bold", path_effects=outline, zorder=6)
        ax.annotate("", xy=(middle, at_shot + 0.8), xytext=(middle, before - 0.8), arrowprops={"arrowstyle": "-|>", "color": "white", "linewidth": 1.8, "alpha": 0.8}, zorder=4)
    ax.text(middle, 67.4, f"{goal['team']} {goal['minute']}'", ha="center", fontsize=8, weight="bold")
    ax.text(middle, 65, timing, ha="center", fontsize=7.5)

# Empty lines, only for the legend. The white one gets a grey edge.
ax.plot([], [], color="white", linewidth=5, label="Before the goal", path_effects=[effects.withStroke(linewidth=7, foreground=line_grey)])
ax.plot([], [], color=gold, linewidth=5, label="At the shot")
ax.legend(loc="upper center", ncols=2, bbox_to_anchor=(0.5, 0), frameon=False, fontsize=10)
fig.suptitle("England's back line before the 6 goals conceded  (yards from goal, 360 data)", fontsize=12, weight="bold", y=0.98)
fig.subplots_adjust(left=0.02, right=0.98, top=0.86, bottom=0.075)
fig.savefig(chart_folder + "10b_goals_conceded.jpg", pil_kwargs=picture_quality)


print("Saved the charts in outputs/report_charts")
