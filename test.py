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


def add_embedding(documents):
    for i in documents:
        text = i["text"]
        vector = get_embedding(text)
        i["vector"] = vector
    return documents
    
def search(user_query, documents, top_k = 3):

    results = []
    A = get_embedding(user_query)
    for i in documents:
        B = i["vector"]
        val = cosine_similarity(A,B)
        results.append(
            {
                "score" : float(val),
                "source": i["source"],
                "text": i["text"],
                "size": len(i["text"])
            }
        )
    results.sort(key = lambda rec : rec["score"], reverse=True)
    return results[:top_k]

def test(user_query, documents, top_k=3):
    print(f"\nUser Query: {user_query}\n")

    results = search(user_query, documents, top_k)

    for r in results:
        print(f" {r['score']:.2f} - {r['source']} - {r['size']} characters)")


documents = load_documents()
documents = add_embedding(documents)

user_query = "How many days will we get for maternity leave ?"
test(user_query,documents,5)
    