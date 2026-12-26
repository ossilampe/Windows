"""Symbol neben der Uhr und die Fensterfunktionen von Windows, ohne zusätzliche Pakete."""
import ctypes
from ctypes import wintypes as w

user32 = ctypes.WinDLL("user32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

CLASS = "STL-Copilot-Symbol"
WM_DESTROY, WM_CLOSE, WM_ENDSESSION, WM_NULL = 0x02, 0x10, 0x16, 0x00
WM_LBUTTONUP, WM_RBUTTONUP, WM_CONTEXTMENU = 0x202, 0x205, 0x7B
WM_TRAY, WM_SHOW, WM_QUIT_APP = 0x8001, 0x8002, 0x8003  # die letzten beiden schickt ein zweites Exemplar
NIN_BALLOONUSERCLICK = 0x405
LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
ENUMPROC = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)


class WNDCLASS(ctypes.Structure):
    _fields_ = [("style", w.UINT), ("proc", WNDPROC), ("clsExtra", ctypes.c_int), ("wndExtra", ctypes.c_int),
                ("instance", w.HINSTANCE), ("icon", w.HICON), ("cursor", w.HANDLE), ("brush", w.HBRUSH),
                ("menu", w.LPCWSTR), ("name", w.LPCWSTR)]


class NOTIFYICONDATA(ctypes.Structure):
    _fields_ = [("size", w.DWORD), ("hwnd", w.HWND), ("id", w.UINT), ("flags", w.UINT), ("message", w.UINT),
                ("icon", w.HICON), ("tip", w.WCHAR * 128), ("state", w.DWORD), ("mask", w.DWORD),
                ("info", w.WCHAR * 256), ("version", w.UINT), ("title", w.WCHAR * 64), ("infoFlags", w.DWORD),
                ("guid", ctypes.c_byte * 16), ("balloon", w.HICON)]


def _sig(lib, name, res, *args):
    f = getattr(lib, name)
    f.restype, f.argtypes = res, args


for _n, _r, _a in (
        ("DefWindowProcW", LRESULT, (w.HWND, w.UINT, w.WPARAM, w.LPARAM)),
        ("RegisterClassW", w.ATOM, (ctypes.POINTER(WNDCLASS),)),
        ("CreateWindowExW", w.HWND, (w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                     ctypes.c_int, w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID)),
        ("DestroyWindow", w.BOOL, (w.HWND,)),
        ("LoadImageW", w.HANDLE, (w.HINSTANCE, w.LPCWSTR, w.UINT, ctypes.c_int, ctypes.c_int, w.UINT)),
        ("CreatePopupMenu", w.HMENU, ()),
        ("AppendMenuW", w.BOOL, (w.HMENU, w.UINT, ctypes.c_size_t, w.LPCWSTR)),
        ("SetMenuDefaultItem", w.BOOL, (w.HMENU, w.UINT, w.UINT)),
        ("TrackPopupMenu", ctypes.c_int, (w.HMENU, w.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.HWND, w.LPVOID)),
        ("DestroyMenu", w.BOOL, (w.HMENU,)),
        ("GetCursorPos", w.BOOL, (ctypes.POINTER(w.POINT),)),
        ("FindWindowW", w.HWND, (w.LPCWSTR, w.LPCWSTR)),
        ("PostMessageW", w.BOOL, (w.HWND, w.UINT, w.WPARAM, w.LPARAM)),
        ("GetMessageW", ctypes.c_int, (ctypes.POINTER(w.MSG), w.HWND, w.UINT, w.UINT)),
        ("DispatchMessageW", LRESULT, (ctypes.POINTER(w.MSG),)),
        ("PostQuitMessage", None, (ctypes.c_int,)),
        ("RegisterWindowMessageW", w.UINT, (w.LPCWSTR,)),
        ("EnumWindows", w.BOOL, (ENUMPROC, w.LPARAM)),
        ("GetWindowThreadProcessId", w.DWORD, (w.HWND, ctypes.POINTER(w.DWORD))),
        ("GetWindowTextLengthW", ctypes.c_int, (w.HWND,)),
        ("IsWindowVisible", w.BOOL, (w.HWND,)), ("IsIconic", w.BOOL, (w.HWND,)),
        ("ShowWindow", w.BOOL, (w.HWND, ctypes.c_int)), ("SetForegroundWindow", w.BOOL, (w.HWND,)),
        ("AllowSetForegroundWindow", w.BOOL, (w.DWORD,)), ("GetSystemMetrics", ctypes.c_int, (ctypes.c_int,)),
        ("MessageBoxW", ctypes.c_int, (w.HWND, w.LPCWSTR, w.LPCWSTR, w.UINT))):
    _sig(user32, _n, _r, *_a)
_sig(shell32, "Shell_NotifyIconW", w.BOOL, w.DWORD, ctypes.POINTER(NOTIFYICONDATA))
_sig(kernel32, "GetModuleHandleW", w.HMODULE, w.LPCWSTR)
_sig(kernel32, "CreateMutexW", w.HANDLE, w.LPVOID, w.BOOL, w.LPCWSTR)
_sig(kernel32, "OpenMutexW", w.HANDLE, w.DWORD, w.BOOL, w.LPCWSTR)
_sig(kernel32, "CloseHandle", w.BOOL, w.HANDLE)


