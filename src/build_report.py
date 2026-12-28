# Step 6: put the charts and tables in a Word document, outputs/report_visuals.docx. No written text.
# Also saves outputs/report_numbers.csv: every number quoted in the finished report, by name.
# The finished report is outputs/england_pre_match_report.pdf. This script does not change it.

import pandas as pd                                 # tables
from docx import Document                           # Word documents
from docx.enum.text import WD_ALIGN_PARAGRAPH       # left, centre or right
from docx.shared import Inches, Pt                  # sizes: inches and points


# ---------- Load the numbers ----------

# Two tables with the same columns: from build_numbers.py and from build_360.py.
facts_events = pd.read_parquet("data/tables/facts.parquet")
facts_360 = pd.read_parquet("data/tables/facts_360.parquet")
facts_table = pd.concat([facts_events, facts_360])
facts_table.to_csv("outputs/report_numbers.csv", index=False)

facts = facts_table.set_index("name")["value"]          # facts["sum_goals"] gives the value


# ---------- Start the document ----------

document = Document()

# US Letter with narrow margins, so that two charts fit on a page.
section = document.sections[0]
section.page_width = Inches(8.5)
section.page_height = Inches(11)
section.left_margin = Inches(0.75)
section.right_margin = Inches(0.75)
section.top_margin = Inches(0.5)
section.bottom_margin = Inches(0.5)

# Small space between the charts.
document.styles["Normal"].font.name = "Arial"
document.styles["Normal"].font.size = Pt(10)
document.styles["Normal"].paragraph_format.space_after = Pt(4)


# ---------- Page 1: summary table ----------

# Name of the row, and the name of the number in facts.
summary_rows = [
    ["Goals scored", "sum_goals"],
    ["Goals conceded", "sum_goals_against"],
    ["Expected goals (xG) created", "sum_xg"],
    ["Expected goals (xG) conceded", "sum_xg_against"],
    ["Shots taken", "sum_shots"],
    ["Shots conceded", "sum_shots_against"],
    ["Shots on target", "sum_on_target"],
    ["Shots on target conceded", "sum_on_target_against"],
    ["Set-piece xG created", "sum_set_piece_xg"],
    ["Set-piece xG conceded", "sum_set_piece_xg_against"],
    ["Passes received in the box", "sum_box"],
    ["Passes received in the box, conceded", "sum_box_against"],
    ["Yellow cards", "sum_yellows"],
]

table = document.add_table(rows=1, cols=4)
table.style = "Table Grid"
heading = table.rows[0].cells
heading[1].text = "England total"
heading[2].text = "England per 90"
heading[3].text = "Tournament average per 90"

for label, name in summary_rows:
    cells = table.add_row().cells
    cells[0].text = label
    cells[1].text = facts[name]
    cells[2].text = facts[name + "_per90"]
    cells[3].text = facts[name + "_average"]


# ---------- The charts, page by page ----------

pages = [
    ["2a_goal_kicks.jpg", "2b_passes_per_possession.jpg"],
    ["3a_line_breaking.jpg"],
    ["4a_progressive_passes.jpg", "4b_progressive_carries.jpg"],
    ["5a_entries.jpg", "5b_box_receptions.jpg"],
    ["6a_block_height.jpg", "6b_block_regains.jpg"],
    ["7a_ppda.jpg", "7b_pressures.jpg"],
    ["8a_entries_conceded.jpg", "8b_box_receptions_conceded.jpg"],
    ["9a_crosses.jpg", "9b_crosses_ranking.jpg"],
    ["10a_set_piece_xg_created.jpg", "10b_landing_spots.jpg"],
]
channels = ["Left wing", "Left half-space", "Centre", "Right half-space", "Right wing"]

for page in pages:
    document.add_page_break()
    for chart in page:
        document.add_picture("outputs/report_charts/" + chart, width=Inches(6.8))

        # The two entries charts have a table below them: entries and xG of each channel.
        # The names in facts start with "for" (by England) or "against" (against England).
        if chart == "5a_entries.jpg" or chart == "8a_entries_conceded.jpg":
            direction = "for"
            if chart == "8a_entries_conceded.jpg":
                direction = "against"

            table = document.add_table(rows=3, cols=5)
            table.style = "Table Grid"
            for column in range(5):
                channel = channels[column]
                name = direction + "_" + channel.lower().replace(" ", "_").replace("-", "_")
                table.cell(0, column).text = channel
                table.cell(1, column).text = facts[name + "_count"] + " (" + facts[name + "_percent"] + "%)"
                table.cell(2, column).text = facts[name + "_xg"] + " xG"


# ---------- Layout of the tables, and save ----------

for table in document.tables:
    for row_number in range(len(table.rows)):
        for column_number in range(len(table.columns)):
            paragraph = table.cell(row_number, column_number).paragraphs[0]

            # Numbers in the middle, the row names of the summary table on the left.
            if column_number > 0 or table.cell(0, 0).text != "":
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

            # First row in bold.
            if row_number == 0:
                for run in paragraph.runs:
                    run.bold = True

document.save("outputs/report_visuals.docx")
print("Saved outputs/report_visuals.docx")
