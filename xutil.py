import subprocess
import gi
gi.require_version("GdkX11", "3.0")
from gi.repository import GdkX11 # noqa: F401 (needed for get_xid)

def set_strut(window, values):
    xid = window.get_window().get_xid()
    prop = "_NET_WM_STRUT_PARTIAL"
    subprocess.run([
        "xprop", "-id", str(xid),
        "-format", prop, "32" + "c" * 12,
        "-set", prop, ",".join(str(n) for n in values),
    ])
