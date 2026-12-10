import os
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Wnck", "3.0")
from gi.repository import Gtk, Gdk, GLib, Gio, Wnck

from config import BAR_HEIGHT, DOCK_WIDTH, PINNED
from xutil import set_strut
from pinstore import load_pinned, save_pinned

class Launcher: # Container tying a pinned app to its buttons and windows
    def __init__(self, info, desktop_id, keys, button, pinned):
            self.info = info # None if no .desktop file was found
            self.desktop_id = desktop_id # None if no .desktop file was found
            self.keys = keys # Lowercase names that the app might be labeled as
            self.button = button
            self.pinned = pinned
            self.windows = [] # open windows that belong to the app
    
def launcher_keys(info, desktop_id):
    stem = desktop_id.replace(".desktop", "").lower()
    keys = {stem}
    
    # Reverse-DNS IDs: com.discordapp.Discord -> discord
    if "." in stem:    
        keys.add(stem.split(".")[-1])
    
    wm_class = info.get_startup_wm_class()
    if wm_class:
        keys.add(wm_class.lower())
    
    exe = info.get_executable()
    if exe:
        base = os.path.basename(exe).lower()
        if base !="flatpak": # every flatpak launcher says this, so it identifies nothing
            keys.add(base)
    
    # flatpak exec lines look like: flatpak run --dommand=discord com.discordapp.Discord
    for part in (info.get_commandline() or "").split():
        if part.startswith("--command="):
            keys.add(os.path.basename(part.split("=", 1)[1]).lower())
    
    name = info.get_name()
    if name:
        keys.add(name.lower())
    
    return keys
    
def window_keys(window):
    keys = set()
    for name in (window.get_class_group_name(), window.get_class_instance_name()):
        if name:
            keys.add(name.lower())
    return keys

