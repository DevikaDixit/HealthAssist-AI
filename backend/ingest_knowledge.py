
import os
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma


# ==========================================
# PATH CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

DOCUMENTS_DIR = BASE_DIR / "knowledge_base" / "documents"

CHROMA_DIR = BASE_DIR / "knowledge_base" / "chroma_db"

COLLECTION_NAME = "healthassist_knowledge"


# ==========================================
# EMBEDDING MODEL
# ==========================================

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


def get_embedding_model():

    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True}
    )


# ==========================================
# LOAD PDF DOCUMENTS
# ==========================================

def load_documents():

    documents = []

    if not DOCUMENTS_DIR.exists():
        raise FileNotFoundError(
            f"Documents folder not found: {DOCUMENTS_DIR}"
        )

    pdf_files = list(DOCUMENTS_DIR.glob("*.pdf"))

    if not pdf_files:
        raise ValueError(
            "No PDF files found in the documents folder."
        )

    print("\nLoading healthcare documents...\n")

    for pdf_file in pdf_files:

        print(f"Reading: {pdf_file.name}")

        loader = PyPDFLoader(str(pdf_file))

        loaded_pages = loader.load()

        for page in loaded_pages:

            page.metadata["source"] = pdf_file.name

        documents.extend(loaded_pages)

    if not documents:
        raise ValueError(
            "No readable text was extracted from the PDFs."
        )

    print(f"\nTotal PDF pages loaded: {len(documents)}")

    return documents


# ==========================================
# SPLIT DOCUMENTS INTO CHUNKS
# ==========================================

def split_documents(documents):

    splitter = RecursiveCharacterTextSplitter(

        chunk_size=800,

        chunk_overlap=150,

        separators=[
            "\n\n",
            "\n",
            ". ",
            " ",
            ""
        ]

    )

    chunks = splitter.split_documents(documents)

    print(f"Total text chunks created: {len(chunks)}")

    return chunks


# ==========================================
# STORE DOCUMENTS IN CHROMADB
# ==========================================

def create_vector_database(chunks):

    CHROMA_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    embeddings = get_embedding_model()

    print("\nCreating ChromaDB vector database...\n")

    # Replace the existing collection to prevent
    # duplicate chunks when ingestion is rerun.

    vector_db = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(CHROMA_DIR)
    )

    vector_db.delete_collection()

    vector_db = Chroma.from_documents(

        documents=chunks,

        embedding=embeddings,

        collection_name=COLLECTION_NAME,

        persist_directory=str(CHROMA_DIR)

    )

    print("\nHealthcare knowledge successfully stored!")

    print(f"Vector database location: {CHROMA_DIR}")

    print(f"Stored chunks: {vector_db._collection.count()}")

    return vector_db


# ==========================================
# MAIN INGESTION FUNCTION
# ==========================================

def main():

    print("====================================")
    print(" HEALTHASSIST AI - RAG INGESTION")
    print("====================================")

    documents = load_documents()

    chunks = split_documents(documents)

    create_vector_database(chunks)

    print("\n====================================")
    print(" INGESTION COMPLETED SUCCESSFULLY")
    print("====================================")


if __name__ == "__main__":

    main()
