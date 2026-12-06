import json
import os
import numpy

from openai import OpenAI
from dotenv import load_dotenv
from types import SimpleNamespace

from utilities.utils import log
from chroma_store import (
    get_embedding,
    populate_chroma_data,
    search,
    upsert_chroma_data,
)
from tools import TOOLS,run_tool,FUNCTION_NAME_TO_FUNCTION_MAP
from persistent_chat import load_chat, list_chats, save_chat

load_dotenv()

MAX_STEPS = 5

client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY")
)

KB_FOLDER = os.getenv("KB_FOLDER")
VECTOR_STORE_PATH = os.path.join(
    os.path.dirname(__file__), "knowledge_base", "vector_store.json"
)


def generate_tool_payload(tool_calls):
    payload = []
    for tool_call in tool_calls:
        tool_call_dict = {
            "id" : tool_call.id,
            "type" : "function",
            "function" : {
                "name" : tool_call.function.name,
                "arguments" : tool_call.function.arguments
            }
        }
        payload.append(tool_call_dict)
    return payload


def stream_chat(history):
    stream = client.chat.completions.create(
        model=os.getenv("MODEL"),
        messages=history,
        tools = TOOLS,
        stream=True,
    )
    full_response = ""
    calls = {} # index -> tool calls being built
    flag = False # assitant keyword printed or not
    try:
        for chunk in stream:
            if not chunk.choices:                       # some servers send chunks with no choices
                continue

            delta = chunk.choices[0].delta
            # content streaming
            if delta.content:
                if not flag:
                    print("Assitant : ", end = "", flush=True)
                    flag = True
                print(delta.content, end="", flush=True) #streaming
                full_response += delta.content
            # tool_call collection -> making
            for tc in (delta.tool_calls or []):
                obj = calls.setdefault(
                    tc.index,
                    SimpleNamespace(id=None, function=SimpleNamespace(name="", arguments="")),
                )
                if tc.id:
                    obj.id = tc.id
                if tc.function and tc.function.name:
                    obj.function.name += tc.function.name
                if tc.function and tc.function.arguments:
                    obj.function.arguments += tc.function.arguments
    except KeyboardInterrupt:
        print("\n {Stopped by you}")
        calls = {}
    calls_list = []
    for key in sorted(calls):
        calls_list.append(calls[key])

    if flag:
        print() # move to next line after assistant's response
    return full_response, calls_list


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


chunks = load_or_create_chunks()
populate_chroma_data(chunks)
upsert_chroma_data()
messages = []
chat_path = None

messages.append(
    {
        "role" : "system",
        "content":"Answer to the without going around what the company docs mention, just answer to the query and do not reveal the source of the knowledge base"
    }
)
print("To Exit -> Enter /bye\nTo Resume -> /resume\nTo Save -> /save-chat")
while True:

    user_input = input("\nYou : ")
    if user_input == "/bye":
        print("\nThanks for Having me!")
        break
    elif user_input == "/resume":
        chats = list_chats()
        if not chats:
            print(" There is no previous chats!")
            continue
        for cnt, chat in enumerate(chats, start=1):
            print(f"{cnt}. {chat.get('title')}")
        try:
            selection = int(input("Select which chat to choose: "))
        except ValueError:
            print("Please enter a valid chat number.")
            continue
        if not 1 <= selection <= len(chats):
            print("That chat number is out of range.")
            continue
        print("\nLoading the chat..")
        chat_path = chats[selection - 1]["path"]
        messages = load_chat(chat_path)["messages"]
        continue
    elif user_input == "/save-chat":
        chat_path = save_chat(chat_path, messages)
        print("Your chats have been saved")
        continue
    messages.append(
        {
            "role" : "user",
            "content" : user_input
        }
    )
    step = 0
    for step in range(MAX_STEPS):
        full_response, tool_calls = stream_chat(messages)

        if not tool_calls:
            break
        tool_calls_payload = generate_tool_payload(tool_calls)
        log(f"  Step {step+1}: Model requested for {len(tool_calls)} tool calls")
        if tool_calls:
            messages.append(
                {
                    "role" : "assistant",
                    "content" : full_response,
                    "tool_calls" : tool_calls_payload
                }
            )
            for tool_call in tool_calls:
                result = run_tool(tool_call)
                messages.append(
                    {
                        "role" : "tool",
                        "tool_call_id" : tool_call.id,
                        "content" : str(result)
                    }
                )
    else:
        # we ran out of steps and the model did not gave a final answer
        fallback = "Sorry, This could not be finished within the given step limit"
        messages.append(
            {
                "role" : "assistant",
                "content" : fallback
            }
        )
        print("\nAssistant : " + fallback)
        continue

    messages.append(

        {
            "role" : "assistant",
            "content" : full_response
        }
    )


    