def find_app_info(window):
    wk = window_keys(window)
    for info in Gio.AppInfo.get_all():
        if not isinstance(info, Gio.DesktopAppInfo):
            continue
        desktop_id = info.get_id()
        if desktop_id and launcher_keys(info, desktop_id) & wk:
            return info, desktop_id
    return None, None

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
        self.box = box
        
        self.wnck_screen = Wnck.Screen.get_default()
        self.wnck_screen.force_update()
        self.launchers = []
        self.dragged = None
        
        for desktop_id in load_pinned():
            info = Gio.DesktopAppInfo.new(desktop_id) # Pulls data from .desktop files in /usr/share/applications
            if info is None:
                print("not found:", desktop_id)
                continue
            launcher = self.make_launcher(info, desktop_id, pinned=True)
            self.launchers.append(launcher)
            box.pack_start(launcher.button, False, False, 0)
            
        self.wnck_screen.connect("window-opened", self.refresh)
        self.wnck_screen.connect("window-closed", self.refresh)
        self.wnck_screen.connect("active-window-changed", self.refresh)
        self.refresh() # rebuilds everything as opposed to tracking each event separately
        
        
    def make_launcher(self, info, desktop_id, pinned, window=None): 
        if info is not None:
            image = Gtk.Image.new_from_gicon(info.get_icon(), Gtk.IconSize.DND)
            image.set_pixel_size(32)
            name = info.get_name()
            keys = launcher_keys(info, desktop_id)
        else:
            # if no .desktop file then borrow the window's icon and class name
            image = Gtk.Image.new_from_pixbuf(window.get_icon())
            name = window.get_class_group_name() or window.get_name()
            keys = window_keys(window)
        
        button = Gtk.Button()
        button.add(image)
        button.set_relief(Gtk.ReliefStyle.NONE)
        button.set_tooltip_text(name)
        
        launcher = Launcher(info, desktop_id, keys, button, pinned)
        self.enable_drag(button, launcher)
        button.connect("clicked", self.on_clicked, launcher) # Allows button to remember what app it launches
        button.connect("button-press-event", self.on_button_press, launcher)
        return launcher
        
    def is_app_window(self, window):
        return (window.get_window_type() == Wnck.WindowType.NORMAL
            and not window.is_skip_tasklist())
            
    def refresh(self, *args): # *args collects whatever arguments are sent by the signal, each passes different arguments; allows calling self.refresh() with nothing at startup
        
        windows = [w for w in self.wnck_screen.get_windows() if self.is_app_window(w)]
        active = self.wnck_screen.get_active_window()
        
        # 1. Give each window to the first launcher it matches
        for launcher in self.launchers:
            launcher.windows = []
        for w in windows:
            launcher = self.find_launcher(w)
            if launcher is None:
                self.add_temporary(w)
            else:
                launcher.windows.append(w)
            
        else:
            self.add_temporary(w) # no launcher claimed it
        
        # 2. Remove unpinned launchers with no windows left
        for launcher in list(self.launchers):
            if not launcher.pinned and not launcher.windows:
                self.launchers.remove(launcher)
                launcher.button.destroy()
        
        # 3. Update how everything looks
        for launcher in self.launchers:
            set_class(launcher.button, "running", len(launcher.windows) > 0)
            set_class(launcher.button, "active", active in launcher.windows)
         
    def focus(self, window):
        stamp = Gtk.get_current_event_time()
        if window.is_minimized():
            window.unminimize(stamp)
        window.activate(stamp)
        
    def on_clicked(self, button, launcher):
        ([(w.get_name(), w.is_minimized()) for w in launcher.windows])
        if not launcher.windows:
            try:
                launcher.info.launch([], None)
            except GLib.Error as e:
                print("launch failed:", e)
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
    
    def add_temporary(self, window):
        print("add_temporary:", window.get_name())
        info, desktop_id = find_app_info(window)
        if desktop_id is not None:
            for existing in self.launchers:
                if existing.desktop_id == desktop_id:
                    existing.keys |= window_keys(window)
                    existing.windows.append(window)
                    return
                    
        launcher = self.make_launcher(info, desktop_id, pinned=False, window=window)
        launcher.keys |= window_keys(window)
        self.launchers.append(launcher)
        self.box.pack_start(launcher.button, False, False, 0)
        launcher.button.show_all()
        launcher.windows.append(window)
        
        
    def on_button_press(self, button, event, launcher):
        if event.button != 3: # 3 = right click
            return False
        menu = Gtk.Menu()
        
        if launcher.desktop_id is None:
            pin = Gtk.MenuItem(label="Can't pin (no launcher found)")
            pin.set_sensitive(False)
        else:
            label = "Unpin from dock" if launcher.pinned else "Pin to dock"
            pin = Gtk.MenuItem(label=label)
            pin.connect("activate", self.on_toggle_pin, launcher)
        menu.append(pin)
        
        if launcher.pinned:
            i = self.launchers.index(launcher)
            up = Gtk.MenuItem(label="Move up")
            up.set_sensitive(i > 0)
            up.connect("activate", self.on_move, launcher, -1)
            down = Gtk.MenuItem(label="Move down")
            down.set_sensitive(i < len(self.launchers) - 1)
            down.connect("activate", self.on_move, launcher, 1)
            menu.append(up)
            menu.append(down)
        
        menu.show_all()
        menu.popup_at_widget(button, Gdk.Gravity.EAST, Gdk.Gravity.NORTH_WEST, event)
        return True
        
    def on_toggle_pin (self, item, launcher):
        launcher.pinned = not launcher.pinned
        if launcher.pinned:
            others = len([l for l in self.launcher if l.pinned]) - 1
            self.move_launcher(launcher, others)
        else:
            self.save_pins()
        self.refresh()
        
    def find_launcher(self, window):
        keys = window_keys(window)
        for launcher in self.launchers:
            if keys & launcher.keys:
                return launcher
        return None
        
    def save_pins(self):
        ids = [l.desktop_id for l in self.launchers if l.pinned and l.desktop_id]
        save_pinned(ids)
        
    def move_launcher(self, launcher, new_index):
        new_index = max(0, min(new_index, len(self.launchers) - 1))
        self.launchers.remove(launcher)
        self.launchers.insert(new_index, launcher)
        self.box.reorder_child(launcher.button, new_index)
        self.save_pins()
        
    def on_move(self, item, launcher, delta):
        i = self.launchers.index(launcher)
        self.move_launcher(launcher, i + delta)
    
    def enable_drag(self, button, launcher):
        button.drag_source_set(Gdk.ModifierType.BUTTON1_MASK, [], Gdk.DragAction.MOVE)
        button.drag_source_add_text_targets()
        button.drag_dest_set(Gtk.DestDefaults.ALL, [], Gdk.DragAction.MOVE)
        button.drag_dest_add_text_targets()
        button.connect("drag-begin", self.on_drag_begin, launcher)
        button.connect("drag-data-get", self.on_drag_data_get)
        button.connect("drag-data-received", self.on_drag_data_received, launcher)
        button.connect("drag-end", self.on_drag_end)
        
    def on_drag_begin(self, button, context, launcher):
        self.dragged = launcher
    
    def on_drag_data_get(self, button, context, data, info, time):
        data.set_text("launcher", -1)
        
    def on_drag_data_received(self, button, context, x, y, data, info, time, target):
        source = self.dragged
        if source is not None and source is not target:
            self.move_launcher(source, self.launchers.index(target))
    
    def on_drag_end(self, button, context):
        self.dragged = None
    
