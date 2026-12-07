"""Offline manual LARP replacement used by the portable launcher."""
import csv
import ctypes
import hashlib
import mmap
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
LIMIT = 256 * 1024**2

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def verify_larp(path, original_name):
    if Path(original_name).suffix.casefold() != ".exe" or not path.is_file() or not 256 <= path.stat().st_size <= LIMIT:
        raise ValueError("请选择已解压的 DelusionFix EXE（不要拖 ZIP 或文件夹）。")
    with path.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        offset, = struct.unpack_from("<I", data, 0x3c)
        if data[:2] != b"MZ" or offset < 64 or offset+26 > len(data) or data[offset:offset+4] != b"PE\0\0":
            raise ValueError("这不是有效的 Windows EXE。")
        machine, = struct.unpack_from("<H", data, offset+4)
        flags, optional = struct.unpack_from("<HH", data, offset+22)
        if machine != 0x8664 or not flags & 2 or flags & 0x2000 or optional != 0x20b:
            raise ValueError("请选择 LARP 的 Windows x64 EXE，不是 DLL 或其他平台版本。")
        name = Path(original_name).stem.casefold()
        named = re.search(r"(?<![a-z])larp(?![a-z])",name) is not None
        markers = (b"LARP_PIPELINE", b"LARP_PROMPTS", b"LARP_CONTROLS", b"larp.exe", b"larp-gpu", b"larp_gpu")
        matched = sum(data.find(key)>=0 for key in markers)
        if not (named or matched >= 2):
            raise ValueError("文件名和程序标记都无法识别为 LARP；请拖原包里的 larp.exe。")

def process_image(pid):
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes = (
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)
    )
    kernel.QueryFullProcessImageNameW.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel.CloseHandle.restype = wintypes.BOOL
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return None
    try:
        buf = ctypes.create_unicode_buffer(32768)
        size = wintypes.DWORD(len(buf))
        return Path(buf.value) if kernel.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)) else None
    finally:
        kernel.CloseHandle(handle)

def idle(active):
    exe = Path(os.environ["SystemRoot"]) / "System32" / "tasklist.exe"
    try:
        report = subprocess.run([str(exe), "/FI", "IMAGENAME eq larp.exe", "/FO", "CSV", "/NH"],
                                check=True, capture_output=True, timeout=8,
                                creationflags=subprocess.CREATE_NO_WINDOW)
    except (OSError, subprocess.SubprocessError):
        return  # The actual atomic replacement still enforces Windows file locks.
    for row in csv.reader(report.stdout.decode("utf-8", "replace").splitlines()):
        if len(row) < 2 or row[0].strip().casefold() != "larp.exe" or not row[1].strip().isascii() or not row[1].strip().isdigit():
            continue
        pid = int(row[1])
        running = process_image(pid)
        if running is None:
            continue
        try:
            matches = os.path.samefile(active, running)
        except OSError:
            matches = os.path.normcase(os.path.abspath(active)) == os.path.normcase(os.path.abspath(running))
        if matches:
            raise ValueError(f"这份便携包正在运行或预热（PID {pid}）：{active}。请正常退出后再更新。")

def replace_active(new, active):
    try:
        os.replace(new, active)
    except OSError as exc:
        code = getattr(exc, "winerror", None)
        if code in (32, 33, 1224):
            raise ValueError(f"目标 EXE 被其他程序占用（Windows 错误 {code}）：{active}。当前 EXE 未替换。") from exc
        if code == 5:
            raise ValueError(f"Windows 拒绝替换目标 EXE（错误 5）：{active}。请检查该文件是否被占用、为只读，或目录是否可写。当前 EXE 未替换。") from exc
        raise

def plain(path):
    if path.is_symlink() or getattr(path.stat(follow_symlinks=False),"st_file_attributes",0)&1024:
        raise ValueError("目录或 EXE 是链接，未替换。")

KNOWN_BUILDS = {
    "059d87aea6f4af288017eb22ea536ea2d0f246652bfe246a9341183677895296":
        ("DelusionFix v1.6.0 8GB", "Windows NVIDIA 上游发布版", "1aa6a9f8e65bcebf7a19d6f239d749af8185c49a"),
    "b3cba7b123711ccf2f83a645672c425557b4bf23581136265ffda15e9290cc62":
        ("v1.2.1", "Windows NVIDIA 便携自编译", "2d63cd79"),
    "2d5aab6be6af16e9c6c86c825620a9f0a4419eed908ec9e3626fed11199ef492":
        ("v1.2.2", "Windows NVIDIA 便携自编译", "3a4c0c7829b8d07d7fb9cdcdf45763f685686468"),
    "992b746e02ed29ac90e1a77a85eea6949b4ff198c163a694ed7e329a00ac6278":
        ("v1.2.2", "Windows NVIDIA 上游发布版", "3a4c0c7829b8d07d7fb9cdcdf45763f685686468"),
}

