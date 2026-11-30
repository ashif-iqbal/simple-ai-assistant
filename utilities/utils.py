import os
START_SEQUENCE = "\033[90m" # for change in text color
END_SEQUENCE = "\033[0m" # back to original color
def log(text) :
    if(os.getenv("DEBUG") == "True"):
        print(f"    {START_SEQUENCE}{text}{END_SEQUENCE}")