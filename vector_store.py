
from pathlib import Path
from functools import lru_cache
import chromadb

from sentence_transformers import SentenceTransformer
from ingestion import load_documents, create_chunks


# Configuration
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "vector_db"

MODEL_NAME = "intfloat/multilingual-e5-small"
COLLECTION_NAME = "ionbit_knowledge"


# Load embedding model
@lru_cache(maxsize=1)
def get_model():

    print("[MODEL] Loading embedding model...")

    return SentenceTransformer(
        MODEL_NAME,
        device="cpu"
    )


# Convert documents into vectors
def create_embeddings(texts):

    model = get_model()

    passages = [
        "passage: " + text
        for text in texts
    ]

    embeddings = model.encode(
        passages,
        normalize_embeddings=True,
        show_progress_bar=True,
        batch_size=16
    )

    return embeddings.tolist()


# Connect to ChromaDB
def get_client():

    return chromadb.PersistentClient(
        path=str(DB_PATH)
    )


# Build or update vector database
def build_vector_database():

    print("\n[STEP 1] Loading documents...")

    documents = load_documents()

    print("\n[STEP 2] Creating chunks...")

    chunks = create_chunks(documents)

    if not chunks:

        raise ValueError(
            "No knowledge chunks found."
        )

    print("Total chunks:", len(chunks))

    texts = [
        chunk["text"]
        for chunk in chunks
    ]

    print("\n[STEP 3] Creating embeddings...")

    embeddings = create_embeddings(texts)

    print(
        "Embedding dimensions:",
        len(embeddings[0])
    )

    print("\n[STEP 4] Connecting to ChromaDB...")

    client = get_client()

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=None,
        configuration={
            "hnsw": {
                "space": "cosine"
            }
        }
    )

    ids = [
        chunk["id"]
        for chunk in chunks
    ]

    metadatas = [
        {
            "source": chunk["source"],
            "filename": chunk["filename"],
            "section": chunk["section"],
            "page": chunk["page"]
        }
        for chunk in chunks
    ]

    print("\n[STEP 5] Storing vectors...")

    collection.upsert(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas
    )

    # Remove outdated chunks when re-indexing
    old_ids = collection.get()["ids"]

    stale_ids = list(
        set(old_ids) - set(ids)
    )

    if stale_ids:

        collection.delete(ids=stale_ids)

    print("\n============================")
    print("Vector database created!")
    print("Stored chunks:", collection.count())
    print("Embedding model:", MODEL_NAME)
    print("Database path:", DB_PATH)
    print("============================")


if __name__ == "__main__":

    build_vector_database()
