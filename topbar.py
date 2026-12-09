import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Wnck", "3.0")
gi.require_version("GdkX11", "3.0")
import subprocess
from gi.repository import Gtk, Gdk, GLib, Pango, Wnck, GdkX11
from datetime import datetime
from config import BAR_HEIGHT
from xutil import set_strut

BAR_HEIGHT = 28

CSS = b"""

 #topbar {
    background-color: #2b2b2b;
    
 }
 #topbar label {
    color: #f0f0f0;
    padding: 0 12px;
    
}
"""

class TopBar(Gtk.Window):
    def __init__(self):
    
        # self simply tells the command it's using to act upon the function in which it's being called
        

        
        super().__init__(title="topbar")
        self.set_name("topbar") # Allows the CSS to target the window
        
        
        # Make it act like a panel, and not a window
        self.set_decorated(False)
        self.set_type_hint(Gdk.WindowTypeHint.DOCK) # Tells window manager to treat this as a panel
        self.set_keep_above(True)
        self.stick() # Makes it visible on all workspaces
        
        # Make it the full width of monitor and pinned to top
        display = Gdk.Display.get_default()
        monitor = display.get_primary_monitor() or display.get_monitor(0)
        geo = monitor.get_geometry()
        self.set_default_size(geo.width, BAR_HEIGHT)
        self.set_size_request(geo.width, BAR_HEIGHT)
        self.move(geo.x, geo.y)
        
        self.monitor_geo = geo
        self.connect("realize", self.on_realize) # Tells X11 that this window now exists
        
        # Layout: menu label on the left, clock on the right
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        
        self.title_label = Gtk.Label()
        self.title_label.set_ellipsize(Pango.EllipsizeMode.END)
        self.title_label.set_max_width_chars (60)
        box.set_center_widget(self.title_label)
        
        self.wnck_screen = Wnck.Screen.get_default()
        self.wnck_screen.force_update()
        self.current_window = None
        self.name_handler_id = None
        self.wnck_screen.connect("active-window-changed", self.on_active_changed)
        self.on_active_changed(self.wnck_screen, None) # Fills the window title once on startup so that it's not blank 
        
        self.add(box)
        
        # pack_start and pack_end tell it to stuff at the edges of the box
        
        self.menu_label = Gtk.Label(label="Applications")
        box.pack_start(self.menu_label, False, False, 0) 
        
        self.clock_label = Gtk.Label()
        box.pack_end(self.clock_label, False, False, 0)
        
        self.update_clock()
        GLib.timeout_add_seconds(1, self.update_clock) # Keeps calling timer function every second
        
        self.connect("destroy", Gtk.main_quit)
        
    def update_clock(self):
        self.clock_label.set_text(datetime.now().strftime("%a %b %d  %-I:%M:%S %p"))
        return True # Returning true prevents the timer from stopping
    
    def on_active_changed(self, screen, previous):
        window = screen.get_active_window()
        if self.current_window is not None and self.name_handler_id is not None:
            self.current_window.disconnect(self.name_handler_id)
        self.current_window = window
        self.name_hanlder_id = window.connect("name-changed", self.on_name_changed)
    
        # Start listening to the window
    
        if window is not None and window.get_window_type() == Wnck.WindowType.NORMAL:
            self.current_window = window
            self.name_handler_id = window.connect("name-changed", self.on_name_changed)
    
        self.refresh_title()
    
    def on_name_changed(self, window):
        self.refresh_title()
        
    def refresh_title(self):
        if self.current_window is not None:
            self.title_label.set_text(self.current_window.get_name())
        else:
            self.title_label.set_text("")
            
    def on_realize(self, widget):
        self.set_struts()
        
    def set_struts(self):
        geo = self.monitor_geo
        top = geo.y + BAR_HEIGHT # Keeps positioning correct with multiple monitors
        x_start = geo.x
        x_end = geo.x + geo.width - 1
        partial = [0, 0, top, 0,  0, 0, 0, 0,  x_start, x_end, 0, 0]
        
        xid = self.get_window().get_xid() # Retrieves the X11 ID of the window
        prop = "_NET_WM_STRUT_PARTIAL"
        subprocess.run([
            "xprop", "-id", str(xid),
            "-format", prop, "32" + "c" * 12, # Builds the format string
            "-set", prop, ",".join(str(n) for n in partial),
        ])
    
        
# Apply the CSS to the bar

provider = Gtk.CssProvider()
provider.load_from_data(CSS)
Gtk.StyleContext.add_provider_for_screen(
    Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
)

