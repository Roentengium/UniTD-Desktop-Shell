import os

CONFIG_DIR = os.path.expanduser("~/.config/unitd-shell")
PINNED_FILE = os.path.join(CONFIG_DIR, "pinned.json")
BAR_HEIGHT = 28
DOCK_WIDTH = 56
PINNED = ["firefox.desktop", "org.kde.dolphin.desktop", "org.kde.konsole.desktop"]

CSS = b"""

 #topbar {
    background-color: #2b2b2b;
    
 }
 #topbar label {
    color: #f0f0f0;
    padding: 0 12px;
    
}

 #dock button.running {
    border-left: 3px solid #7aa2ff;
    
 }
 
 #dock button.active {
    background-image: none;
    background-color: #4a4a4a;
}
"""
