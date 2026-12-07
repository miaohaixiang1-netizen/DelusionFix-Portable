import hashlib, json, os, re, shutil, stat, subprocess, sys, tempfile, time, zipfile
from pathlib import Path, PurePosixPath
ROOT = Path(__file__).resolve().parent
TITLE = "7952987A"
GROUPS = (f"data/{TITLE}/saves", f"data/{TITLE}/storage", f"data/{TITLE}/settings.ini",
          "data/settings.ini", "options.ini", "input-profile.txt", "bindings.ini", "controls.ini", "controls.custom.ini", "cache/pipelines", "cache/shaders")
CACHE = GROUPS[-2:]
ORIGINAL = "3b52013c4a48c7a4df31032da8358b23bdf798f12def71d2b099cadfe11ed9ac"
BIN = ROOT / "bin/larp.exe"
MAX = 32 * 1024**3

def digest(p):
    with p.open("rb") as f: return hashlib.file_digest(f, "sha256").hexdigest()

def hw():
    try:
        s=subprocess.check_output(["powershell.exe","-NoProfile","-Command",
           "Get-CimInstance Win32_VideoController | Sort-Object PNPDeviceID | ForEach-Object { $_.Name+'|'+$_.DriverVersion }"],
           stderr=subprocess.DEVNULL, timeout=15)
        if s.strip(): return {"driver":hashlib.sha256(s).hexdigest(),"win":sys.getwindowsversion().build,"runtime":digest(BIN)}
    except Exception: pass
    return None

def stopped():
    t=subprocess.check_output(["tasklist","/FI","IMAGENAME eq larp.exe","/FO","CSV","/NH"],timeout=10)
    if b'"larp.exe"' in t.lower(): raise ValueError("请先退出 LARP（也要停止预热）。")

def safe(name):
    arr=name.split("/")
    if any(not a or a in (".","..") or a.endswith((" ",".")) or re.search(r'[<>:"\\|?*\x00-\x1f]',a)
        or re.fullmatch(r'(con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])(?:\..*)?',a,re.I) for a in arr):
        raise ValueError(f"不安全的文件名：{name}")
    return name

def in_group(n,g): return n==g if g.endswith((".ini",".txt")) else n.startswith(g+"/")
def fl(p): return not p.is_symlink() and not getattr(p.stat(follow_symlinks=False),"st_file_attributes",0)&1024

def export(dest):
    stopped()
    if dest.suffix.casefold() != ".zip":
        raise ValueError("导出文件名必须以 .zip 结尾。")
    if dest.exists(): raise ValueError("目标 ZIP 已存在。")
    dest.parent.mkdir(parents=True,exist_ok=True)
    entries={}
    written=0
    update_at=time.monotonic()+2
    print("正在写入；等看到「导出完成」再关闭工具箱。缓存较大时需要等待。", flush=True)
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix=".larp-export-") as pending:
        tmp=Path(pending)/"writing.tmp"
        with zipfile.ZipFile(tmp,"w",compression=zipfile.ZIP_STORED,allowZip64=True) as z:
            for g in GROUPS:
                p=ROOT/g
                if not p.exists(): continue
                label = "管线缓存" if g == CACHE[0] else "着色器缓存" if g == CACHE[1] else "存档和设置"
                if any(not fl(a) for a in (p,*p.parents) if a!=ROOT and ROOT in a.parents): raise ValueError("来源路径含链接")
                for directory,ds,fs in ([(p.parent,[],[p.name])] if p.is_file() else os.walk(p)):
                    base=Path(directory)
                    if any(not fl(base/x) for x in ds+fs): raise ValueError("来源路径含链接")
                    if g.endswith("/storage") and base==p:
                        ds[:]=[x for x in ds if x.lower()!="storage"]
                    for fn in fs:
                        f=base/fn
                        name=safe(f.relative_to(ROOT).as_posix())
                        h=hashlib.sha256()
                        with f.open("rb") as source,z.open(name,"w",force_zip64=True) as target:
                            while b:=source.read(1024**2):
                                h.update(b); target.write(b)
                                written+=len(b)
                                now=time.monotonic()
                                if now >= update_at:
                                    print(f"正在写入{label}：已处理 {written/1024**2:.0f} MiB。",flush=True)
                                    update_at=now+2
                        entries[name]=h.hexdigest()
            z.writestr("LARP-migration.json",json.dumps({"format":"larp-zh-1","entries":entries,"hardware":hw()}))
        print("正在完成 ZIP，马上就好。",flush=True)
        try:
            os.rename(tmp,dest)
        except PermissionError as exc:
            raise PermissionError("无法保存 ZIP；请改选本地可写目录或关闭占用目标文件的程序后重试。") from exc
    print(f"导出完成：{dest}（{len(entries)} 个文件）")

