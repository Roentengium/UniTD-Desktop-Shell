import os
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Wnck", "3.0")
from gi.repository import Gtk, Gdk, GLib, Gio, Wnck

from config import BAR_HEIGHT, DOCK_WIDTH, PINNED
from xutil import set_strut

class Launcher: # Container tying a pinned app to its buttons and windows
    def __init__(self, info, keys, button):
            self.info = info
            self.keys = keys # Lowercase names that the app might be labeled as
            self.button = button
            self.windows = [] # open windows that belong to the app
    
def launcher_keys(info, desktop_id):
    keys = {desktop_id.replace(".desktop", "").lower()}
    wm_class = info.get_executable()
    wm_class = info.get_startup_wm_class()
    if wm_class:
        keys.add(wm_class.lower())
    exe = info.get_executable()
    if exe:
        keys.add(os.path.basename(exe).lower())
    return keys
    
    
def window_keys(window):
    keys = set()
    for name in (window.get_class_group_name(), window.get_class_instance_name()):
        if name:
            keys.add(name.lower())
    return keys
    
def set_class(widget, name, on):
    ctx = widget.get_style_context()
    if on:
        ctx.add_class(name) # allows dock button.running rule to be applied
    else:
        ctx.remove_class(name)
    
class Dock(Gtk.Window):
    def __init__(self):
        super().__init__(title="dock")
        self.set_name("dock")
        self.set_decorated(False)
        self.set_type_hint(Gdk.WindowTypeHint.DOCK)
        self.set_keep_above(True)
        self.set_accept_focus(False) # tells wm to not give keyboard focus to the dock
        self.stick()
        
        display = Gdk.Display.get_default()
        monitor = display.get_primary_monitor() or display.get_monitor(0)
        geo = monitor.get_geometry()
        self.monitor_geo = geo
        
        height = geo.height - BAR_HEIGHT
        self.set_default_size(DOCK_WIDTH, height)
        self.set_size_request(DOCK_WIDTH, height)
        self.move(geo.x, geo.y + BAR_HEIGHT)
        self.connect("realize", self.on_realize)
        
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.add(box)
        
        self.wnck_screen = Wnck.Screen.get_default()
        self.wnck_screen.force_update()
        self.launchers = []
        
        for desktop_id in PINNED:
            info = Gio.DesktopAppInfo.new(desktop_id) # Pulls data from .desktop files in /usr/share/applications
            if info is None:
                print("not found:", desktop_id)
                continue
            launcher = self.make_launcher(info, desktop_id)
            self.launchers.append(launcher)
            box.pack_start(launcher.button, False, False, 0)
            
        self.wnck_screen.connect("window-opened", self.refresh)
        self.wnck_screen.connect("window-closed", self.refresh)
        self.wnck_screen.connect("active-window-changed", self.refresh)
        self.refresh() # rebuilds everything as opposed to tracking each event separately
        
    def make_launcher(self, info, desktop_id): 
        image = Gtk.Image.new_from_gicon(info.get_icon(), Gtk.IconSize.DND)
        image.set_pixel_size(32)
        button = Gtk.Button()
        button.add(image)
        button.set_relief(Gtk.ReliefStyle.NONE)
        button.set_tooltip_text(info.get_name())
        launcher = Launcher(info, launcher_keys(info, desktop_id), button)
        button.connect("clicked", self.on_clicked, launcher) # Allows button to remember what app it launches
        return launcher
        
    def is_app_window(self, window):
        return (window.get_window_type() == Wnck.WindowType.NORMAL
            and not window.is_skip_tasklist())
            
    def refresh(self, *args): # *args collects whatever arguments are sent by the signal, each passes different arguments; allows calling self.refresh() with nothing at startup
        
        windows = [w for w in self.wnck_screen.get_windows() if self.is_app_window(w)]
        active = self.wnck_screen.get_active_window()
        for launcher in self.launchers:
            launcher.windows = [w for w in windows if window_keys(w) & launcher.keys] # window_keys(w) & launcher_keys is a set intersection which allows the file to check if any window classes match desktop file names
            set_class(launcher.button, "running", len(launcher.windows) > 0)
            set_class(launcher.button, "active", active in launcher.windows)
            
    def focus(self, window):
        stamp = Gtk.get_current_event_time() # Gives the timestamp of the click so that wm's dont ignore it because it doesn't have a timestamp
        if window.is_minimized():
            window.unminimize(stamp)
        window.activate(stamp)
            
    def on_clicked(self, button, launcher):
        if not launcher.windows:
            try:
                launcher.info.launch([], None)
            except GLib.Error as e:
                return
        active = self.wnck_screen.get_active_window()
        if active in launcher.windows:
            if len(launcher.windows) == 1:
                active.minimize()
            else:
                i = launcher.windows.index(active)
                self.focus(launcher.windows[(i + 1) % len(launcher.windows)])
        else:
            self.focus(launcher.windows[0])
        
    def on_realize(self, widget):
        geo = self.monitor_geo
        left = geo.x + DOCK_WIDTH
        y_start = geo.y + BAR_HEIGHT
        y_end = geo.y + geo.height - 1
        set_strut(self, [left, 0, 0, 0,  y_start, y_end, 0, 0,  0, 0, 0, 0])

#if __name__ == "__main__":
#    d = Dock()
#    d.show_all()
#    Gtk.main()