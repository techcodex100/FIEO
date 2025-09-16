import io
import re
import pdfplumber
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse

app = FastAPI(title="Certificate of Origin (FIEO) Extractor")

FIELD_PATTERNS = {
    "exporter": r"(ABC Textiles[\s\S]+?India\.)",
    "consignee": r"(XYZ Imports[\s\S]+?Sri Lanka\.)",
    "exporter_code": r"\b(\d{13})\b",
    "transport_route": r"(Mumbai\s+OCEAN\s+Dubai)",
    "marks_container_no": r"(?:Marks(?: and numbers)?(?: of)?\s*)([A-Z0-9/\-]+)",
    "description_of_goods": r"(?:Description\s*of\s*Goods\s*:?\s*)?([A-Za-z ]+(?:Cotton|Fabric|Garments|Textile).*)",
    "origin_criterion": r"(?:Origin\s*Criterion\s*:?\s*)?(Wholly\s*produced.*India)",
    "gross_weight": r"(\d{2,5}\s*Kgs?)",
    "invoice_number": r"(INV/[A-Z]{3}/\d{4}/\d+)",
    "invoice_date": r"(?:Date|Dated)\s*[:\-]?\s*(\d{1,2}[./-]\d{1,2}[./-]\d{4})",
    "certificate_place_date": r"(Mumbai,\s*\d{1,2}\.\d{1,2}\.\d{4})",
}
def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    text = ""
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            text += page.extract_text() or ""
    return text.strip()

def extract_form_data(file_bytes: bytes, filename: str):
    if not filename.lower().endswith(".pdf"):
        return {"error": "Only PDF supported for now"}

    full_text = extract_text_from_pdf(file_bytes)
    normalized_text = re.sub(r"\s+", " ", full_text)

    extracted_data = {}
    for field, pattern in FIELD_PATTERNS.items():
        match = re.search(pattern, normalized_text, re.IGNORECASE)
        if match:
            extracted_data[field] = match.group(1).strip()
        else:
            extracted_data[field] = "Not Found"

    return extracted_data

@app.post("/extract-form/")
async def extract_form(file: UploadFile = File(...)):
    file_bytes = await file.read()
    extracted_data = extract_form_data(file_bytes, file.filename)
    return JSONResponse(content=extracted_data)