# Only builds validated against this DelusionFix shader/runtime base.
COMPATIBLE_EXES = {
    "059d87aea6f4af288017eb22ea536ea2d0f246652bfe246a9341183677895296",
}

def require_compatible(sha):
    if sha in COMPATIBLE_EXES:
        return
    known = KNOWN_BUILDS.get(sha)
    if known and not known[0].startswith("DelusionFix "):
        raise ValueError("这是 LARP 原版或 L 组构建，不会覆盖 DelusionFix。请用对应整包，再导入迁移包。")
    raise ValueError("未核实这个 EXE 与当前 DelusionFix 底包的着色器和运行库兼容，未替换。请使用对应整包，再导入迁移包。")

def prepare_build_info(stage, sha):
    """Describe the installed EXE only, without executing it or trusting its name."""
    report = ROOT / "构建信息.txt"
    if report.exists() or report.is_symlink():
        plain(report)
    known = KNOWN_BUILDS.get(sha)
    title = ((known[0] if known[0].startswith("DelusionFix ") else "LARP " + known[0]) + f" ({known[1]})") if known else "LARP 当前 EXE：版本未识别"
    if known and report.is_file():
        old_text = report.read_text(encoding="utf-8-sig", errors="replace")
        current_sha = f"当前 EXE SHA-256：{sha}".casefold()
        version_on_first_line = re.match(
            r"^LARP " + re.escape(known[0]) + r"(?=\s|$)", old_text
        )
        if current_sha in old_text.casefold() or (
            version_on_first_line and f"本地构建 SHA-256：{sha}".casefold() in old_text.casefold()
        ):
            return report, None, title
    lines = [title, f"当前 EXE SHA-256：{sha.upper()}"]
    if known:
        lines.append(f"上游基线：{known[2]}")
    else:
        lines.append("此哈希不在工具箱的已核实版本表中，不能用文件名推断版本。")
    lines.append("以上只描述 bin/larp.exe。对应源码、着色器及其他底包文件未随 EXE 替换。")
    temp = stage / "build-info.txt"
    temp.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")
    return report, temp, title

def publish_build_info(report, temp, title):
    if temp is not None:
        os.replace(temp, report)
        print(f"构建信息已同步：{title}")



def main():
    print("先退出这份便携包的游戏和预热。拖入与当前底包匹配的 DelusionFix EXE；校验通过才替换。")
    raw = input("EXE 路径（直接回车取消）：").strip().strip('"')
    if not raw:
        return
    given = Path(raw)
    candidate = given.resolve()
    verify_larp(candidate, given.name)
    candidate_digest = digest(candidate)
    require_compatible(candidate_digest)
    bindir = ROOT/"bin"
    active = bindir/"larp.exe"
    plain(bindir)
    plain(active)
    idle(active)
    try:
        lock = (bindir/".larp-exe-update.lock").open("xb")
    except FileExistsError:
        raise ValueError("另一个更新窗口正在使用便携包；关闭后再试。") from None
    try:
        old_digest = digest(active)
        if candidate_digest == old_digest:
            with tempfile.TemporaryDirectory(prefix=".larp-info-", dir=ROOT) as tmp:
                publish_build_info(*prepare_build_info(Path(tmp), old_digest))
            print("EXE 已相同，无需替换。")
            return
        with tempfile.TemporaryDirectory(prefix=".larp-exe-",dir=bindir) as tmp:
            stage = Path(tmp)
            new, old = stage/"incoming.exe", stage/"previous.exe"
            shutil.copyfile(candidate, new)
            verify_larp(new, given.name)
            new_digest = digest(new)
            if new_digest != candidate_digest:
                raise ValueError("复制时来源文件有变化，未替换。")
            require_compatible(new_digest)
            shutil.copyfile(active,old)
            if digest(old)!=old_digest or digest(active)!=old_digest:
                raise ValueError("现有 EXE 刚被改动，请再试。")
            idle(active)
            backup_dir=ROOT/"update-backup"
            backup_dir.mkdir(exist_ok=True)
            plain(backup_dir)
            os.replace(old,backup_dir/"larp.previous.exe")
            report, info, title = prepare_build_info(stage, new_digest)
            replace_active(new, active)
            try:
                publish_build_info(report, info, title)
            except OSError as exc:
                raise ValueError("EXE 已替换，但构建信息无法写入；检查文件权限，再拖入同一 EXE 补写。") from exc
        print("替换完成。存档、设置与缓存未改动。")
    finally:
        lock.close()
        (bindir/".larp-exe-update.lock").unlink(missing_ok=True)

if __name__ == "__main__":
    try:
        main()
    except (Exception, KeyboardInterrupt) as exc:
        print(f"未完成：{exc}")
        raise SystemExit(1)
