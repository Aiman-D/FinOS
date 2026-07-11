"""RAG (Retrieval-Augmented Generation) Tools."""

import os
from pathlib import Path

from langchain_chroma import Chroma
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Path to the documents directory
DOCS_DIR = Path(__file__).parent.parent.parent.parent / "data" / "documents"
DB_DIR = Path(__file__).parent.parent.parent.parent / "data" / "chroma_db"

# Initialize embeddings (this will download the model locally on first run)
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

# Global reference to the vector store
vector_store = None


def get_vector_store():
    global vector_store
    if vector_store is not None:
        return vector_store

    os.makedirs(DB_DIR, exist_ok=True)
    os.makedirs(DOCS_DIR, exist_ok=True)

    # Initialize Chroma
    vector_store = Chroma(collection_name="finos_docs", embedding_function=embeddings, persist_directory=str(DB_DIR))

    # Check if we need to ingest documents
    if vector_store._collection.count() == 0:
        ingest_documents()

    return vector_store


def ingest_documents():
    """Load documents from the data/documents directory and add them to Chroma."""
    print("Ingesting documents into ChromaDB...")
    loader = DirectoryLoader(str(DOCS_DIR), glob="**/*.txt", loader_cls=TextLoader)
    docs = loader.load()

    if not docs:
        print("No documents found to ingest.")
        return

    text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    splits = text_splitter.split_documents(docs)

    vector_store = Chroma(collection_name="finos_docs", embedding_function=embeddings, persist_directory=str(DB_DIR))
    vector_store.add_documents(splits)
    print(f"Successfully ingested {len(splits)} chunks from {len(docs)} documents.")


def query_documents(query: str, n_results: int = 3) -> list[dict]:
    """
    Search the vector database for documents related to the query.
    Returns a list of dictionaries with page_content and metadata.
    """
    vs = get_vector_store()
    results = vs.similarity_search_with_score(query, k=n_results)

    formatted_results = []
    for doc, score in results:
        formatted_results.append({"content": doc.page_content, "source": doc.metadata.get("source", "Unknown"), "score": float(score)})

    return formatted_results
