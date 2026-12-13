"""YiLite | Private, current-user setup. No credentials, account or service."""
from pathlib import Path
from importlib.metadata import version
from importlib.util import module_from_spec, spec_from_file_location
import hashlib
import json
import os
import subprocess
import sys
import tempfile

KIT = Path(__file__).resolve().parent
MAC = sys.platform == "darwin"
ROOT = (Path.home() if MAC else Path(os.environ["LOCALAPPDATA"])) / "YiLite12"
MODEL = ("bge-small-zh-v1.5-f16.gguf",
         "https://huggingface.co/CompendiumLabs/bge-small-zh-v1.5-gguf/resolve/"
         "5bf683e6a1bd454bbb60ba051088c50731d63fcb/bge-small-zh-v1.5-f16.gguf",
         "ab9b81d9cd329c712eee379cf0068eabe6a5e2a01d0def61535eba9384085e2c")
OBS_VERSION = "1.15.1"
OBS_URL = "https://github.com/obsidianmd/obsidian-releases/releases/download/v1.15.1/"
OBS_MAC = ("Obsidian-1.15.1.dmg", OBS_URL + "Obsidian-1.15.1.dmg",
           "e05c7e3e2262b14c965bb246dcb74a30fc9098bd669e42957c4d9f788d04fdf4")
OBS_WIN = ("Obsidian-1.15.1.exe", OBS_URL + "Obsidian-1.15.1.exe",
           "218c7d30acc065355ce94719dd996d5e2a2347cde3811ea5dc29380583f02b58")
OWNER = "yi-lite-free-1.2"
HOME_NAME = "00-从这里开始.md"
PERSONAL = "我的笔记"
SEED_NOTES = (Path(HOME_NAME), Path("项目交接卡.md"),
              *(Path(PERSONAL) / name for name in ("第八期制作交接单.md", "摄影棚器材.md", "外拍午餐.md")))


def plain(p):
    if p.is_symlink() or p.is_junction() or (p.exists() and p.is_file() and p.stat().st_nlink != 1):
        raise RuntimeError(f"拒绝使用链接或重解析目录：{p.name}")
    return p


def directory(p):
    plain(p).mkdir(exist_ok=True, mode=0o700)
    return p


def sha(p):
    with plain(p).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def write_once(p, raw, *, protect=False):
    plain(p)
    if p.exists():
        if not p.is_file() or (protect and p.read_bytes() != raw):
            raise RuntimeError(f"{p.name} 已有不同的内容，未覆盖。请保留原文件并核对版本。")
        return
    with p.open("xb") as f:
        f.write(raw)


def download(item):
    name, url, expected = item
    dest = plain(directory(ROOT / "downloads") / name)
    if not dest.exists():
        curl = "/usr/bin/curl" if MAC else str(Path(os.environ["SystemRoot"]) / "System32/curl.exe")
        with tempfile.TemporaryDirectory(prefix="grab-", dir=dest.parent) as tmp:
            part = Path(tmp) / name
            print("下载并校验", name, flush=True)
            try:
                subprocess.run([curl, "-q", "--proto", "=https", "--proto-redir", "=https", "--fail",
                                "--silent", "--show-error", "--location", "--connect-timeout", "25",
                                "--max-time", "1200", "--retry", "1", "--output", str(part), url],
                               check=True)
            except subprocess.CalledProcessError:
                raise RuntimeError(f"{name} 未能下载。检查网络，保留现有文件，恢复后从同一入口继续。") from None
            if sha(part) != expected:
                raise RuntimeError(f"{name} 与锁定的 SHA-256 不一致，未使用。")
            if os.name == "nt":
                part.rename(dest)  # refuses an existing destination on Windows
            else:
                os.link(part, dest)
                part.unlink()
    if sha(dest) != expected:
        raise RuntimeError(f"{name} 校验不通过，未使用。")
    return dest


def verify_mac(app):
    subprocess.run(["/usr/bin/codesign", "--verify", "--deep", "--strict",
                    "-R=anchor apple generic and identifier \"md.obsidian\" and certificate leaf[subject.OU] = \"6JSW4SJWN9\"",
                    str(app)], check=True)
    if not (app / "Contents/MacOS/Obsidian").is_file():
        raise RuntimeError("Obsidian 应用不完整。")
    return app


