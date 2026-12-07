"""Install a verified GameSub author archive outside the portable folder."""
import hashlib, os, re, shutil, stat, subprocess, sys, tempfile
from pathlib import Path
from zipfile import ZipFile, BadZipFile

URL = "https://pan.quark.cn/s/fa800162560c?pwd=69Lf"
ARCHIVE = "GameSub-2.2.2-2.2.4-完整包-含数据库-20261206-r2.zip"
DIGEST = "f0713f6efc418483832967ab5cb9bf49c6d0bcd5d786ffd0bc1b77c4c4ef3131"
RECIPE = "1a95e280afefcadf4134599e6294938c0932752dac9031ef05d02e5e6be1586e"
REQUIRED = ("runtime/python.exe","resources.json","radio/tracks.sqlite",
            "npc/fingerprints.sqlite","music/tracks.sqlite","police/unified.tracks.sqlite",
            "police/police-metadata.sqlite")
RESERVED = re.compile(r"(?i)(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)")

def location():
    root = Path(os.environ["LOCALAPPDATA"])
    if not root.is_absolute():
        raise ValueError("找不到本地应用数据目录。")
    return root / "LARP" / "PortableSubtitles" / "GameSub-r2"

def ready(path):
    try:
        return ((path/"prepare-ready.txt").read_text("ascii").strip() == RECIPE
                and all((path/f).is_file() and (path/f).stat().st_size > 0 for f in REQUIRED))
    except (OSError, ValueError):
        return False

def members(z):
    seen = set()
    for i in z.infolist():
        name = i.filename.rstrip("/")
        parts = name.split("/")
        if parts[0] != "GameSub":
            continue # The pinned archive also carries top-level release notes and setup; never unpack them.
        if (any(
                x in ("", ".", "..") or x.endswith((" ", ".")) or RESERVED.match(x)
                or any(c in '<>:"\\|?*' or ord(c) < 32 for c in x) for x in parts)
                or stat.S_ISLNK(i.external_attr >> 16)
                or i.flag_bits & 1 or name.casefold() in seen
                or (len(parts)==1 and not i.is_dir())):
            raise ValueError(f"压缩包含不支持的路径：{name}")
        seen.add(name.casefold())
        yield i, parts

def install(src, dst):
    if src.suffix.lower() != ".zip" or not src.is_file():
        raise ValueError("请拖入夸克下载完成的原始 ZIP，不需要解压。")
    print("正在核对字幕 ZIP，文件较大，请稍候…", flush=True)
    with src.open("rb") as raw:
        if hashlib.file_digest(raw,"sha256").hexdigest() != DIGEST:
            raise ValueError(f"ZIP 与已验证版本不一致，未安装。请下载：{ARCHIVE}")
        dst.parent.mkdir(parents=True,exist_ok=True)
        if dst.is_symlink() or dst.is_junction():
            raise ValueError("字幕安装目录是链接，未更改。")
        if dst.exists():
            if ready(dst):
                print("同一版本字幕已经装好，无需重复安装。")
                return
            raise ValueError(f"安装目录有不完整的文件，请先改名保留后重试：{dst}")
        with ZipFile(raw) as z:
            entries = list(members(z))
            if shutil.disk_usage(dst.parent).free < sum(i.file_size for i,_ in entries) + 5_000_000_000:
                raise ValueError("本地应用数据所在磁盘空间不足。")
            with tempfile.TemporaryDirectory(prefix=".install-gamesub-",dir=dst.parent) as tmp:
                stage = Path(tmp)
                print("正在解压并准备四类字幕资源，请勿关闭窗口…", flush=True)
                for i, parts in entries:
                    target = stage.joinpath(*parts)
                    if i.is_dir():
                        target.mkdir(exist_ok=True,parents=True)
                    else:
                        target.parent.mkdir(exist_ok=True,parents=True)
                        with z.open(i) as inp, target.open("xb") as out:
                            shutil.copyfileobj(inp,out,length=1024*1024)
                root = stage/"GameSub"
                env = os.environ.copy()
                env["PYTHONIOENCODING"] = "utf-8"
                for key in ("PYTHONPATH","PYTHONHOME"):
                    env.pop(key,None)
                subprocess.run([str(root/"runtime/python.exe"),"-B","-m",
                    "gamesub.prepare_resources",str(root)],cwd=root,env=env,check=True)
                if not ready(root):
                    raise ValueError("字幕资源未准备完成，未启用。")
                root.rename(dst)
    print("字幕安装完成。重新启动游戏：F2 设置字幕，F5 开关。", flush=True)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8",errors="replace")
    try:
        if len(sys.argv)==2:
            name=sys.argv[1]
        elif len(sys.argv)==1:
            print(f"夸克下载：{URL}\n提取码：69Lf\n请选择：{ARCHIVE}")
            name=input("把下载好的 ZIP 拖到此窗口，按回车（空白退出）：")
        else:
            raise ValueError("请一次只拖入一个字幕 ZIP。")
        if name.strip():
            install(Path(name.strip().strip('"')),location())
    except (OSError,ValueError,BadZipFile,subprocess.CalledProcessError) as e:
        print(f"字幕未安装：{e}",flush=True)
        sys.exit(1)