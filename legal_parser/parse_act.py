import fitz
import re
import json

# ---------- Step 1: Extract layout-aware blocks ----------
def extract_blocks(pdf_path):
    doc = fitz.open(pdf_path)
    blocks = []

    for page_no, page in enumerate(doc):
        for block in page.get_text("dict")["blocks"]:
            if "lines" not in block:
                continue

            for line in block["lines"]:
                text = " ".join(span["text"] for span in line["spans"]).strip()
                if not text:
                    continue

                font_size = max(span["size"] for span in line["spans"])

                blocks.append({
                    "text": text,
                    "font_size": font_size,
                    "page": page_no + 1
                })
    return blocks


# ---------- Step 2: Classify text ----------
def classify_block(text, font_size):
    if re.match(r"^CHAPTER\s+[IVXLC]+", text):
        return "CHAPTER"
    if re.match(r"^Section\s+\d+[A-Z]?\.", text):
        return "SECTION"
    if re.match(r"^\(\d+[A-Z]?\)", text):
        return "SUBSECTION"
    if re.match(r"^\([a-z]\)", text):
        return "CLAUSE"
    if font_size >= 13 and text.isupper():
        return "HEADING"
    return "TEXT"


# ---------- Step 3: Build structured JSON ----------
def build_act_json(blocks):
    act = {
        "Act Title": "",
        "Act ID": "",
        "Enactment Date": "",
        "Act Definition": {},
        "Parts": {}
    }

    current_chapter = None
    current_section = None
    chapter_id = -1
    para_id = 0

    for block in blocks:
        text = block["text"]
        kind = classify_block(text, block["font_size"])

        if not act["Act Title"] and "ACT" in text.upper():
            act["Act Title"] = text
            continue

        if re.search(r"\[\d{1,2}.*?\d{4}\]", text) and not act["Enactment Date"]:
            act["Enactment Date"] = text
            continue

        if kind == "CHAPTER":
            chapter_id += 1
            current_chapter = str(chapter_id)
            act["Parts"][current_chapter] = {
                "ID": text,
                "Name": "",
                "Sections": {}
            }
            current_section = None
            continue

        if kind == "HEADING" and current_chapter is not None:
            if act["Parts"][current_chapter]["Name"] == "":
                act["Parts"][current_chapter]["Name"] = text
            continue

        if kind == "SECTION":
            current_section = text
            para_id = 0
            act["Parts"][current_chapter]["Sections"][current_section] = {
                "heading": "",
                "paragraphs": {}
            }
            continue

        if current_section:
            sec = act["Parts"][current_chapter]["Sections"][current_section]

            if kind == "TEXT":
                if sec["heading"] == "":
                    sec["heading"] = text
                else:
                    sec["paragraphs"][str(para_id)] = text
                    para_id += 1

            if kind == "SUBSECTION":
                sec["paragraphs"][str(para_id)] = {
                    "text": text,
                    "contains": {}
                }
                para_id += 1

            if kind == "CLAUSE":
                last = sec["paragraphs"].get(str(para_id - 1))
                if isinstance(last, dict):
                    idx = str(len(last["contains"]))
                    last["contains"][idx] = text

    return act


# ---------- Step 4: Run ----------
if __name__ == "__main__":
    pdf_file = "A2017_23.pdf"
    blocks = extract_blocks(pdf_file)
    act_json = build_act_json(blocks)

    with open("iiit_act.json", "w", encoding="utf-8") as f:
        json.dump(act_json, f, indent=2, ensure_ascii=False)

    print("✅ Act parsed successfully → iiit_act.json")