def plan(z):
    info=z.infolist()
    if len(info)>240000: raise ValueError("ZIP 文件过多。")
    keys=[i.filename for i in info]
    native="LARP-migration.json" in keys
    modern="darner-transfer.json" in keys
    if native and modern: raise ValueError("ZIP 类型不明确。")
    meta="LARP-migration.json" if native else "darner-transfer.json" if modern else None
    seen=set(); result={}; size=0
    if meta:
        if keys.count(meta)!=1 or z.getinfo(meta).file_size>24*1024**2: raise ValueError("迁移包清单异常。")
        man=json.loads(z.read(meta))
        if not isinstance(man,dict): raise ValueError("迁移包清单无效。")
        if native:
            if man.get("format")!="larp-zh-1" or not isinstance(man.get("entries"),dict): raise ValueError("不识别的 LARP 迁移格式。")
            hashes=man["entries"]
            if set(hashes)!=set(keys)-{meta}: raise ValueError("ZIP 文件与清单不匹配。")
        else:
            if man.get("format")!=1 or not isinstance(man.get("files"),dict): raise ValueError("不识别的 D 组迁移格式。")
            hashes=man["files"]
            if set(hashes)!=set(keys)-{meta}: raise ValueError("ZIP 文件与清单不匹配。")
    else:
        man={}
    for ent in info:
        raw=ent.filename if meta else ent.filename.replace("\\\\","/")
        dirent=raw.endswith("/")
        n=safe(raw.rstrip("/") if dirent else raw)
        if len(n)>1000 or n.casefold() in seen or stat.S_ISLNK(ent.external_attr>>16) or (ent.create_system==0 and ent.external_attr&1024):
            raise ValueError("ZIP 有重复项、过长路径或链接。")
        seen.add(n.casefold())
        if n==meta: continue
        if dirent:
            if meta: raise ValueError("清单式 ZIP 不应包含目录项。")
            continue
        if native:
            if not any(in_group(n,g) for g in GROUPS): raise ValueError("ZIP 有不允许的路径。")
            dest=n; sha=hashes[n]
        else:
            parts=n.split("/")
            if modern and parts[0].lower()=="player-data": parts=parts[1:]
            elif modern: continue
            if len(parts)<3 or parts[0].upper()!=TITLE or parts[1].lower() not in ("saves","storage"): continue
            if len(parts)>24 or any(len(x)>120 for x in parts): raise ValueError("存档目录层级过深。")
            if Path(parts[-1]).suffix.lower() not in ("",".xml",".sav",".save",".dat",".bin",".bak",".vilauncher",".bak2"): raise ValueError("D 组 ZIP 有不支持的存档类型。")
            dest="/".join(["data",TITLE,parts[1].lower(),*parts[2:]])
            sha=None
            if modern:
                v=hashes[n]
                if not isinstance(v,list) or len(v)!=2 or v[0]!=ent.file_size: raise ValueError("D 组清单长度不符。")
                sha=v[1]
                if not isinstance(sha,str): raise ValueError("D 组清单缺少校验值。")
        if sha is not None and (not isinstance(sha,str) or re.fullmatch("[a-f0-9]{64}",sha) is None): raise ValueError("迁移包校验值无效。")
        size+=ent.file_size
        if size>(MAX if native else 2*1024**3): raise ValueError("导入内容过大。")
        result[dest]=(ent,sha)
    if not native and not any(in_group(n,GROUPS[0]) for n in result): raise ValueError("没有找到同游戏编号的 D 组存档。")
    return native,man,result

