import os

CONFIG_DIR = os.path.expanduser("~/.config/unitd-shell")
PINNED_FILE = os.path.join(CONFIG_DIR, "pinned.json")
BAR_HEIGHT = 28
DOCK_WIDTH = 66
PINNED = [""]

#running CSS:     border-left: 3px solid #7aa2ff;

CSS = b"""

 #topbar {
    background-image: url('assets/topbar.png');
    background-size: contain;

 }
 #topbar label {
    color: #f0f0f0;
    padding: 0 12px;
    
}

 #dock button.running {
    min-width: 42px;
    min-height: 42px;
    background-image: url('assets/button.png');
    background-size: contain;
    background-position: center;
    background-repeat: no-repeat;
    
 }
 
 #dock button.active {

}

 #dock {
    background-image: url('assets/dock.png');
    background-size: contain;
 
 }
"""
