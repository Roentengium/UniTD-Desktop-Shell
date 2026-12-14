import json
import os

from config import PINNED, CONFIG_DIR, PINNED_FILE

def load_pinned():
    try:
        with open(PINNED_FILE) as f:
            data = json.load(f)
        if isinstance(data, list):
            return [str(x) for x in data]
    except (OSError, ValueError):
        pass # for if there is no file or file is unreadable
    return list(PINNED)
    
def save_pinned(ids):
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(PINNED_FILE, "w") as f:
            json.dump(ids, f, indent=2)
    except OSError as e:
        print("could not save pins", e)