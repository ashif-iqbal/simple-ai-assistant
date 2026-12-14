import os

import requests
from dotenv import load_dotenv
from datetime import datetime
from fastmcp import FastMCP

load_dotenv()

mcp = FastMCP("Weather_Server")



@mcp.tool()
def get_city_weather(city):
    """returns the current weather for a given city"""
    url = os.getenv("URL")
    url = url + city + "?format=3"
    response = requests.get(url, timeout=10)
    response.raise_for_status() # This will raise HTTP error if something goes wrong with the request
    return response.text


mcp.run(show_banner=False)
