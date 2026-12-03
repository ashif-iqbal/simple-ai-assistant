import os
import json

from dotenv import load_dotenv
from datetime import datetime
import requests


from chunk_search import search

from utilities.utils import log
load_dotenv()

def run_tool(tool_call):
    func_name = tool_call.function.name
    func_args = {}
    # handling errors while tool calling
    try:
        func_args = json.loads(tool_call.function.arguments or "{}")
        log(f"  ->{func_name} : {func_args}")
        fn = FUNCTION_NAME_TO_FUNCTION_MAP.get(func_name)
        result = fn(**func_args)
    except Exception as e:
        result = f"Error while running {func_name} : {e}"
    log(f"      ->{result}")
    return result



def get_current_time():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_city_weather(city):

    url = os.getenv("URL")
    url = url + city + "?format=3"
    response = requests.get(url, timeout=10)
    response.raise_for_status() # This will raise HTTP error if something goes wrong with the request
    return response.text

def search_knowledge_base(query):
    relevant_chunks = search(query,3)
    final_text = ""
    for chunk in relevant_chunks:
        src = chunk["source"] + "\n"
        final_text += src
        final_text += chunk["text"]
        final_text += "\n\n"
    return final_text

TOOLS = [
    {
        "type" : "function",
        "function" : {
            "name" : "get_current_time",
            "description" : "Returns the current date and time as a formatted string",
            "parameters" : {
                "type" : "object",
                "properties" : {}
            }
        }
    },
    {
        "type" : "function",
        "function" : {
            "name" : "get_city_weather",
            "description" : "returns the weather of the asked city",
            "parameters" : {
                "type" : "object",
                "properties" : {
                    "city" : {
                        "type" : "string",
                        "description" : "The city to get the weather for"
                    }
                },
                "required" : ["city"]
            }
        }
    },
    {
            "type" : "function",
            "function" : {
                "name" : "search_knowledge_base",
                "description" : "Takes user query and returns the most relevant context regarding the organisation Zorvex Technologies",
                "parameters" : {
                    "type" : "object",
                    "properties" : {
                        "query" : {
                            "type" : "string",
                            "description" : "The user asked query regarding any organisation information from Zorvex Technologies"
                        }
                    },
                    "required" : ["query"]
                }
            }
        }
]
FUNCTION_NAME_TO_FUNCTION_MAP = {
    "get_current_time" : get_current_time,
    "get_city_weather" : get_city_weather,
    "search_knowledge_base" : search_knowledge_base
}