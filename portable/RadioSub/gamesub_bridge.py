import json
import logging
import os
from pathlib import Path
import struct
import subprocess as sp
import threading
import time

HEADER = struct.Struct("<IIQqII")
RATE, CHANNELS, BLOCK = 44100, 2, 882
NEEDED = {"radio", "npc", "music", "police_unified"}
NO_WINDOW = getattr(sp, "CREATE_NO_WINDOW", 0)
QPC = lambda: time.perf_counter_ns() // 1000

def frame(kind, epoch=1, pts=0, payload=b""):
    if len(payload) > 16384:
        raise ValueError("invalid audio payload length")
    return HEADER.pack(0x52534156, kind, epoch, pts, len(payload), 0) + payload

def config(epoch=1, offset_ms=500):
    return frame(1, epoch, payload=json.dumps(dict(protocol=2, sample_rate=RATE,
        channels=CHANNELS, channel_mask=3, sample_format="f32le", offset_ms=offset_ms)).encode())

def argv(root):
    return [str(root/"runtime/python.exe"), "-B", "-m", "gamesub", "--resources",
            str(root/"resources.json"), "--language", "zh-Hans", "veyra-worker"]

def settings():
    env = dict(os.environ, GAMESUB_OBS_PORT="0", PYTHONIOENCODING="utf-8",
               OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1",
               NUMBA_NUM_THREADS="2")
    return env

class CaptionDisplay:
    # Keep recognition and UI threads separate; each lane has a bounded queue.
    def __init__(self):
        self.epoch = 1
        self.lock = threading.Lock()
        self.lanes = {name: {"current": None, "queue": [], "last": None}
                      for name in ("radio", "npc", "police")}

    @staticmethod
    def fresh(item, now):
        return isinstance(item, dict) and isinstance(item.get("valid_until_us"), int) and now < item["valid_until_us"]

    @staticmethod
    def duration_us(text):
        count = sum(not c.isspace() for c in text)
        return int(max(2.5, min(7.0, 1.5 + count * 0.13)) * 1_000_000)

    def enqueue(self, lane, text, key, now, natural_end):
        text = " ".join(str(text).split())[:260]
        if not text:
            return
        state = self.lanes[lane]
        key = (key, text)
        if key == state["last"]:
            # A confirmed longer end may extend, but never shorten, the line.
            cur = state["current"]
            if cur and cur["key"] == key:
                cur["until"] = max(cur["until"], min(natural_end, cur["start"] + 12_000_000))
            return
        state["last"] = key
        state["queue"].append({"text": text, "key": key, "received": now, "natural_end": natural_end})
        # Bound the backlog so captions do not fall indefinitely behind speech.
        if len(state["queue"]) > 4:
            state["queue"].pop(0)

    def receive(self, data):
        if data.get("epoch") != self.epoch:
            return
        now = QPC()
        with self.lock:
            if data.get("event") == "caption":
                if data.get("reason") in ("gap", "reset", "stale_pcm", "audio_format", "eof", "quit"):
                    for state in self.lanes.values():
                        state["queue"] = []
                        if data.get("reason") in ("reset", "audio_format", "eof", "quit"):
                            state.update(current=None, last=None)
                    return
                channels = data.get("channels") if "channels" in data else [data]
                for c in channels or []:
                    if not self.fresh(c, now):
                        continue
                    kind = str(c.get("channel") or c.get("source_kind") or "radio").lower()
                    lane = "police" if "police" in kind else "npc" if "npc" in kind else "radio"
                    text = c.get("translated_text") or c.get("translation") or c.get("source_text") or c.get("source") or ""
                    key = (kind, c.get("presentation_id"), c.get("audio_id"), c.get("cue_start_seconds"))
                    self.enqueue(lane, text, key, now, c["valid_until_us"])
            elif data.get("event") == "music":
                song = data.get("music")
                if self.fresh(song, now):
                    for cue in song.get("cues", []):
                        if cue.get("index") == song.get("current_index", -1):
                            text = cue.get("translation") or cue.get("original") or ""
                            key = ("music", song.get("audio_id"), song.get("current_index"))
                            self.enqueue("radio", text, key, now, song["valid_until_us"])
                            break

    def snapshot(self, now=None):
        now = QPC() if now is None else now
        result = {}
        with self.lock:
            for lane, state in self.lanes.items():
                current = state["current"]
                if current and now >= current["until"]:
                    state["current"] = current = None
                while current is None and state["queue"]:
                    item = state["queue"].pop(0)
                    if now - item["received"] > 10_000_000:
                        continue
                    item["start"] = now
                    item["until"] = max(now + self.duration_us(item["text"]),
                                        min(item["natural_end"], now + 12_000_000))
                    state["current"] = current = item
                result[lane] = current["text"] if current else ""
        return result

