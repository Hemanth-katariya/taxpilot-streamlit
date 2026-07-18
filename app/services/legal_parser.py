import os
import re
from typing import List, Dict, Any, Optional
from pypdf import PdfReader
from app.models.schemas import RetrievedChunkDTO

def extract_text_from_file(file_path: str) -> str:
    """
    Extract raw text from TXT or PDF file.
    """
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        reader = PdfReader(file_path)
        text_parts = []
        for page in reader.pages:
            t = page.extract_text()
            if t:
                text_parts.append(t)
        return "\n".join(text_parts)
    elif ext == ".txt":
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    else:
        raise ValueError(f"Unsupported file format: {ext}")


def parse_legal_structure(text: str, default_source_type: str = "Act") -> List[Dict[str, Any]]:
    """
    Parse GST legal documents by exact structure (Section/Sub-section/Rule/Notification boundaries).
    Ensures provisions are NEVER split mid-clause.
    Extracts metadata: source_type, section_number, title, effective_date, status, superseded_by.
    """
    chunks = []
    
    # Global document metadata headers if present at top
    doc_source_type = default_source_type
    doc_effective_date = "2017-07-01"
    doc_act_name = "Central Goods and Services Tax Act, 2017"
    if default_source_type == "Book":
        doc_act_name = "Handbook of GST Law and Procedures"

    lines = text.splitlines()
    header_block = []
    idx = 0
    while idx < len(lines) and (lines[idx].startswith("Act:") or lines[idx].startswith("Source Type:") or lines[idx].startswith("Effective Date:") or not lines[idx].strip()):
        line = lines[idx].strip()
        if line.startswith("Act:"):
            doc_act_name = line.split(":", 1)[1].strip()
        elif line.startswith("Source Type:"):
            doc_source_type = line.split(":", 1)[1].strip()
        elif line.startswith("Effective Date:"):
            doc_effective_date = line.split(":", 1)[1].strip()
        idx += 1

    # Split remaining content by separator '---' or double blank lines between major provisions if '---' is used
    body_text = "\n".join(lines[idx:])
    if "---" in body_text:
        raw_sections = [s.strip() for s in body_text.split("---") if s.strip()]
    else:
        # Split by regex headers like Section X or Rule Y or Notification No.
        raw_sections = re.split(r'\n(?=(?:Section\s+\d+|Rule\s+\d+|Notification\s+No\.?))', body_text)
        raw_sections = [s.strip() for s in raw_sections if s.strip()]

    for sec_block in raw_sections:
        sec_lines = sec_block.splitlines()
        section_number = ""
        title = None
        status = "in_force"
        superseded_by = None
        effective_date = doc_effective_date
        source_type = doc_source_type

        content_lines = []
        for line in sec_lines:
            l = line.strip()
            if not l:
                continue
            if not section_number and (l.startswith("Section ") or l.startswith("Rule ") or l.startswith("Notification ")):
                section_number = l
            elif l.startswith("Title:"):
                title = l.split(":", 1)[1].strip()
            elif l.startswith("Status:"):
                status = l.split(":", 1)[1].strip()
            elif l.startswith("Superseded By:"):
                superseded_by = l.split(":", 1)[1].strip()
            elif l.startswith("Effective Date:"):
                effective_date = l.split(":", 1)[1].strip()
            elif l.startswith("Section Number:"):
                section_number = l.split(":", 1)[1].strip()
            else:
                content_lines.append(l)

        if not section_number:
            # Fallback if no clear section header found
            section_number = "General Provision"

        # Check if the content lines are broken down into Sub-sections / Sub-rules
        # e.g., "Sub-section (1): ..." or "Sub-rule (1): ..."
        full_content = "\n".join(content_lines)
        sub_splits = re.split(r'\n(?=(?:Sub-section\s*\(\d+[A-Z]*\)|Sub-rule\s*\(\d+[A-Z]*\)))', full_content)
        sub_splits = [s.strip() for s in sub_splits if s.strip()]

        if len(sub_splits) <= 1:
            # Single unified provision or chunk
            cleaned_content = full_content.strip()
            if not cleaned_content:
                continue
            chunk_id = generate_chunk_id(doc_act_name, section_number, None)
            chunks.append({
                "chunk_id": chunk_id,
                "source_type": source_type,
                "section_number": section_number,
                "title": title,
                "content": f"{section_number} - {title if title else ''}\n{cleaned_content}",
                "effective_date": effective_date,
                "status": status,
                "superseded_by": superseded_by
            })
        else:
            # Multiple sub-provisions inside this section
            for sub_text in sub_splits:
                sub_match = re.match(r'^(Sub-(?:section|rule)\s*\([0-9A-Z]+\))(?::)?\s*(.*)', sub_text, re.DOTALL)
                if sub_match:
                    sub_prefix = sub_match.group(1).strip()
                    sub_body = sub_match.group(2).strip()
                    chunk_id = generate_chunk_id(doc_act_name, section_number, sub_prefix)
                    # For clarity and context without splitting mid-clause, include section number and title
                    content_str = f"{section_number} ({sub_prefix}) - {title if title else ''}\n{sub_text}"
                    chunks.append({
                        "chunk_id": chunk_id,
                        "source_type": source_type,
                        "section_number": f"{section_number} {sub_prefix}",
                        "title": title,
                        "content": content_str,
                        "effective_date": effective_date,
                        "status": status,
                        "superseded_by": superseded_by
                    })
                else:
                    chunk_id = generate_chunk_id(doc_act_name, section_number, str(len(chunks)+1))
                    chunks.append({
                        "chunk_id": chunk_id,
                        "source_type": source_type,
                        "section_number": section_number,
                        "title": title,
                        "content": f"{section_number} - {title if title else ''}\n{sub_text}",
                        "effective_date": effective_date,
                        "status": status,
                        "superseded_by": superseded_by
                    })

    return deduplicate_chunk_ids(chunks)