#bar = TopBar()
#bar.show_all()
#Gtk.main()import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Wnck", "3.0")
gi.require_version("GdkX11", "3.0")
import subprocess
from gi.repository import Gtk, Gdk, GLib, Pango, Wnck, GdkX11
from datetime import datetime
from config import BAR_HEIGHT
from xutil import set_strut

BAR_HEIGHT = 28

CSS = b"""

 #topbar {
    background-color: #2b2b2b;
    
 }
 #topbar label {
    color: #f0f0f0;
    padding: 0 12px;
    
}
"""

class TopBar(Gtk.Window):
    def __init__(self):
    
        # self simply tells the command it's using to act upon the function in which it's being called
        

        
        super().__init__(title="topbar")
        self.set_name("topbar") # Allows the CSS to target the window
        
        
        # Make it act like a panel, and not a window
        self.set_decorated(False)
        self.set_type_hint(Gdk.WindowTypeHint.DOCK) # Tells window manager to treat this as a panel
        self.set_keep_above(True)
        self.stick() # Makes it visible on all workspaces
        
        # Make it the full width of monitor and pinned to top
        display = Gdk.Display.get_default()
        monitor = display.get_primary_monitor() or display.get_monitor(0)
        geo = monitor.get_geometry()
        self.set_default_size(geo.width, BAR_HEIGHT)
        self.set_size_request(geo.width, BAR_HEIGHT)
        self.move(geo.x, geo.y)
        
        self.monitor_geo = geo
        self.connect("realize", self.on_realize) # Tells X11 that this window now exists
        
        # Layout: menu label on the left, clock on the right
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        
        self.title_label = Gtk.Label()
        self.title_label.set_ellipsize(Pango.EllipsizeMode.END)
        self.title_label.set_max_width_chars (60)
        box.set_center_widget(self.title_label)
        
        self.wnck_screen = Wnck.Screen.get_default()
        self.wnck_screen.force_update()
        self.current_window = None
        self.name_handler_id = None
        self.wnck_screen.connect("active-window-changed", self.on_active_changed)
        self.on_active_changed(self.wnck_screen, None) # Fills the window title once on startup so that it's not blank 
        
        self.add(box)
        
        # pack_start and pack_end tell it to stuff at the edges of the box
        
        self.menu_label = Gtk.Label(label="Applications")
        box.pack_start(self.menu_label, False, False, 0) 
        
        self.clock_label = Gtk.Label()
        box.pack_end(self.clock_label, False, False, 0)
        
        self.update_clock()
        GLib.timeout_add_seconds(1, self.update_clock) # Keeps calling timer function every second
        
        self.connect("destroy", Gtk.main_quit)
        
    def update_clock(self):
        self.clock_label.set_text(datetime.now().strftime("%a %b %d  %-I:%M:%S %p"))
        return True # Returning true prevents the timer from stopping
    
    def on_active_changed(self, screen, previous):
        window = screen.get_active_window()
        if self.current_window is not None and self.name_handler_id is not None:
            self.current_window.disconnect(self.name_handler_id)
        self.current_window = window
        self.name_hanlder_id = window.connect("name-changed", self.on_name_changed)
    
        # Start listening to the window
    
        if window is not None and window.get_window_type() == Wnck.WindowType.NORMAL:
            self.current_window = window
            self.name_handler_id = window.connect("name-changed", self.on_name_changed)
    
        self.refresh_title()
    
    def on_name_changed(self, window):
        self.refresh_title()
        
    def refresh_title(self):
        if self.current_window is not None:
            self.title_label.set_text(self.current_window.get_name())
        else:
            self.title_label.set_text("")
            
    def on_realize(self, widget):
        self.set_struts()
        
    def set_struts(self):
        geo = self.monitor_geo
        top = geo.y + BAR_HEIGHT # Keeps positioning correct with multiple monitors
        x_start = geo.x
        x_end = geo.x + geo.width - 1
        partial = [0, 0, top, 0,  0, 0, 0, 0,  x_start, x_end, 0, 0]
        
        xid = self.get_window().get_xid() # Retrieves the X11 ID of the window
        prop = "_NET_WM_STRUT_PARTIAL"
        subprocess.run([
            "xprop", "-id", str(xid),
            "-format", prop, "32" + "c" * 12, # Builds the format string
            "-set", prop, ",".join(str(n) for n in partial),
        ])
    
        
# Apply the CSS to the bar

provider = Gtk.CssProvider()
provider.load_from_data(CSS)
Gtk.StyleContext.add_provider_for_screen(
    Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
)

#bar = TopBar()
#bar.show_all()
#Gtk.main()