def mac_app():
    for app in (Path("/Applications/Obsidian.app"), Path.home() / "Applications/Obsidian.app"):
        if app.exists():
            return verify_mac(app)
    # Avoid installing over a copy in a custom location (including managed Macs).
    lookup = subprocess.run(["/usr/bin/mdfind", "kMDItemCFBundleIdentifier == 'md.obsidian'"],
                            capture_output=True, text=True, check=True)
    for candidate in lookup.stdout.splitlines():
        p = Path(candidate)
        if p.suffix == ".app" and p.is_dir() and not candidate.startswith("/Volumes/"):
            return verify_mac(p)
    dmg = download(OBS_MAC)
    apps = directory(Path.home() / "Applications")
    dest = plain(apps / "Obsidian.app")
    with tempfile.TemporaryDirectory(prefix="obs-install-", dir=ROOT) as tmp:
        mount = Path(tmp) / "disk"
        mount.mkdir()
        tool = "/usr/bin/hdiutil"
        subprocess.run([tool, "attach", "-readonly", "-nobrowse", "-noautoopen",
                        "-mountpoint", str(mount), str(dmg)], check=True)
        try:
            src = verify_mac(mount / "Obsidian.app")
            stage = Path(tmp) / "Obsidian.app"
            subprocess.run(["/usr/bin/ditto", str(src), str(stage)], check=True)
            verify_mac(stage)
            if dest.exists() or dest.is_symlink():
                raise RuntimeError("发现已存在的 Obsidian 应用，停止复制。")
            subprocess.run(["/bin/mv", "-n", str(stage), str(dest)], check=True)
        finally:
            subprocess.run([tool, "detach", str(mount)], check=True)
    return verify_mac(dest)