def load(orig):
    stopped()
    with zipfile.ZipFile(orig) as z:
        native,man,entries=plan(z)
        current=hw() if native else None
        same=current is not None and current==man.get("hardware")
        selected=[n for n in entries if same or not any(in_group(n,g) for g in CACHE)]
        if not native: print("已识别 D 组 ZIP，只导入存档和本地存储；不导入 D 组设置和缓存。")
        if not selected: print("没有可导入的文件。");return
        wanted=[g for g in GROUPS if any(in_group(n,g) for n in selected)]
        print("将替换："+", ".join(wanted))
        if not same and len(selected)!=len(entries): print("显卡、驱动、系统或 LARP 构建不同：跳过管线和着色器缓存。")
        if input("确认导入并备份被替换的数据？输入 YES：").strip()!="YES": print("已取消。");return
        with tempfile.TemporaryDirectory(prefix=".migration-",dir=ROOT) as tmp:
            stage=Path(tmp)
            for n in selected:
                f=stage/n;f.parent.mkdir(parents=True,exist_ok=True)
                ent,expected=entries[n]
                with z.open(ent) as a,f.open("xb") as b: shutil.copyfileobj(a,b)
                if expected is not None and digest(f)!=expected: raise ValueError(f"校验失败：{n}")
            stopped()
            backups=ROOT/"migration-backups"; backups.mkdir(exist_ok=True)
            backup=Path(tempfile.mkdtemp(prefix=time.strftime("%Y%m%d-%H%M%S-"),dir=backups))
            done=[]
            try:
                for g in wanted:
                    dst=ROOT/g; old=backup/g; src=stage/g
                    for ancestor in (dst,*dst.parents):
                        if ancestor==ROOT: break
                        if ancestor.exists() and not fl(ancestor): raise ValueError("目标路径含链接。")
                    dst.parent.mkdir(parents=True,exist_ok=True)
                    if dst.exists():
                        old.parent.mkdir(parents=True,exist_ok=True)
                        os.rename(dst,old)
                    done.append((dst,old,src))
                    os.rename(src,dst)
            except BaseException:
                for dst,old,src in reversed(done):
                    if dst.exists(): os.rename(dst,src)
                    if old.exists(): os.rename(old,dst)
                raise
        print(f"导入完成。旧文件备份：{backup}")

def dependency_zip(p):
    stopped()
    if digest(p)!=ORIGINAL: raise ValueError("不是本版预期的上游 larp2.zip，未写入任何文件。")
    allow={"bin/msvcp140.dll","bin/vcruntime140.dll","bin/vcruntime140_1.dll","bin/SDL3.dll",
           "bin/fsr/amd_fidelityfx_loader_dx12.dll","bin/fsr/amd_fidelityfx_framegeneration_dx12.dll",
           "bin/fsr/amd_fidelityfx_upscaler_dx12.dll","bin/dlss/nvngx_dlssd.dll","bin/dlss/nvngx_dlssg.dll",
           "bin/dlss/nvngx_dlss.dll","bin/D3D12/D3D12Core.dll","bin/D3D12/d3d12SDKLayers.dll"}
    with zipfile.ZipFile(p) as z:
        for n in sorted(allow):
            f=ROOT/n
            f.parent.mkdir(parents=True,exist_ok=True)
            t=f.with_suffix(".staging")
            with z.open(n) as src,t.open("wb") as dst: shutil.copyfileobj(src,dst)
            os.replace(t,f)
    print(f"已准备 {len(allow)} 个上游运行库。未执行任何文件。")

def prompt(msg): return Path(input(msg).strip().strip('"')).expanduser()
def save_import_prompt():
    print("【新版导入】先退出游戏，再运行新版文件夹里的导入存档 BAT。")
    print("到旧版文件夹的 LARP\\exports 找到 LARP-迁移-日期-时间.zip。")
    print("把整个存档 ZIP 拖到这个黑窗口，再按回车；也可以粘贴 ZIP 的完整路径。")
    print("不要解压，不要拖便携包 ZIP、larp2.zip 或存档文件夹。")
    print("兼容的管线和着色器缓存会恢复。程序版本、显卡、驱动或系统不匹配，只跳过缓存。")
    print("核对待替换项目后输入 YES 并回车；看到「导入完成」后再启动游戏。")
    return prompt("请拖入存档 ZIP 后按回车：")

if __name__=="__main__":
    try:
        action=sys.argv[1] if len(sys.argv)>1 else ""
        arg=Path(sys.argv[2]) if len(sys.argv)>2 else None
        if action=="export":
            target=arg if arg is not None else ROOT/"exports"/time.strftime("LARP-迁移-%Y%m%d-%H%M%S.zip")
            print("【旧版导出】先退出游戏。程序会自动打包，不用自己压缩。",flush=True)
            print("会打包现有存档、设置、管线和着色器缓存。",flush=True)
            print(f"存档 ZIP 将保存到：{target}",flush=True)
            export(target)
        elif action=="import":
            load(arg if arg is not None else save_import_prompt())
        elif action=="runtime":
            dependency_zip(arg if arg is not None else prompt("拖入作者发布的 larp2.zip，按回车："))
        else:
            raise ValueError("命令错误")
    except (EOFError,KeyboardInterrupt):
        print("\n已取消，未导入存档。"); sys.exit(1)
    except (OSError,ValueError,TimeoutError,RuntimeError,KeyError,zipfile.BadZipFile) as e:
        print("失败：",e); sys.exit(1)