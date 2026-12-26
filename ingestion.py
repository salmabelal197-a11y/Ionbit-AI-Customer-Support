
from pathlib import Path
import re
import pymupdf as fitz

# Configuration
BASE_DIR = Path(__file__).resolve().parent
KNOWLEDGE_DIR = BASE_DIR / "knowledge"

CHUNK_SIZE = 700
CHUNK_OVERLAP = 100


# Document names
SOURCE_NAMES = {
    "services.md": "دليل الخدمات",
    "cancellation_policy.md": "سياسة الإلغاء والاسترداد",
    "warranty_policy.pdf": "سياسة الضمان والدعم الفني",
    "faq.md": "الأسئلة الشائعة",
    "company_info.md": "معلومات الشركة"
}


# Read PDF documents
def read_pdf(file_path):

    documents = []

    with fitz.open(file_path) as pdf:

        for page_number, page in enumerate(pdf, start=1):

            text = page.get_text().strip()

            if text:
                documents.append({
                    "text": text,
                    "source": SOURCE_NAMES.get(
                        file_path.name, file_path.stem
                    ),
                    "filename": file_path.name,
                    "section": f"صفحة {page_number}",
                    "page": page_number
                })

    return documents


# Read Markdown and TXT documents
def read_text_file(file_path):

    text = file_path.read_text(encoding="utf-8-sig")

    documents = []
    section = "المقدمة"
    lines = []

    def save_section():

        content = "\n".join(lines).strip()

        if content:

            documents.append({
                "text": section + "\n" + content,
                "source": SOURCE_NAMES.get(
                    file_path.name, file_path.stem
                ),
                "filename": file_path.name,
                "section": section,
                "page": 0
            })

    for line in text.splitlines():

        if re.match(r"^#{1,6}\s+", line):

            save_section()

            section = line.lstrip("#").strip()
            lines = []

        else:

            lines.append(line)

    save_section()

    return documents


# Load all supported documents
def load_documents():

    documents = []

    if not KNOWLEDGE_DIR.exists():

        raise FileNotFoundError(
            "Knowledge folder was not found."
        )

    for file_path in sorted(KNOWLEDGE_DIR.iterdir()):

        if not file_path.is_file():
            continue

        extension = file_path.suffix.lower()

        if extension == ".pdf":

            extracted = read_pdf(file_path)

        elif extension in (".md", ".txt"):

            extracted = read_text_file(file_path)

        else:

            continue

        documents.extend(extracted)

        print(
            f"[LOADED] {file_path.name} "
            f"- {len(extracted)} sections/pages"
        )

    return documents


# Split text into overlapping chunks
def split_text(
    text,
    chunk_size=CHUNK_SIZE,
    overlap=CHUNK_OVERLAP
):

    if not 0 <= overlap < chunk_size:
        raise ValueError("Invalid chunk overlap")

    text = re.sub(r"\s+", " ", text).strip()

    chunks = []
    start = 0

    while start < len(text):

        end = min(start + chunk_size, len(text))

        if end < len(text):

            boundary = text.rfind(
                " ", start + chunk_size // 2, end
            )

            if boundary > start + overlap:
                end = boundary

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = end - overlap

    return chunks


# Create chunks with source metadata
def create_chunks(documents):

    result = []

    for document in documents:

        chunks = split_text(document["text"])

        for chunk in chunks:

            result.append({
                "id": f"chunk_{len(result) + 1}",
                "text": chunk,
                "source": document["source"],
                "filename": document["filename"],
                "section": document["section"],
                "page": document["page"]
            })

    return result


# Test ingestion
if __name__ == "__main__":

    documents = load_documents()

    chunks = create_chunks(documents)

    print("\nTotal sections/pages:", len(documents))
    print("Total chunks:", len(chunks))

    print("\n----- Sample chunks -----")

    for chunk in chunks[:3]:

        print("\nID:", chunk["id"])
        print("Source:", chunk["source"])
        print("Section:", chunk["section"])
        print("Length:", len(chunk["text"]))
        print("Text:", chunk["text"])

    print("\n----- PDF sample -----")

    for chunk in chunks:

        if chunk["filename"].endswith(".pdf"):

            print("Source:", chunk["source"])
            print("Page:", chunk["page"])
            print("Text:", chunk["text"])
            break

    print("\nIngestion completed!")