#if __name__ == "__main__":
#    d = Dock()
#    d.show_all()
#    Gtk.main()import os
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Wnck", "3.0")
from gi.repository import Gtk, Gdk, GLib, Gio, Wnck

from config import BAR_HEIGHT, DOCK_WIDTH, PINNED
from xutil import set_strut
from pinstore import load_pinned, save_pinned

class Launcher: # Container tying a pinned app to its buttons and windows
    def __init__(self, info, desktop_id, keys, button, pinned):
            self.info = info # None if no .desktop file was found
            self.desktop_id = desktop_id # None if no .desktop file was found
            self.keys = keys # Lowercase names that the app might be labeled as
            self.button = button
            self.pinned = pinned
            self.windows = [] # open windows that belong to the app
    
def launcher_keys(info, desktop_id):
    stem = desktop_id.replace(".desktop", "").lower()
    keys = {stem}
    
    # Reverse-DNS IDs: com.discordapp.Discord -> discord
    if "." in stem:    
        keys.add(stem.split(".")[-1])
    
    wm_class = info.get_startup_wm_class()
    if wm_class:
        keys.add(wm_class.lower())
    
    exe = info.get_executable()
    if exe:
        base = os.path.basename(exe).lower()
        if base !="flatpak": # every flatpak launcher says this, so it identifies nothing
            keys.add(base)
    
    # flatpak exec lines look like: flatpak run --dommand=discord com.discordapp.Discord
    for part in (info.get_commandline() or "").split():
        if part.startswith("--command="):
            keys.add(os.path.basename(part.split("=", 1)[1]).lower())
    
    name = info.get_name()
    if name:
        keys.add(name.lower())
    
    return keys
    
def window_keys(window):
    keys = set()
    for name in (window.get_class_group_name(), window.get_class_instance_name()):
        if name:
            keys.add(name.lower())
    return keys

