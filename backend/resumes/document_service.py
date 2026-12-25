import io
import re
import zipfile

import fitz
from docx import Document

from backend.resumes.taxonomy import SKILLS, SOFT_SKILLS

MAX_UPLOAD_BYTES = 5 * 1024 * 1024


def validate_document(filename, mime_type, content):
    name = (filename or "").strip().lower()
    extension = name.rsplit(".", 1)[-1] if "." in name else ""

    if len(content) > MAX_UPLOAD_BYTES:
        raise ValueError("File exceeds the 5 MB size limit.")
    if extension not in {"pdf", "docx"}:
        raise ValueError("Only PDF and DOCX files are supported.")

    if extension == "pdf":
        if mime_type not in {"application/pdf", "application/x-pdf"}:
            raise ValueError("The PDF MIME type is invalid.")
        if not content.startswith(b"%PDF-"):
            raise ValueError("The file signature does not match a PDF.")
    else:
        if mime_type not in {
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/octet-stream",
        }:
            raise ValueError("The DOCX MIME type is invalid.")
        if not content.startswith(b"PK\x03\x04"):
            raise ValueError("The file signature does not match a DOCX.")
        if not zipfile.is_zipfile(io.BytesIO(content)):
            raise ValueError("The DOCX archive is invalid.")
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            if "[Content_Types].xml" not in archive.namelist():
                raise ValueError("The DOCX package is invalid.")


def extract_pdf(content):
    text_parts = []
    warnings = []
    with fitz.open(stream=content, filetype="pdf") as document:
        if document.is_encrypted:
            raise ValueError("The PDF is encrypted and cannot be read.")
        for page in document:
            text_parts.append(page.get_text("text"))
    text = "\n".join(text_parts).strip()
    if not text:
        warnings.append("The PDF appears scanned or contains no extractable text.")
    return text, warnings


def extract_docx(content):
    document = Document(io.BytesIO(content))
    paragraphs = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            paragraphs.append(" | ".join(cell.text for cell in row.cells))
    return "\n".join(paragraphs).strip(), []


def find_matches(text, candidates):
    lowered = text.lower()
    matches = []
    for candidate in candidates:
        escaped = re.escape(candidate.lower())
        if re.search(r"(?<![a-z0-9])" + escaped + r"(?![a-z0-9])", lowered):
            matches.append(candidate)
    return sorted(set(matches), key=str.lower)


def find_sections(text):
    section_names = (
        "education", "experience", "work experience", "employment",
        "projects", "certifications", "professional summary", "summary",
        "skills", "technical skills",
    )
    found = {}
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in lines:
        normalized = re.sub(r"[^a-z ]", "", line.lower()).strip()
        if normalized in section_names and normalized not in found:
            found[normalized] = line
    return sorted(set(found))


def extract_structured_data(content, filename, mime_type):
    validate_document(filename, mime_type, content)
    if filename.lower().endswith(".pdf"):
        text, warnings = extract_pdf(content)
    else:
        text, warnings = extract_docx(content)

    if not text:
        return {
            "_extracted_text": text,
            "name": None,
            "email": None,
            "phone": None,
            "skills": [],
            "soft_skills": [],
            "education": [],
            "experience": [],
            "certifications": [],
            "projects": [],
            "sections": [],
            "extraction_warnings": warnings or ["No readable text was extracted."],
        }

    email_match = re.search(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", text, re.I)
    phone_match = re.search(r"(?:\+?\d{1,3}[ -]?)?(?:\(?\d{2,4}\)?[ -]?)\d{3,4}[ -]?\d{3,4}", text)

    skills = []
    for category_skills in SKILLS.values():
        skills.extend(find_matches(text, category_skills))

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    name = lines[0][:120] if lines else None
    if name and ("@" in name or re.search(r"\d", name)):
        name = None

    return {
        "_extracted_text": text,
        "name": name,
        "email": email_match.group(0) if email_match else None,
        "phone": phone_match.group(0).strip() if phone_match else None,
        "skills": sorted(set(skills), key=str.lower),
        "soft_skills": find_matches(text, SOFT_SKILLS),
        "education": [],
        "experience": [],
        "certifications": [],
        "projects": [],
        "sections": find_sections(text),
        "extraction_warnings": warnings,
    }
