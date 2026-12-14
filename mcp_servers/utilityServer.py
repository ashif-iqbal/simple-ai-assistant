import os

import requests
from dotenv import load_dotenv
from datetime import datetime
from fastmcp import FastMCP

load_dotenv()

mcp = FastMCP("Utility_Server")

@mcp.tool()
def get_current_time():

    """ Returns the current date and time in a formatted string format"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@mcp.tool()
def get_current_city():
    """returns the current city of the user"""
    return "Banglore"

mcp.run(show_banner=False)
