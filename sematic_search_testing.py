import os
import numpy

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY")
)

def generate_embedding(text):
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

text1 = "Python is a high level programming language"
text2 = "Python is a programming language"
text3 = "John loves eating apples in the morning"


embedding1 = generate_embedding(text1)
embedding2 = generate_embedding(text2)
embedding3 = generate_embedding(text3)

similarity12 = cosine_similarity(embedding1, embedding2)
similarity23 = cosine_similarity(embedding2, embedding3)

print(f"1 and 2 : -> {similarity12}")
print(f"2 and 3 : -> {similarity23}")