def generate_chunk_id(act_name: str, section_str: str, sub_str: Optional[str] = None) -> str:
    """
    Generate clean deterministic chunk ID based on legal hierarchy.
    """
    base = re.sub(r'[^A-Za-z0-9]+', '_', act_name).strip('_').upper()
    sec = re.sub(r'[^A-Za-z0-9]+', '_', section_str).strip('_').upper()
    if sub_str:
        sub = re.sub(r'[^A-Za-z0-9]+', '_', sub_str).strip('_').upper()
        return f"{base}_{sec}_{sub}"
    return f"{base}_{sec}"


def deduplicate_chunk_ids(chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen = set()
    counts = {}
    for c in chunks:
        base = c["chunk_id"]
        cand = base
        while cand in seen:
            counts[base] = counts.get(base, 1) + 1
            cand = f"{base}_{counts[base]}"
        seen.add(cand)
        c["chunk_id"] = cand
    return chunks


def parse_directory(dir_path: str) -> List[Dict[str, Any]]:
    """
    Parse all files (.txt and .pdf) in a given directory into legal structure chunks.
    """
    all_chunks = []
    if not os.path.exists(dir_path):
        return all_chunks

    for filename in sorted(os.listdir(dir_path)):
        file_path = os.path.join(dir_path, filename)
        if os.path.isfile(file_path) and (filename.endswith(".txt") or filename.endswith(".pdf")):
            text = extract_text_from_file(file_path)
            stype = "Book" if ("handbook" in filename.lower() or "book" in filename.lower()) else ("Notification" if "notification" in filename.lower() else ("Rule" if "rule" in filename.lower() else "Act"))
            file_chunks = parse_legal_structure(text, default_source_type=stype)
            all_chunks.extend(file_chunks)

    return deduplicate_chunk_ids(all_chunks)
