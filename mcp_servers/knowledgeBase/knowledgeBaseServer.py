import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv
from datetime import datetime
from fastmcp import FastMCP

from chroma_store_mcp import search
load_dotenv()

mcp = FastMCP("Utility_Server")

@mcp.tool()
def search_knowledge_base(query):
    """Takes the user query and returns relevant chunks regarding the organisation"""
    results = search(query,3)["documents"][0]
    final_text = ""
    for rec  in results:
        text = rec
        final_text += text
        final_text += "\n\n"
    return final_text


mcp.run(show_banner=False)