def message(title, text, error=True):
    user32.MessageBoxW(None, text, title, 0x10 if error else 0x40)


# ---------------------------------------------------------------- Nur ein Exemplar
def claim(name):
    """True, wenn dieses Exemplar das erste ist. Der Mutex lebt bis zum Programmende."""
    claim.handle = kernel32.CreateMutexW(None, False, name)
    return ctypes.get_last_error() != 183


def exists(name):
    h = kernel32.OpenMutexW(0x100000, False, name)
    if h:
        kernel32.CloseHandle(h)
    return bool(h)


def tell(title, msg):
    """Nachricht an das laufende Exemplar; False, wenn noch keines bereit ist."""
    hwnd = user32.FindWindowW(CLASS, title)
    if not hwnd:
        return False
    pid = w.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    user32.AllowSetForegroundWindow(pid.value)
    return bool(user32.PostMessageW(hwnd, msg, 0, 0))


# ---------------------------------------------------------------- Fenster eines Prozesses
def windows_of(pid):
    out = []

    def each(hwnd, _):
        p = w.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid and user32.IsWindowVisible(hwnd) and user32.GetWindowTextLengthW(hwnd):
            out.append(hwnd)
        return True
    user32.EnumWindows(ENUMPROC(each), 0)
    return out


def to_front(hwnd):
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)
    user32.SetForegroundWindow(hwnd)


def close(hwnd):
    user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)


# ---------------------------------------------------------------- Symbol
class Tray:
    """Läuft im Hauptthread. `menu` ist eine Liste aus (Text, Funktion), None ist eine Trennlinie."""

    def __init__(self, title, icon, menu, on_open, on_quit):
        self.title, self.menu, self.on_open, self.on_quit = title, menu, on_open, on_quit
        self.proc = WNDPROC(self.handle)  # Verweis halten, sonst räumt Python die Funktion weg
        inst = kernel32.GetModuleHandleW(None)
        cls = WNDCLASS(proc=self.proc, instance=inst, name=CLASS)
        user32.RegisterClassW(ctypes.byref(cls))
        self.restart = user32.RegisterWindowMessageW("TaskbarCreated")
        self.hwnd = user32.CreateWindowExW(0, CLASS, title, 0, 0, 0, 0, 0, None, None, inst, None)
        if not self.hwnd:
            raise ctypes.WinError(ctypes.get_last_error())
        # LR_LOADFROMFILE, passende Größe für die Bildschirmskalierung
        self.icon = user32.LoadImageW(None, str(icon), 1, user32.GetSystemMetrics(49), user32.GetSystemMetrics(50), 0x10)
        self.notify(0)

    def notify(self, action, info=""):
        d = NOTIFYICONDATA(size=ctypes.sizeof(NOTIFYICONDATA), hwnd=self.hwnd, id=1, flags=1 | 2 | 4 | (0x10 if info else 0),
                           message=WM_TRAY, icon=self.icon, tip=self.title, info=info, title=self.title if info else "")
        return shell32.Shell_NotifyIconW(action, ctypes.byref(d))

    def balloon(self, text):
        self.notify(1, text)

    def popup(self):
        m, at = user32.CreatePopupMenu(), w.POINT()
        for i, item in enumerate(self.menu, 1):
            user32.AppendMenuW(m, 0 if item else 0x800, i, item[0] if item else None)
        user32.SetMenuDefaultItem(m, 1, 0)
        user32.GetCursorPos(ctypes.byref(at))
        user32.SetForegroundWindow(self.hwnd)  # sonst bleibt das Menü beim Klick daneben stehen
        n = user32.TrackPopupMenu(m, 0x100 | 0x02 | 0x20, at.x, at.y, 0, self.hwnd, None)
        user32.PostMessageW(self.hwnd, WM_NULL, 0, 0)
        user32.DestroyMenu(m)
        if n:
            self.menu[n - 1][1]()

    def quit(self):
        user32.DestroyWindow(self.hwnd)

    def handle(self, hwnd, msg, wp, lp):
        if msg == WM_TRAY:
            if lp in (WM_LBUTTONUP, NIN_BALLOONUSERCLICK):
                self.on_open()
            elif lp in (WM_RBUTTONUP, WM_CONTEXTMENU):
                self.popup()
        elif msg == WM_SHOW:
            self.on_open()
        elif msg in (WM_QUIT_APP, WM_CLOSE):
            self.quit()
        elif msg == WM_ENDSESSION and wp:
            self.on_quit()  # nach der Rückkehr beendet Windows den Prozess
        elif msg == WM_DESTROY:
            self.notify(2)
            user32.PostQuitMessage(0)
        elif msg == self.restart:
            self.notify(0)  # Explorer wurde neu gestartet
        else:
            return user32.DefWindowProcW(hwnd, msg, wp, lp)
        return 0

    def loop(self):
        msg = w.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.DispatchMessageW(ctypes.byref(msg))