def find_app_info(window):
    wk = window_keys(window)
    for info in Gio.AppInfo.get_all():
        if not isinstance(info, Gio.DesktopAppInfo):
            continue
        desktop_id = info.get_id()
        if desktop_id and launcher_keys(info, desktop_id) & wk:
            return info, desktop_id
    return None, None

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
        self.box = box
        
        self.wnck_screen = Wnck.Screen.get_default()
        self.wnck_screen.force_update()
        self.launchers = []
        
        for desktop_id in load_pinned():
            info = Gio.DesktopAppInfo.new(desktop_id) # Pulls data from .desktop files in /usr/share/applications
            if info is None:
                print("not found:", desktop_id)
                continue
            launcher = self.make_launcher(info, desktop_id, pinned=True)
            self.launchers.append(launcher)
            box.pack_start(launcher.button, False, False, 0)
            
        self.wnck_screen.connect("window-opened", self.refresh)
        self.wnck_screen.connect("window-closed", self.refresh)
        self.wnck_screen.connect("active-window-changed", self.refresh)
        self.refresh() # rebuilds everything as opposed to tracking each event separately
        
        
    def make_launcher(self, info, desktop_id, pinned, window=None): 
        if info is not None:
            image = Gtk.Image.new_from_gicon(info.get_icon(), Gtk.IconSize.DND)
            image.set_pixel_size(32)
            name = info.get_name()
            keys = launcher_keys(info, desktop_id)
        else:
            # if no .desktop file then borrow the window's icon and class name
            image = Gtk.Image.new_from_pixbuf(window.get_icon())
            name = window.get_class_group_name() or window.get_name()
            keys = window_keys(window)
        
        button = Gtk.Button()
        button.add(image)
        button.set_relief(Gtk.ReliefStyle.NONE)
        button.set_tooltip_text(name)
        
        launcher = Launcher(info, desktop_id, keys, button, pinned)
        button.connect("clicked", self.on_clicked, launcher) # Allows button to remember what app it launches
        button.connect("button-press-event", self.on_button_press, launcher)
        return launcher
        
    def is_app_window(self, window):
        return (window.get_window_type() == Wnck.WindowType.NORMAL
            and not window.is_skip_tasklist())
            
    def refresh(self, *args): # *args collects whatever arguments are sent by the signal, each passes different arguments; allows calling self.refresh() with nothing at startup
        
        windows = [w for w in self.wnck_screen.get_windows() if self.is_app_window(w)]
        active = self.wnck_screen.get_active_window()
        
        # 1. Give each window to the first launcher it matches
        for launcher in self.launchers:
            launcher.windows = []
        for w in windows:
            launcher = self.find_launcher(w)
            if launcher is None:
                self.add_temporary(w)
            else:
                launcher.windows.append(w)
            
        else:
            self.add_temporary(w) # no launcher claimed it
        
        # 2. Remove unpinned launchers with no windows left
        for launcher in list(self.launchers):
            if not launcher.pinned and not launcher.windows:
                self.launchers.remove(launcher)
                launcher.button.destroy()
        
        # 3. Update how everything looks
        for launcher in self.launchers:
            set_class(launcher.button, "running", len(launcher.windows) > 0)
            set_class(launcher.button, "active", active in launcher.windows)
         
    def focus(self, window):
        stamp = Gtk.get_current_event_time()
        if window.is_minimized():
            window.unminimize(stamp)
        window.activate(stamp)
        
    def on_clicked(self, button, launcher):
            [(w.get_name(), w.is_minimized()) for w in launcher.windows])
        if not launcher.windows:
            try:
                launcher.info.launch([], None)
            except GLib.Error as e:
                print("launch failed:", e)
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
    
    def add_temporary(self, window):
        print("add_temporary:", window.get_name())
        info, desktop_id = find_app_info(window)
        if desktop_id is not None:
            for existing in self.launchers:
                if existing.desktop_id == desktop_id:
                    existing.keys |= window_keys(window)
                    existing.windows.append(window)
                    return
                    
        launcher = self.make_launcher(info, desktop_id, pinned=False, window=window)
        launcher.keys |= window_keys(window)
        self.launchers.append(launcher)
        self.box.pack_start(launcher.button, False, False, 0)
        launcher.button.show_all()
        launcher.windows.append(window)
        
        
    def on_button_press(self, button, event, launcher):
        if event.button != 3: # 3 = right click
            return False
        menu = Gtk.Menu()
        if launcher.desktop_id is None:
            item = Gtk.MenuItem(label="Can't pin (no launcher found)")
            item.set_sensitive(False)
        else:
            label = "Unpin from dock" if launcher.pinned else "Pin to dock"
            item = Gtk.MenuItem(label=label)
            item.connect("activate", self.on_toggle_pin, launcher)
        menu.append(item)
        menu.show_all()
        menu.popup_at_widget(button, Gdk.Gravity.EAST, Gdk.Gravity.NORTH_WEST, event)
        return True
        
    def on_toggle_pin (self, item, launcher):
        launcher.pinned = not launcher.pinned
        ids = [l.desktop_id for l in self.launchers if l.pinned and l.desktop_id]
        save_pinned(ids)
        self.refresh()
        
    def find_launcher(self, window):
        keys = window_keys(window)
        for launcher in self.launchers:
            if keys & launcher.keys:
                return launcher
        return None
#if __name__ == "__main__":
#    d = Dock()
#    d.show_all()
#    Gtk.main()
