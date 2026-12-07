"""LARP radio caption overlay. Captures only the launched game's output."""
import ctypes as ct
import ctypes.wintypes as w
import logging
import subprocess
import os
from pathlib import Path
import sys
import threading
import time

ROOT = Path(__file__).resolve().parent
# Embedded Python uses a ._pth file and does not add the script directory.
sys.path[:0] = [str(ROOT), str(ROOT.parent)]
logging.basicConfig(filename=ROOT / "radio.log", encoding="utf-8", level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")

def capture(pid, enabled, stop, state):
    try:
        from gamesub_bridge import capture_new
        from install_subtitles import location
        ok = capture_new(pid, enabled, stop, state, ROOT, location())
        if not ok and not stop.is_set() and enabled.is_set():
            logging.warning("GameSub r2 unavailable or audio capture ended")
    except Exception:
        logging.exception("GameSub r2 failed")


NOTICE_STYLE = {"x": 0.32, "y": 0.055, "width": 0.36, "size": 25, "align": "center"}
def caption_notice(enabled, failed=False):
    if not enabled:
        return "字幕已关闭", "#FFE1A8"
    if failed:
        return "字幕未能启动", "#FFADAD"
    return "字幕已开启", "#B7F7DD"

def overlay(pid, check=False):
    # Reuse the formal HUD's tested Windows declarations, not its frame loop.
    from hud import u32, g32, k32, WNDPROC, WNDCLASSEXW, PAINTSTRUCT, rgb
    def bind(lib, name, result, *args):
        f = getattr(lib, name)
        f.restype, f.argtypes = result, args
        return f
    handle = bind(k32, "OpenProcess", w.HANDLE, w.DWORD,w.BOOL,w.DWORD)(0x100000,False,pid)
    if not handle:
        raise OSError("game process unavailable")
    wait = bind(k32,"WaitForSingleObject",w.DWORD,w.HANDLE,w.DWORD)
    fg = bind(u32,"GetForegroundWindow",w.HWND)
    owner = bind(u32,"GetWindowThreadProcessId",w.DWORD,w.HWND,ct.POINTER(w.DWORD))
    rect = bind(u32,"GetClientRect",w.BOOL,w.HWND,ct.POINTER(w.RECT))
    toscreen = bind(u32,"ClientToScreen",w.BOOL,w.HWND,ct.POINTER(w.POINT))
    fill = bind(u32,"FillRect",ct.c_int,w.HDC,ct.POINTER(w.RECT),w.HBRUSH)
    draw = bind(u32,"DrawTextW",ct.c_int,w.HDC,w.LPCWSTR,ct.c_int,ct.POINTER(w.RECT),w.UINT)
    choose = bind(g32,"SelectObject",w.HANDLE,w.HDC,w.HANDLE)
    getstock = bind(g32,"GetStockObject",w.HANDLE,ct.c_int)
    fontmake = bind(g32,"CreateFontW",w.HANDLE,*([ct.c_int]*13),w.LPCWSTR)
    layer = bind(u32,"SetLayeredWindowAttributes",w.BOOL,w.HWND,w.DWORD,w.BYTE,w.DWORD)
    move = bind(u32,"SetWindowPos",w.BOOL,w.HWND,w.HWND,*([ct.c_int]*4),w.UINT)
    brush = bind(g32,"CreateSolidBrush",w.HANDLE,w.DWORD)(rgb(255,0,255))
    statuses = {}
    @WNDPROC
    def wnd(hwnd,msg,wp,lp):
        if msg == 0x84:
            return -1
        if msg == 0x000F:
            paint = PAINTSTRUCT()
            dc = u32.BeginPaint(hwnd,ct.byref(paint))
            area = w.RECT()
            rect(hwnd,ct.byref(area)); fill(dc,ct.byref(area),brush)
            status = statuses.get(int(hwnd), {"line":"", "font":None})
            area.left += 14; area.right -= 14; area.top += 7; area.bottom -= 7
            old = choose(dc,status["font"]) if status["font"] else None
            g32.SetBkMode(dc,1)
            g32.SetTextColor(dc,rgb(1,1,1))
            flags=0x0010|0x0800|{"left":0,"center":1,"right":2}.get(status.get("align"),1)
            for dx,dy in ((-1,-1),(-1,1),(1,-1),(1,1)):
                shadow=w.RECT(area.left+dx,area.top+dy,area.right+dx,area.bottom+dy)
                draw(dc,status["line"],-1,ct.byref(shadow),flags)
            color=status.get("color", "#F7F7F7")
            red,green,blue=(int(color[i:i+2],16) for i in (1,3,5))
            if (red,green,blue)==(255,0,255): red=254
            g32.SetTextColor(dc,rgb(red,green,blue))
            draw(dc,status["line"],-1,ct.byref(area),flags)
            if old: choose(dc,old)
            u32.EndPaint(hwnd,ct.byref(paint))
            return 0
        return u32.DefWindowProcW(hwnd,msg,wp,lp)
    try:
        bind(u32,"SetProcessDPIAware",w.BOOL)()
    except OSError:
        pass
    inst=k32.GetModuleHandleW(None)
    wc=WNDCLASSEXW(); wc.cbSize=ct.sizeof(wc); wc.lpfnWndProc=wnd; wc.hInstance=inst
    wc.lpszClassName="DarnerRadioSubtitle"
    if not u32.RegisterClassExW(ct.byref(wc)):
        raise ct.WinError(ct.get_last_error())
    windows = {}
    for lane in ("radio", "npc", "police", "notice"):
        hwnd=u32.CreateWindowExW(0x08000000|0x00080000|0x20|0x80|8,wc.lpszClassName,
            "Darner Radio Captions",0x80000000,0,0,10,10,None,None,inst,None)
        if not hwnd or not layer(hwnd,rgb(255,0,255),255,1):
            raise ct.WinError(ct.get_last_error())
        windows[lane]=hwnd
        statuses[int(hwnd)]={"line":"", "font":None}
    destroy = bind(u32,"DestroyWindow",w.BOOL,w.HWND)
    if check:
        for hwnd in windows.values(): destroy(hwnd)
        g32.DeleteObject(brush); k32.CloseHandle(handle); print("overlay: Win32 windows OK"); return
    from install_subtitles import location
    ready_marker=location() / "prepare-ready.txt"
    enabled=threading.Event(); enabled.set()
    stop=threading.Event(); state={}
    def start_capture(flag, results):
        job=threading.Thread(target=capture,args=(pid,enabled,flag,results),daemon=True)
        job.start()
        return job
    def stop_capture(flag, results):
        flag.set()
        cap=results.get("capture")
        if cap is not None and cap.poll() is None:
            cap.terminate()
    thread=start_capture(stop,state) if ready_marker.is_file() else None
    from caption_layout import read as read_layout
    previous={}; pressed=False; settings_pressed=False; fonts={}; msg=w.MSG()
    layout=read_layout(ROOT); layout_check=0
    hint_until=0.0
    failed_state=None
    try:
        while wait(handle,0)==0x102:
            while u32.PeekMessageW(ct.byref(msg),None,0,0,1):
                u32.TranslateMessage(ct.byref(msg)); u32.DispatchMessageW(ct.byref(msg))
            active=fg(); p=w.DWORD()
            has_focus=bool(active and owner(active,ct.byref(p)) and p.value==pid)
            toggle=bool(u32.GetAsyncKeyState(0x74)&0x8000)
            now=time.monotonic()
            if has_focus and toggle and not pressed and not ready_marker.is_file():
                hint_until=now+2.2
            elif has_focus and toggle and not pressed:
                if thread is None:
                    enabled.set()
                    stop=threading.Event(); state={}
                    thread=start_capture(stop,state)
                elif enabled.is_set():
                    enabled.clear()
                    stop_capture(stop,state)
                    state={}
                else:
                    enabled.set()
                    stop=threading.Event(); state={}
                    thread=start_capture(stop,state)
                hint_until=now+2.2
                logging.info("Radio subtitles %s","on" if enabled.is_set() else "off")
            if thread is not None and ready_marker.is_file() and enabled.is_set() and not thread.is_alive() and not stop.is_set() and failed_state is not state:
                failed_state=state
                if has_focus:
                    hint_until=now+2.2
            pressed=toggle
            settings_key=bool(has_focus and (u32.GetAsyncKeyState(0x71)&0x8000))
            if settings_key and not settings_pressed:
                subprocess.Popen([os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                    "System32", "WindowsPowerShell", "v1.0", "powershell.exe"),
                    "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ROOT/"caption_settings.ps1")],
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            settings_pressed=settings_key
            if time.monotonic() >= layout_check:
                updated=read_layout(ROOT)
                if updated!=layout:
                    layout=updated
                layout_check=time.monotonic()+0.5
            display=state.get("display")
            lines={name: "" for name in windows}
            if display and enabled.is_set() and has_focus:
                snapshot=display.snapshot()
                lines={name: " ".join(snapshot.get(name, "").split())[:260] for name in windows}
            hint_color = None
            if has_focus and now < hint_until:
                if ready_marker.is_file():
                    lines["notice"], hint_color = caption_notice(enabled.is_set(), failed_state is state)
                else:
                    lines["notice"], hint_color = "字幕包未安装", "#FFE1A8"
            r=w.RECT(); p0=w.POINT(0,0)
            available=bool(active and rect(active,ct.byref(r)) and toscreen(active,ct.byref(p0)))
            for lane, hwnd in windows.items():
                line=lines[lane]
                if line and available:
                    spec={**NOTICE_STYLE, "color": hint_color} if lane == "notice" else layout[lane]
                    fs=max(12,min(80,round(spec["size"]*r.bottom/1080)))
                    if lane not in fonts or fonts[lane][0]!=fs:
                        if lane in fonts: g32.DeleteObject(fonts[lane][1])
                        font=fontmake(-fs,0,0,0,700,0,0,0,1,0,0,5,0,"Microsoft YaHei")
                        fonts[lane]=(fs,font)
                        statuses[int(hwnd)]["font"]=font
                    width=max(1,min(r.right-1,round(r.right*spec["width"])))
                    height=fs*2+16 if lane == "notice" else fs*4+18
                    x=p0.x+min(r.right-width,round(r.right*spec["x"]))
                    y=p0.y+max(0,min(r.bottom-height,round(r.bottom*spec["y"])))
                    geom=(x,y,width,height)
                    current=(line,geom,spec["align"],fs,spec["color"])
                    if previous.get(lane)!=current:
                        statuses[int(hwnd)].update(line=line,align=spec["align"],color=spec["color"])
                        move(hwnd,w.HWND(-1),*geom,0x10|0x40); u32.InvalidateRect(hwnd,None,True)
                        previous[lane]=current
                elif lane in previous:
                    u32.ShowWindow(hwnd,0); previous.pop(lane,None)
            time.sleep(.04)
    finally:
        stop_capture(stop,state)
        if thread is not None:
            thread.join(2)
        for hwnd in windows.values(): destroy(hwnd)
        g32.DeleteObject(brush)
        for _, font in fonts.values(): g32.DeleteObject(font)
        k32.CloseHandle(handle)

def main():
    if len(sys.argv)==2 and sys.argv[1]=="--overlay-check":
        assert [caption_notice(*args)[0] for args in [(False,), (True,), (True, True)]] == [
            "字幕已关闭", "字幕已开启", "字幕未能启动"]
        overlay(os.getpid(), check=True)
        return
    if len(sys.argv)==2:
        overlay(int(sys.argv[1]))


if __name__=="__main__":
    try:
        main()
    except Exception:
        logging.exception("Could not initialize LARP radio subtitles")
        raise