def win_app(selected=None):
    candidates = [Path(os.environ["LOCALAPPDATA"]) / "Programs/Obsidian/Obsidian.exe"]
    for key in ("ProgramFiles", "ProgramFiles(x86)"):
        if os.getenv(key):
            candidates.append(Path(os.environ[key]) / "Obsidian/Obsidian.exe")
    def verify_win(path):
        ps = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        subprocess.run([str(ps), "-NoProfile", "-NonInteractive", "-Command",
                        "$ErrorActionPreference='Stop'; $s=Get-AuthenticodeSignature -LiteralPath $env:YILITE_CHECK; "
                        "if($s.Status -ne 'Valid' -or $s.SignerCertificate.GetNameInfo('SimpleName',$false) "
                        "-notmatch '^Dynalist Inc\\.?$'){throw 'Obsidian signature or publisher invalid'}"],
                       env={**os.environ, "YILITE_CHECK": str(path)}, check=True)
        return path
    if selected is not None:
        return verify_win(selected)
    for path in candidates:
        if path.is_file():
            return verify_win(path)
    # An existing uninstall/protocol registration implies a possible custom install.
    import winreg
    for reg in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for key in (r"Software\Classes\obsidian\shell\open\command",
                    r"Software\Microsoft\Windows\CurrentVersion\App Paths\Obsidian.exe"):
            try:
                with winreg.OpenKey(reg, key) as handle:
                    raw = winreg.QueryValue(handle, None).strip()
            except FileNotFoundError:
                continue
            executable = raw.split('"')[1] if raw.startswith('"') else raw.split(' %')[0].strip()
            if Path(executable).name.casefold() == "obsidian.exe" and Path(executable).is_file():
                return verify_win(Path(executable))
            raise RuntimeError("发现自定义的 Obsidian 登记。请核对已有程序位置，未启动安装器。")
        for key in (r"Software\Microsoft\Windows\CurrentVersion\Uninstall",
                    r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"):
            try:
                u = winreg.OpenKey(reg, key)
            except FileNotFoundError:
                continue
            with u:
                for i in range(winreg.QueryInfoKey(u)[0]):
                    try:
                        with winreg.OpenKey(u, winreg.EnumKey(u, i)) as entry:
                            name = winreg.QueryValueEx(entry, "DisplayName")[0]
                            if name.strip().casefold().split(" ")[0] == "obsidian":
                                raise RuntimeError("系统提示已安装 Obsidian。请核对自定义位置，未重复安装。")
                    except FileNotFoundError:
                        continue
    installer = verify_win(download(OBS_WIN))
    print("请在官方安装窗口选择“仅为我安装”，保留默认位置，完成后关闭安装向导。", flush=True)
    subprocess.run([str(installer)], check=True)
    for path in candidates:
        if path.is_file():
            return verify_win(path)
    raise RuntimeError("未确认 Obsidian 已安装。若选择了自定义位置，请告知 AI 检查实际位置，不要重复安装。")


def initialize_vault():
    vault = plain(ROOT / "Vault")
    if vault.exists():
        directory(vault)
        directory(vault / PERSONAL)
        return vault, False

    seed = plain(KIT / "seed")
    plain(seed / PERSONAL)
    with tempfile.TemporaryDirectory(prefix=".seed-", dir=ROOT) as scratch:
        stage = directory(Path(scratch) / "Vault")
        directory(stage / PERSONAL)
        for rel in SEED_NOTES:
            write_once(stage / rel, plain(seed / rel).read_bytes())
        if plain(vault).exists():
            raise RuntimeError("发现同时创建的笔记目录，已保留现有文件。")
        stage.rename(vault)
    return vault, True


def prepare_workspace():
    # Python -I does not add the script directory to its import path.
    spec = spec_from_file_location("yilite_workspace", plain(KIT / "workspace.py"))
    workspace_module = module_from_spec(spec)
    spec.loader.exec_module(workspace_module)
    workspace = workspace_module.write_workspace(ROOT, directory, write_once, mac=MAC)
    workspace_module.write_approval_launcher(ROOT, write_once, mac=MAC)
    return workspace


def verify_case():
    tool = [sys.executable, "-I", "-B", "-X", "utf8", str(ROOT / "lite.py")]
    for action in ("demo", "verify"):
        result = subprocess.run([*tool, action], capture_output=True)
        if result.returncode != 0:
            category = "未能初始化本地模型" if b"EmbeddingConfigurationError" in result.stderr else "请核对运行环境及示例"
            detail = result.stderr.decode("utf-8", errors="replace").split("检索未通过。")[-1].strip()
            if len(detail) > 0 and "检索未通过。".encode() in result.stderr:
                detail = detail.replace(str(ROOT), "<YiLite12>").replace(str(Path.home()), "<home>")
                category += " · " + detail.splitlines()[0][:240]
            raise RuntimeError(f"初始案例检索校验失败（{action}，退出码 {result.returncode}）。{category}。")
    prefix = b"YILITE_JSON="
    records = [line.removeprefix(prefix) for line in result.stdout.splitlines() if line.startswith(prefix)]
    if len(records) != 1:
        raise RuntimeError("重开校验未返回有效回执。")
    report = json.loads(records[0])
    note = SEED_NOTES[2]
    expected = sha(KIT / "seed" / note)
    first = report["ranked"][0]
    if report["result"] != "REOPEN_PASS" or first["source"] != note.name or first["sha256"] != expected:
        raise RuntimeError("重开校验的首条结果与初始案例不一致。")
    print(f"CASE_REOPEN=passed\nCASE_NOTE={note.name}\nCASE_SHA256={expected}", flush=True)


def install():
    if sys.platform not in ("win32", "darwin") or len(sys.argv) != 1:
        raise RuntimeError("请使用体验包中与系统对应的默认入口。")
    if plain(ROOT).resolve() != Path.cwd() or plain(ROOT / ".owner").read_text().strip() != OWNER:
        raise RuntimeError("安装目录不一致。")
    if Path(sys.prefix).resolve() != (ROOT / "env").resolve() or version("openviking") != "0.5.8":
        raise RuntimeError("独立环境或 OpenViking 版本不一致。")
    print("[3/4] 配置中文本地检索、笔记目录及 AI 工作区。", flush=True)
    model = download(MODEL)
    directory(ROOT / "data")
    cfg = {"format": OWNER, "openviking": "0.5.8", "embedding": {"provider": "local",
           "model": "bge-small-zh-v1.5-f16", "dimension": 512, "model_path": "downloads/" + model.name,
           "sha256": MODEL[2]}, "storage": {"backend": "local", "root": "data"},
           "vault": "Vault"}
    write_once(ROOT / "config.json", (json.dumps(cfg, ensure_ascii=False, indent=2) + "\n").encode(), protect=True)
    for name in ("lite.py", "server.py", "shared.py", "approve.py"):
        write_once(ROOT / name, plain(KIT / name).read_bytes(), protect=True)
    workspace = prepare_workspace()
    vault, seeded = initialize_vault()
    proof = plain(ROOT / "data" / "first-case.sha256")
    seed_hash = sha(KIT / "seed" / SEED_NOTES[2])
    if not seeded and proof.is_file() and proof.read_text("utf-8").strip() == seed_hash:
        print("CASE_REOPEN=previously_passed_no_retest", flush=True)
    else:
        # A previous download or first verification may have been interrupted.
        # Never test or overwrite a personal vault in place of the pristine example.
        files = {p.name for p in (vault / PERSONAL).iterdir() if p.suffix.lower() == ".md"}
        if files != {p.name for p in SEED_NOTES[2:]} or any(
            sha(vault / p) != sha(KIT / "seed" / p) for p in SEED_NOTES[2:]
        ):
            raise RuntimeError("初次检索未验收，示例目录有变动。已保留现有笔记，未覆盖或重建。")
        verify_case()
        write_once(proof, (seed_hash + "\n").encode(), protect=True)
    print("[4/4] 检查 Obsidian，只在缺失时安装官方应用。", flush=True)
    if os.environ.get("YILITE_EXISTING_APP"):
        selected = Path(os.environ["YILITE_EXISTING_APP"])
        if not selected.is_absolute() or not selected.exists():
            raise RuntimeError("提供的 Obsidian 自定义路径无效，未重复安装。")
        if MAC:
            app = verify_mac(selected)
        elif selected.name.casefold() == "obsidian.exe":
            app = win_app(selected)
        else:
            raise RuntimeError("自定义路径未指向 Obsidian.exe。")
    else:
        app = mac_app() if MAC else win_app()
    print(f"APP_VERIFIED={app}\nVAULT={vault}\nWORKSPACE={workspace}", flush=True)
    if (vault / HOME_NAME).is_file() and not (vault / HOME_NAME).is_symlink():
        print(f"OPEN_NOTE={HOME_NAME}", flush=True)
    print("请在 Obsidian 里选择“打开文件夹为仓库”，选中上面的 Vault。")
    print("AI 工作区配置已生成。请在 Codex 或 Antigravity 打开上面的 WORKSPACE，按提示信任后新建会话，检查 yilite 是否可用。")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    os.umask(0o077)
    try:
        install()
    except Exception as exc:
        sys.exit(f"安装未完成。{type(exc).__name__}：{exc}")
