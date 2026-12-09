import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk

from config import CSS
from topbar import TopBar
from dock import Dock

def main():
    provider = Gtk.CssProvider()
    provider.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(
        Gdk.Screen.get_default(), provider,
        Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
    
    )
    
    bar = TopBar()
    bar.show_all()
    dock = Dock()
    dock.show_all()
    Gtk.main()

if __name__ == "__main__": # Makes it so importing wont launch the shell
    main()
