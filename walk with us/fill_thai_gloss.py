from pathlib import Path
from datetime import datetime
from time import sleep
import json
import re
import urllib.parse
import urllib.request

from bs4 import BeautifulSoup, Tag
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment


INPUT_FILE = Path.home() / "Downloads" / "southern_thai_merged.xlsx"
OUTPUT_FILE = Path.home() / "Downloads" / "southern_thai_merged_with_thai_gloss.xlsx"

WIKTIONARY_API = "https://th.wiktionary.org/w/api.php"
USER_AGENT = "SouthernThaiDatasetGlossFetcher/1.0"


def get_header_map(sheet, max_rows=10):
    """หาแถวหัวตารางและสร้างแผนที่ชื่อคอลัมน์ -> หมายเลขคอลัมน์"""
    for row_number in range(1, max_rows + 1):
        headers = {
            str(cell.value).strip(): cell.column
            for cell in sheet[row_number]
            if cell.value is not None
        }

        if "southern_thai_term" in headers:
            return row_number, headers

    raise ValueError("ไม่พบคอลัมน์ southern_thai_term")


def clean_text(text):
    text = re.sub(r"\[\d+\]", "", text)      # ตัดเลขอ้างอิง เช่น [1]
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def fetch_standard_thai_gloss(term):
    """
    คืนค่า gloss ที่อยู่ภายใต้หมวด 'ภาษาปักษ์ใต้'
    หรือคืนค่าว่างหากไม่พบ
    """
    params = {
        "action": "parse",
        "page": term,
        "prop": "text",
        "format": "json",
    }

    url = f"{WIKTIONARY_API}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))

        html = data["parse"]["text"]["*"]
    except Exception as error:
        return "", f"api_error: {type(error).__name__}"

    soup = BeautifulSoup(html, "html.parser")

    southern_heading = None
    for heading in soup.select(".mw-heading2"):
        if heading.get_text(" ", strip=True) == "ภาษาปักษ์ใต้":
            southern_heading = heading
            break

    if southern_heading is None:
        return "", "southern_thai_section_not_found"

    # อ่านเฉพาะเนื้อหาหลังหัวข้อ "ภาษาปักษ์ใต้"
    # และหยุดเมื่อเจอหัวข้อภาษาใหม่ระดับเดียวกัน
    definitions = []

    for sibling in southern_heading.next_siblings:
        if not isinstance(sibling, Tag):
            continue

        classes = sibling.get("class", [])

        if "mw-heading2" in classes:
            break

        if sibling.name == "ol":
            for item in sibling.find_all("li", recursive=False):
                text = clean_text(item.get_text(" ", strip=True))
                if text:
                    definitions.append(text)

    if not definitions:
        return "", "definition_not_found"

    return "; ".join(definitions), "found"


workbook = load_workbook(INPUT_FILE)

if "All Terms" not in workbook.sheetnames:
    raise ValueError("ไม่พบชีต All Terms ในไฟล์")

sheet = workbook["All Terms"]
header_row, headers = get_header_map(sheet)

# เพิ่มคอลัมน์ตรวจสอบแหล่งที่มา ถ้ายังไม่มี
new_columns = ["source_page_url", "gloss_status", "gloss_retrieved_at"]

for column_name in new_columns:
    if column_name not in headers:
        new_column = sheet.max_column + 1
        sheet.cell(header_row, new_column, column_name)

        header_cell = sheet.cell(header_row, new_column)
        header_cell.font = Font(bold=True, color="FFFFFF")
        header_cell.fill = PatternFill("solid", fgColor="1F4E78")
        header_cell.alignment = Alignment(horizontal="center")

        headers[column_name] = new_column

term_col = headers["southern_thai_term"]
gloss_col = headers["standard_thai_gloss"]
source_col = headers.get("source_url")
page_url_col = headers["source_page_url"]
status_col = headers["gloss_status"]
retrieved_col = headers["gloss_retrieved_at"]

log_rows = []
updated_count = 0

for row in range(header_row + 1, sheet.max_row + 1):
    term = sheet.cell(row, term_col).value
    existing_gloss = sheet.cell(row, gloss_col).value
    source_url = sheet.cell(row, source_col).value if source_col else ""

    term = str(term).strip() if term else ""
    existing_gloss = str(existing_gloss).strip() if existing_gloss else ""
    source_url = str(source_url).strip() if source_url else ""

    # ไม่ทับ gloss ที่มีอยู่แล้ว และดึงเฉพาะแถวจาก Wiktionary
    if not term or existing_gloss or "th.wiktionary.org" not in source_url:
        continue

    page_url = "https://th.wiktionary.org/wiki/" + urllib.parse.quote(term)
    gloss, status = fetch_standard_thai_gloss(term)

    sheet.cell(row, page_url_col, page_url)
    sheet.cell(row, status_col, status)
    sheet.cell(
        row,
        retrieved_col,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )

    if gloss:
        sheet.cell(row, gloss_col, gloss)
        updated_count += 1

    log_rows.append([term, gloss, status, page_url])

    # ลดโอกาสโดนจำกัดการเรียก API
    sleep(0.4)

# สร้าง log สำหรับคำที่หา gloss ไม่พบ
if "Gloss Fetch Log" in workbook.sheetnames:
    del workbook["Gloss Fetch Log"]

log_sheet = workbook.create_sheet("Gloss Fetch Log")
log_sheet.append(["southern_thai_term", "standard_thai_gloss", "status", "source_page_url"])

for row in log_rows:
    log_sheet.append(row)

for cell in log_sheet[1]:
    cell.font = Font(bold=True, color="FFFFFF")
    cell.fill = PatternFill("solid", fgColor="1F4E78")
    cell.alignment = Alignment(horizontal="center")

log_sheet.freeze_panes = "A2"
log_sheet.auto_filter.ref = log_sheet.dimensions

for column in log_sheet.columns:
    max_length = max(len(str(cell.value or "")) for cell in column)
    log_sheet.column_dimensions[column[0].column_letter].width = min(max_length + 2, 50)

workbook.save(OUTPUT_FILE)

print(f"เสร็จแล้ว: {OUTPUT_FILE}")
print(f"เติม standard_thai_gloss สำเร็จ: {updated_count} รายการ")
print(f"ดูรายการที่ดึงไม่สำเร็จได้ในชีต: Gloss Fetch Log")