from pathlib import Path
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

downloads = Path.home() / "Downloads"

file_a = downloads / "southern_thai_words_dataset (1).xlsx"
file_b = downloads / "southern_thai_words_dataset.xlsx"
output_file = downloads / "southern_thai_merged.xlsx"

# Header อยู่บรรทัดที่ 6 ในไฟล์ต้นทาง
HEADER_ROW = 5  # pandas นับจาก 0

def read_sheet(path, sheet_name):
    return pd.read_excel(path, sheet_name=sheet_name, header=HEADER_ROW)

def clean_text(value):
    if pd.isna(value):
        return ""
    return str(value).strip()

# อ่านคำกริยาจากทั้งสองไฟล์
verbs_a = read_sheet(file_a, "Southern Thai Words")
verbs_b = read_sheet(file_b, "Southern Thai Words")

# อ่านชุดคำ/วลีรายวันจากไฟล์ที่มีชีตนี้
daily = read_sheet(file_a, "Daily Expressions")

# ปรับชื่อคอลัมน์ให้เป็นรูปแบบเดียวกัน
verbs = pd.concat([verbs_a, verbs_b], ignore_index=True)
verbs = verbs.rename(columns={
    "standard_thai_equivalent": "standard_thai_gloss",
    "license": "license_or_note",
})

for column in ["standard_thai_gloss", "english_gloss", "part_of_speech"]:
    if column not in verbs.columns:
        verbs[column] = ""

verbs["record_type"] = "verb"
verbs["source_workbook"] = verbs.apply(
    lambda row: "southern_thai_words_dataset", axis=1
)

daily["part_of_speech"] = ""
daily["english_gloss"] = ""
daily["source_workbook"] = "southern_thai_words_dataset (1)"

# ใช้เฉพาะคอลัมน์ที่ต้องการ
columns = [
    "southern_thai_term",
    "standard_thai_gloss",
    "english_gloss",
    "part_of_speech",
    "record_type",
    "source_name",
    "source_url",
    "license_or_note",
    "retrieved_date",
    "source_workbook",
]

for frame in [verbs, daily]:
    for column in columns:
        if column not in frame.columns:
            frame[column] = ""

combined = pd.concat(
    [verbs[columns], daily[columns]],
    ignore_index=True
)

# ล้างช่องว่างและกันคำซ้ำ โดยเก็บรายการแรกไว้
combined["southern_thai_term"] = combined["southern_thai_term"].map(clean_text)
combined = combined[combined["southern_thai_term"] != ""].copy()

duplicates = combined[
    combined.duplicated(subset=["southern_thai_term"], keep=False)
].sort_values("southern_thai_term")

combined = combined.drop_duplicates(
    subset=["southern_thai_term"],
    keep="first"
).reset_index(drop=True)

# สร้างรหัสใหม่
combined.insert(
    0,
    "entry_id",
    [f"pak_tai_{i:04d}" for i in range(1, len(combined) + 1)]
)

# บันทึกไฟล์ใหม่ โดยไม่แตะไฟล์ต้นฉบับ
with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
    combined.to_excel(writer, sheet_name="All Terms", index=False)
    duplicates.to_excel(writer, sheet_name="Duplicate Log", index=False)

# จัดรูปแบบพื้นฐาน
workbook = load_workbook(output_file)

for sheet_name in workbook.sheetnames:
    sheet = workbook[sheet_name]
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions

    header_fill = PatternFill("solid", fgColor="1F4E78")
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for column_cells in sheet.columns:
        width = min(
            max(len(str(cell.value or "")) for cell in column_cells) + 2,
            45
        )
        sheet.column_dimensions[
            get_column_letter(column_cells[0].column)
        ].width = width

workbook.save(output_file)

print(f"รวมข้อมูลสำเร็จ: {output_file}")
print(f"จำนวนคำ/วลีไม่ซ้ำ: {len(combined)}")
print(f"รายการที่ซ้ำก่อนรวม: {len(duplicates)}")