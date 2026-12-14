import os

CONFIG_DIR = os.path.expanduser("~/.config/unitd-shell")
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
PINNED_FILE = os.path.join(CONFIG_DIR, "pinned.json")
BAR_HEIGHT = 28
DOCK_WIDTH = 66
PINNED = []
DOCK_BORDER = 7 # how thick the white line is

#running CSS:     border-left: 3px solid #7aa2ff;

CSS = b"""

 #topbar {
    background-image: url('ASSETDIR/topbar.png');
    background-size: contain;

 }
 #topbar label {
    color: #f0f0f0;
    padding: 0 12px;
    
}

 #dock button.running {
    min-width: 42px;
    min-height: 42px;
    background-image: url('ASSETDIR/button.png');
    background-size: cover;
    background-position: center;
    
 }
 
 #dock button.active {
    background-image: url('ASSETDIR/buttonblue.png');
}

 #dock {
    background-image: url('ASSETDIR/dock.png');
    background-size: contain;
 
 }
 
 #dock button {
    min-width: 42px;
    min-height: 42px;
    background-image: url('ASSETDIR/button.png');
    background-size: cover;
    background-position: center;
    border: none;
    box-shadow: none;
 }
"""

CSS = CSS.replace(b"ASSETDIR", ASSETS.encode())
