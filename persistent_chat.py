import os
import json

from datetime import datetime
from dotenv import load_dotenv


load_dotenv()

CHAT_FOLDER = os.getenv("CHAT_FOLDER") or os.path.join(
    os.path.dirname(__file__), "chat_history"
)


def _chat_title(messages):
    for message in messages:
        if message.get("role") == "user":
            content = message.get("content")
            if isinstance(content, str) and content.strip():
                return content.strip()[:40]
    return "(untitled)"


# trigger on -> /save-chat
def save_chat(path, messages):
    os.makedirs(CHAT_FOLDER, exist_ok=True)

    if path is None:
        fileName = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        path = os.path.join(CHAT_FOLDER, f"{fileName}.json")

    data = {
        "title": _chat_title(messages),
        "updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "messages": messages,
    }

    # Write to a temporary file first, then replace the real file in one step
    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp_path, path)

    return path



def load_chat(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    return data


# trigger on -> /resume
def list_chats():
    if not os.path.exists(CHAT_FOLDER):
        return []

    chats = []
    for chat_file_name in os.listdir(CHAT_FOLDER):
        if not chat_file_name.endswith(".json"):
            continue

        path = os.path.join(CHAT_FOLDER, chat_file_name)
        data = load_chat(path)
        if data is None:
            print(f"Skipped unreadable chat file: {chat_file_name}")
            continue

        chats.append(
            {
                "path": path,
                "title": _chat_title(data["messages"]),
                "updated": data.get("updated", ""),
                "count": len(data["messages"]),
            }
        )

    chats.sort(key=lambda c: c["updated"], reverse=True)
    return chats