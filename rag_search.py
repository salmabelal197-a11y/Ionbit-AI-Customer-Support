
from vector_store import (
    get_model,
    get_client,
    COLLECTION_NAME
)


# Initial similarity threshold
MIN_SIMILARITY = 0.78


def search_knowledge_base(
    query: str,
    top_k: int = 4
) -> dict:

    """Search company knowledge documents using semantic similarity."""

    if not query.strip():

        return {
            "success": False,
            "message": "يرجى إدخال سؤال واضح"
        }

    try:

        print("\n[RAG SEARCH]")
        print("[QUERY]", query)

        # Load embedding model
        model = get_model()

        # Convert question into a vector
        query_embedding = model.encode(
            ["query: " + query],
            normalize_embeddings=True
        ).tolist()

        # Connect to the vector database
        client = get_client()

        collection = client.get_collection(
            name=COLLECTION_NAME,
            embedding_function=None
        )

        count = collection.count()

        if count == 0:

            return {
                "success": False,
                "message": "قاعدة المعرفة فارغة"
            }

        top_k = min(max(1, top_k), 10, count)

        # Semantic search
        results = collection.query(
            query_embeddings=query_embedding,
            n_results=top_k,
            include=[
                "documents",
                "metadatas",
                "distances"
            ]
        )

        retrieved_chunks = []

        # Process retrieved results
        for i, document in enumerate(
            results["documents"][0]
        ):

            metadata = results["metadatas"][0][i]

            distance = results["distances"][0][i]

            similarity = round(
                1 - distance, 4
            )

            print("\n[RETRIEVED CHUNK]", i + 1)
            print("[SOURCE]", metadata["source"])
            print("[SECTION]", metadata["section"])
            print("[PAGE]", metadata["page"])
            print("[SIMILARITY]", similarity)
            print("[TEXT]", document)

            # Filter low-similarity results
            if similarity >= MIN_SIMILARITY:

                retrieved_chunks.append({
                    "text": document,
                    "source": metadata["source"],
                    "filename": metadata["filename"],
                    "section": metadata["section"],
                    "page": metadata["page"],
                    "similarity": similarity
                })

        if not retrieved_chunks:

            return {
                "success": False,
                "message": (
                    "لا تتوفر معلومات كافية "
                    "حول هذا السؤال في قاعدة المعرفة"
                ),
                "results": []
            }

        return {
            "success": True,
            "query": query,
            "results": retrieved_chunks
        }

    except Exception as e:

        print("[RAG ERROR]", e)

        return {
            "success": False,
            "message": "تعذر البحث في قاعدة المعرفة",
            "results": []
        }


# Test semantic search
if __name__ == "__main__":

    print("Knowledge Base Search is ready!")
    print("Type exit to stop.")

    while True:

        question = input("\nQuestion: ")

        if question.strip().lower() == "exit":
            break

        result = search_knowledge_base(question)

        print("\n[SEARCH SUCCESS]", result["success"])

        print(
            "[ACCEPTED CHUNKS]",
            len(result.get("results", []))
        )
