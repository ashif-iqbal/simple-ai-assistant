import os
import json

from openai import OpenAI
from dotenv import load_dotenv
from types import SimpleNamespace

from utilities.utils import log
from tools import TOOLS, run_tool
load_dotenv()
client = OpenAI(
    base_url=os.getenv("BASE_URL"), # ollama serve
    api_key=os.getenv("API_KEY")
)

messages = []
MAX_STEPS = 5

# giving personilty to the assistant
messages.append(
    {
        "role" : "system",
        "content" : "Answer general-knowledge questions directly. Use tools only when current weather or time is needed. Don't mention tools unless asked. Keep replies "
    }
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


print("To Exit -> Enter /bye")
while True:

    user_input = input("\nYou : ")
    if user_input == "/bye":
        print("\nThanks for Having me!")
        break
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


