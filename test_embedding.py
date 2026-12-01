import os


from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY")
)
reponse = client.embeddings.create(
    model="nomic-embed-text",
    input="This is good code"
)
print(len(reponse.data[0].embedding))