def end(p):
    if p is None:
        return
    try:
        if p.poll() is None:
            p.terminate()
        p.wait(timeout=2)
    except sp.TimeoutExpired:
        p.kill()
        p.wait(timeout=2)
    finally:
        for s in (p.stdin,p.stdout):
            if s:
                s.close()

def capture_new(pid, enabled, stop, state, overlay_dir, engine_dir):
    if not (engine_dir/"prepare-ready.txt").is_file():
        return False
    from array import array
    worker = cap = reader = None
    ready = threading.Event()
    done = threading.Event()
    healthy = threading.Event()
    display = CaptionDisplay()
    epoch = 1
    try:
        with (overlay_dir/"gamesub-r2-worker.log").open("ab") as err:
            worker = sp.Popen(argv(engine_dir), stdin=sp.PIPE, stdout=sp.PIPE, stderr=err,
                              bufsize=0, env=settings(), cwd=engine_dir, creationflags=NO_WINDOW)
            state["worker"] = worker
            def recv():
                counts = {"radio": 0, "npc": 0, "police": 0, "music": 0}
                seen = set()
                last_log = time.monotonic()
                try:
                    for raw in worker.stdout:
                        data = json.loads(raw.decode("utf-8"))
                        ev = data.get("event")
                        if ev == "caption" and data.get("epoch") == epoch:
                            for channel in data.get("channels", []):
                                kind = str(channel.get("channel", ""))
                                lane = "police" if "police" in kind else "npc" if "npc" in kind else "radio"
                                key = (kind, channel.get("presentation_id"), channel.get("audio_id"),
                                       channel.get("cue_start_seconds"))
                                if key not in seen:
                                    seen.add(key)
                                    counts[lane] += 1
                                    if len(seen) > 10000:
                                        seen.clear()
                        elif ev == "music" and data.get("music"):
                            counts["music"] += 1
                        if time.monotonic() - last_log >= 30:
                            logging.info("Caption channel events (cumulative): %s", counts)
                            last_log = time.monotonic()
                        if ev == "ready" and NEEDED <= set(data.get("channels",[])):
                            ready.set()
                        if ev == "resource_status":
                            if data.get("issues"):
                                logging.warning("GameSub r2 resource status: %s", data["issues"])
                                done.set()
                            if data.get("loaded")==len(NEEDED) and not data.get("issues"):
                                healthy.set()
                        if ev == "error":
                            logging.warning("GameSub r2 worker: %s", data.get("message"))
                            done.set()
                        display.receive(data)
                except (ValueError, OSError):
                    logging.exception("GameSub r2 event reader failed")
                finally:
                    logging.info("Caption channel events (final): %s", counts)
                    done.set()
            reader = threading.Thread(target=recv,daemon=True)
            reader.start()
            deadline = time.monotonic()+75
            while not (ready.is_set() and healthy.is_set()):
                if stop.wait(.08) or done.is_set() or time.monotonic()>deadline:
                    return False
            if not enabled.is_set():
                return False
            def write(blob):
                view=memoryview(blob)
                while view:
                    n=worker.stdin.write(view)
                    if not n: raise BrokenPipeError("GameSub input closed")
                    view=view[n:]
            from caption_layout import read as read_layout
            offset = read_layout(overlay_dir)["offset_ms"]
            write(config(epoch, offset))
            next_settings_check = time.monotonic() + 1
            with (overlay_dir/"gamesub-r2-audio.log").open("ab") as capture_err:
                cap = sp.Popen([str(overlay_dir/"loopback.exe"), str(pid)],
                               stdout=sp.PIPE, stderr=capture_err, creationflags=NO_WINDOW)
                state["capture"] = cap
                state["display"] = display
                logging.info("GameSub r2 ready: radio, music, NPC, police (PID %s)",pid)
                next_pts = None
                while not (stop.is_set() or done.is_set()):
                    pcm=cap.stdout.read(BLOCK*CHANNELS*2)
                    if len(pcm)!=BLOCK*CHANNELS*2 or not enabled.is_set():
                        break
                    if time.monotonic() >= next_settings_check:
                        new_offset = read_layout(overlay_dir)["offset_ms"]
                        if new_offset != offset:
                            offset = new_offset
                            write(config(epoch, offset))
                        next_settings_check = time.monotonic() + 1
                    now=QPC()-20000
                    if next_pts is None:
                        next_pts=now
                    elif abs(now-next_pts)>90000:
                        write(frame(5,epoch))
                        next_pts=now
                    floats=array("f",(x/32768.0 for x in array("h",pcm)))
                    write(frame(3,epoch,next_pts,floats.tobytes()))
                    next_pts+=20000
            return stop.is_set()
    except Exception:
        logging.exception("GameSub r2 stopped; use legacy captions")
        return False
    finally:
        state.pop("display",None)
        state.pop("capture",None)
        state.pop("worker",None)
        end(cap)
        if worker is not None:
            try:
                worker.stdin.close()
            except OSError:
                pass
        if reader is not None:
            reader.join(.5)
        end(worker)
