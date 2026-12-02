import json
import os
import numpy

from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()



client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY")
)

KB_FOLDER = os.getenv("KB_FOLDER")
VECTOR_STORE_PATH = os.path.join(
    os.path.dirname(__file__), "knowledge_base", "vector_store.json"
)


def load_documents(folder = KB_FOLDER):
    documents = []
    for doc in sorted(os.listdir(folder)):
        if not doc.endswith(".txt"):
            continue
        path = os.path.join(folder, doc)
        with open(path, "r", encoding="UTF-8") as f:
            documents.append(
                {
                    "source" : doc,
                    "text" : f.read()
                }
            )   
    return documents


def get_embedding(text):
    response = client.embeddings.create(
        model="nomic-embed-text",
        input=text
    )
    return response.data[0].embedding    

def cosine_similarity(A, B):
    dot_prod = numpy.dot(A, B)
    norm_a = numpy.linalg.norm(A)
    norm_b = numpy.linalg.norm(B)
    return dot_prod / (norm_a * norm_b)


def add_embedding(chunks):
    for chunk in chunks:
        text = chunk["text"]
        vector = get_embedding(text)
        chunk["vector"] = vector
    return chunks
    
def search(user_query, chunks, top_k = 3):

    results = []
    A = get_embedding(user_query)
    for chunk in chunks:
        B = chunk["vector"]
        val = cosine_similarity(A,B)
        results.append(
            {
                "score" : float(val),
                "source": chunk["source"],
                "chunk_id" : chunk["chunk_id"],
                "text": chunk["text"],
                "size": len(chunk["text"])
            }
        )
    results.sort(key = lambda rec : rec["score"], reverse=True)
    return results[:top_k]

def chunk_document(document):
    chunks = []

    chunk_id = 0
    for part in document["text"].split("\n\n"):
        part = part.strip()
        if part:
            chunks.append(
                {
                    "source": document["source"],
                    "chunk_id": chunk_id,
                    "text": part,
                }
            )
            chunk_id += 1
    
    return chunks    


def create_chunks():
    documents = load_documents()
    chunks = []

    for document in documents:
        chunks.extend(chunk_document(document))

    return chunks


def vector_store_matches(cached_chunks, chunks):
    if not isinstance(cached_chunks, list) or len(cached_chunks) != len(chunks):
        return False

    for cached_chunk, chunk in zip(cached_chunks, chunks):
        if not isinstance(cached_chunk, dict):
            return False
        if any(cached_chunk.get(key) != chunk[key] for key in ("source", "chunk_id", "text")):
            return False

        vector = cached_chunk.get("vector")
        if not isinstance(vector, list) or not vector:
            return False
        if not all(
            isinstance(value, (int, float)) and not isinstance(value, bool)
            for value in vector
        ):
            return False

    return True


def load_or_create_chunks():
    chunks = create_chunks()

    try:
        with open(VECTOR_STORE_PATH, "r", encoding="UTF-8") as f:
            cached_chunks = json.load(f)
    except FileNotFoundError:
        cached_chunks = None
    except json.JSONDecodeError:
        cached_chunks = None

    if vector_store_matches(cached_chunks, chunks):
        return cached_chunks
    chunks = add_embedding(chunks)
    os.makedirs(os.path.dirname(VECTOR_STORE_PATH), exist_ok=True)
    with open(VECTOR_STORE_PATH, "w", encoding="UTF-8") as f:
        json.dump(chunks, f, ensure_ascii=False)

    return chunks



def test(user_query, chunks, top_k=3):
    print(f"\nUser Query: {user_query}\n")

    results = search(user_query, chunks, top_k)

    for r in results:
        print(f" {r['score']:.2f} - {r['source']} - {r['text']} characters)")



chunks = load_or_create_chunks()

user_query = "how much earned leaves does a employee get?"
test(user_query, chunks, 2)
    