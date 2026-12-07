
import ctypes as ct
import queue
import threading
from ctypes import wintypes as wt

# In this process only F1 and F6 are handled, only for the launched game PID.
# No input is logged, and all other keys continue through the hook chain.
F1, F6 = 0x70, 0x75
ENTER = 0x0D
SYSKEYDOWN, SYSKEYUP = 0x104, 0x105
KEYDOWN, KEYUP = 0x100, 0x101
ALT_CONTEXT, PREVIOUS, TRANSITION = 1 << 29, 1 << 30, 1 << 31
ALT_DOWN = 0x20
LRESULT = ct.c_ssize_t
PROC = ct.WINFUNCTYPE(LRESULT, ct.c_int, wt.WPARAM, wt.LPARAM)

class KeyboardEvent(ct.Structure):
    _fields_ = [('vkCode', wt.DWORD), ('scanCode', wt.DWORD), ('flags', wt.DWORD),
                ('time', wt.DWORD), ('extraInfo', ct.c_size_t)]

def foreground_game(u32, pid):
    front = u32.GetForegroundWindow()
    owner = wt.DWORD()
    if front and u32.GetWindowThreadProcessId(front, ct.byref(owner)):
        if owner.value == pid:
            return front
    return None

class GameKeys:
    def __init__(self, u32, pid):
        self.u32 = u32
        self.pid = pid
        self.held = set()
        self.hud_toggles = queue.SimpleQueue()
        self.handle = None
        self.callback = PROC(self.dispatch)
        u32.SetWindowsHookExW.argtypes = [ct.c_int, PROC, wt.HINSTANCE, wt.DWORD]
        u32.SetWindowsHookExW.restype = wt.HANDLE
        u32.CallNextHookEx.argtypes = [wt.HANDLE, ct.c_int, wt.WPARAM, wt.LPARAM]
        u32.CallNextHookEx.restype = LRESULT
        u32.UnhookWindowsHookEx.argtypes = [wt.HANDLE]
        u32.UnhookWindowsHookEx.restype = wt.BOOL
        u32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
        u32.PostMessageW.restype = wt.BOOL
        u32.GetWindowThreadProcessId.argtypes = [wt.HWND, ct.POINTER(wt.DWORD)]
        u32.GetWindowThreadProcessId.restype = wt.DWORD
        u32.GetForegroundWindow.restype = wt.HWND

    def install(self):
        kernel = ct.WinDLL('kernel32', use_last_error=True)
        kernel.GetModuleHandleW.argtypes = [wt.LPCWSTR]
        kernel.GetModuleHandleW.restype = wt.HMODULE
        ct.set_last_error(0)
        self.handle = self.u32.SetWindowsHookExW(13, self.callback, kernel.GetModuleHandleW(None), 0)
        if not self.handle:
            raise ct.WinError(ct.get_last_error())

    def start(self):
        ready = threading.Event()
        self.error = None
        def pump():
            try:
                self.install()
            except OSError as exc:
                self.error = exc
            finally:
                ready.set()
            if not self.handle:
                return
            msg = wt.MSG()
            try:
                while self.u32.GetMessageW(ct.byref(msg), None, 0, 0) > 0:
                    self.u32.TranslateMessage(ct.byref(msg))
                    self.u32.DispatchMessageW(ct.byref(msg))
            finally:
                self.close()
        threading.Thread(target=pump, daemon=True, name='LARP hotkeys').start()
        if not ready.wait(3):
            raise OSError('Hotkey worker startup timed out')
        if self.error:
            raise self.error

    def close(self):
        if self.handle:
            self.u32.UnhookWindowsHookEx(self.handle)
            self.handle = None

    def handle_key(self, vk, flags, message):
        if vk not in (F1, F6):
            return False
        if message in (KEYUP, SYSKEYUP):
            if vk in self.held:
                self.held.discard(vk)
                return True
            return False
        if message != KEYDOWN or flags & ALT_DOWN:
            return False
        front = foreground_game(self.u32, self.pid)
        if not front:
            return False
        if vk in self.held:
            return True
        if vk == F1:
            # Reuse the original program's borderless Alt+Enter action.
            # Do not press or inject any physical keys.
            bits = ALT_CONTEXT | (0x1C << 16) | 1
            if not self.u32.PostMessageW(front, SYSKEYDOWN, ENTER, bits):
                return False
            self.u32.PostMessageW(front, SYSKEYUP, ENTER, ct.c_int32(bits | PREVIOUS | TRANSITION).value)
        else:
            self.hud_toggles.put(True)
        self.held.add(vk)
        return True

    def pop_hud_toggle(self):
        toggle = False
        while True:
            try:
                self.hud_toggles.get_nowait()
                toggle = not toggle
            except queue.Empty:
                return toggle

    def dispatch(self, code, message, data):
        if code == 0 and data:
            try:
                k = ct.cast(data, ct.POINTER(KeyboardEvent)).contents
                if self.handle_key(k.vkCode, k.flags, message):
                    return 1
            except (ValueError, OSError):
                pass
        return self.u32.CallNextHookEx(None, code, message, data)
