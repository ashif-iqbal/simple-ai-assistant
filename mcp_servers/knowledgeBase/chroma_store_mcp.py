import os

import chromadb
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()

embedding_client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY"),
)


chroma_client = chromadb.PersistentClient(
    path=str(Path(__file__).resolve().parents[2] / "chromadbStorage")
)
zorvex_collection = chroma_client.get_or_create_collection(
    name="Zorvex_Technology",
    configuration={
        "hnsw": {
            "space": "cosine",
        }
    }
)

chroma_ids = []
chroma_docs = []
chroma_embeddings = []


def get_embedding(text):
    response = embedding_client.embeddings.create(
        model="nomic-embed-text",
        input=text,
    )
    return response.data[0].embedding


def populate_chroma_data(chunks):
    chroma_ids.clear()
    chroma_docs.clear()
    chroma_embeddings.clear()

    for chunk in chunks:
        chroma_ids.append(str(f"{chunk['source']}_{chunk['chunk_id']}"))
        chroma_docs.append(chunk["text"])
        chroma_embeddings.append(chunk["vector"])


def upsert_chroma_data():
    if not chroma_ids:
        return

    zorvex_collection.upsert(
        ids=chroma_ids,
        documents=chroma_docs,
        embeddings=chroma_embeddings,
    )


def query_chroma(query_embedding, n_results=3):
    return zorvex_collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
    )


def search(user_query, top_k=3):
    return query_chroma(get_embedding(user_query), n_results=top_k)
