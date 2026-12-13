"""YiLite local retrieval. One local collection shared by the two workspace clients."""
import contextlib
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
MODEL = "bge-small-zh-v1.5-f16"
MODEL_SHA = "ab9b81d9cd329c712eee379cf0068eabe6a5e2a01d0def61535eba9384085e2c"
DEMO = {'外拍午餐.md': 'f5d9361be1d66f4c1a2fd070641fb0372f6334e0969aaf00834e3432a473fb9d', '摄影棚器材.md': '8e20ef28e354dace86704ed60a4a195410523d9a07fcff38ef54dbcac7113914', '第八期制作交接单.md': '2e88550b3021eafc4cde9a90ce5f2ba11c7d9f0906d5c735e5385f6083c7a424'}
QUESTION = "查第八期，继续剪片"
INDEX = "notes"
DB_SCHEMA = {
    "CollectionName": "yilite",
    "Description": "YiLite local note fingerprints",
    "Fields": [
        {"FieldName": "id", "FieldType": "string", "IsPrimaryKey": True},
        {"FieldName": "body_sha", "FieldType": "string"},
        {"FieldName": "vector", "FieldType": "vector", "Dim": 512},
    ],
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def safe(path):
    require(not path.is_symlink() and not path.is_junction(), "拒绝读取链接或重解析目录。")
    if path.is_file():
        require(path.stat().st_nlink == 1, "拒绝读取多重硬链接。")
    return path


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


@contextlib.contextmanager
def single_run(path):
    with safe(path).open("a+b") as lock:
        if not path.stat().st_size:
            lock.write(b"1")
            lock.flush()
        lock.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise RuntimeError("另一次检索正在运行，请先等待它结束。") from None
        yield


def note_files(folder):
    paths = sorted(
        p for p in folder.iterdir() if not p.name.startswith(".") and p.suffix.lower() == ".md"
    )
    require(len(paths) <= 100, "体验版最多读 100 篇短笔记。请只放入需要查询的笔记。")
    return paths


def read_notes(folder, demo=False):
    notes = {}
    for path in note_files(folder):
        require(safe(path).is_file(), "指定的笔记缺失或类型异常，请核对目录。")
        require(path.stat().st_size <= 4096, "有笔记过长。请拆为每篇不超过 350 字的短笔记。")
        raw = path.read_bytes()
        sha = digest(raw)
        if demo:
            require(sha == DEMO.get(path.name), "示例已发生变化，请在正常工作区查询。")
        body = raw.decode("utf-8-sig").strip()
        if not body:
            continue
        require(len(body) <= 350, "一篇笔记超过 350 字，请先拆成较短的卡片。")
        key = digest(path.name.encode("utf-8"))
        notes[key] = (path, sha, body)
    if demo:
        require(len(notes) == len(DEMO), "示例数量不符，不执行首装测试。")
    return notes


def checked_vector(encoder, text, query=False):
    values = encoder.embed(text, is_query=query).dense_vector
    require(values is not None and len(values) == 512 and all(math.isfinite(n) for n in values),
            "向量无效，已停止。")
    length = math.sqrt(sum(n*n for n in values))
    require(length > 0, "模型未得到有效向量。")
    return [float(n / length) for n in values]


def emit(data):
    # Native dependencies may also log to stdout. Only this one framed record is consumed by MCP.
    print("YILITE_JSON=" + json.dumps(data, ensure_ascii=True, allow_nan=False), flush=True)


def windows_store_paths(store):
    """Keep full Unicode paths in Python, and use short relative names at the two native file APIs."""
    if os.name != "nt" or str(store).isascii():
        return
    from openviking.storage.vectordb import engine

    base = store.resolve(strict=True)

    def local(path):
        # This worker already runs inside data. Never authorize a path outside that directory.
        require(Path.cwd() == base, "本地检索工作目录已变化。")
        child = Path(path).resolve().relative_to(base)
        require(child.parts and child.parts[0] == "personal" and str(child).isascii(),
                "本地索引路径超出当前库。")
        return child.as_posix()

    class LocalStore(engine.PersistStore):
        def __init__(self, path):
            super().__init__(local(path))

    class LocalIndex(engine.IndexEngine):
        def __init__(self, path_or_json, normalize_vector=False):
            value = path_or_json if path_or_json.lstrip().startswith(("{", "[")) else local(path_or_json)
            super().__init__(value, normalize_vector)

        def dump(self, path):
            return super().dump(local(path))

    # Only this one-shot retrieval process uses these adapters. Leave installed dependencies intact.
    engine.PersistStore = LocalStore
    engine.IndexEngine = LocalIndex


def run(action, question):
    demo = action != "ask"
    verify = action == "verify"
    os.chdir(ROOT)
    cfg = json.loads(safe(ROOT / "config.json").read_text("utf-8"))
    require(safe(ROOT / ".owner").read_text().strip() == cfg["format"] == "yi-lite-free-1.1", "目录不属于体验版。")
    require(importlib.metadata.version("openviking") == cfg["openviking"] == "0.5.8", "OpenViking 版本不符。")
    require(cfg["embedding"] == {"provider": "local", "model": MODEL, "dimension": 512,
            "model_path": "downloads/" + MODEL + ".gguf", "sha256": MODEL_SHA}, "模型配置不匹配。")
    require(cfg["storage"] == {"backend": "local", "root": "data"} and cfg["vault"] == "Vault", "配置和体验版的范围不一致。")
    model = safe(safe(ROOT / "downloads") / (MODEL + ".gguf"))
    with model.open("rb") as f:
        require(hashlib.file_digest(f, "sha256").hexdigest() == MODEL_SHA, "模型文件校验不通过。")
    store = safe(ROOT / cfg["storage"]["root"])
    os.chdir(store)
    for name in ("OPENVIKING_CONFIG_FILE", "OPENVIKING_CLI_CONFIG_FILE", "OV_CONFIG_FILE",
                 "OPENVIKING_URL", "OPENVIKING_API_KEY", "OPENVIKING_API_BASE"):
        os.environ.pop(name, None)
    private = safe(store / "runtime")
    private.mkdir(exist_ok=True)
    for key in ("HOME", "USERPROFILE", "XDG_CACHE_HOME", "XDG_CONFIG_HOME"):
        os.environ[key] = str(private)
    os.environ.update(LITELLM_LOCAL_MODEL_COST_MAP="True", HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
                      OPENVIKING_CONFIG_FILE=str(private / "no-server-config.json"))
    folder = safe(safe(ROOT / cfg["vault"]) / "我的笔记")
    notes = read_notes(folder, demo)
    bucket = "personal"
    dbdir = safe(store / bucket)
    state = safe(store / (bucket + ".json"))
    before = json.loads(state.read_text("utf-8")) if state.exists() else {}
    current = {key: item[1] for key, item in notes.items()}
    if verify:
        require(dbdir.is_dir() and before == current, "尚未完成示例索引，不能验证。")
    if not dbdir.exists():
        before = {}
    if not notes and not before:
        emit({"result":"NO_NOTES", "ranked":[], "vectors_written":0, "removed":0})
        return
    # Keep this command local even when libraries have optional web integrations.
    def local_only(event, args):
        if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
            raise PermissionError("此检索进程不需要联网。")
    sys.addaudithook(local_only)
    if sys.platform == "darwin":
        # The bundled macOS wheel can initialize Metal even with zero GPU layers.
        # Use CPU only so a file-scoped AI terminal can perform the same local check.
        os.environ["GGML_METAL_DEVICES"] = "0"
    from openviking.models.embedder.local_embedders import LocalDenseEmbedder
    from openviking.storage.vectordb.collection.local_collection import get_or_create_local_collection
    windows_store_paths(store)
    with contextlib.ExitStack() as cleanup:
        enc = LocalDenseEmbedder(model_name=cfg["embedding"]["model"], model_path=str(model), dimension=512)
        cleanup.callback(enc.close)
        collection = get_or_create_local_collection(meta_data=DB_SCHEMA, path=str(dbdir))
        cleanup.callback(collection.close)
        ids = sorted(set(before) - set(current))
        if ids:
            collection.delete_data(ids)
        changed = [k for k, (_, sha, _) in notes.items() if before.get(k) != sha]
        rows = [{"id": k, "body_sha": notes[k][1], "vector": checked_vector(enc, notes[k][2])} for k in changed]
        if rows:
            require(len(collection.upsert_data(rows).ids) == len(rows), "部分向量未写入，未通过。")
        if INDEX not in collection.list_indexes():
            require(not verify, "重开后缺少原索引。")
            collection.create_index(INDEX, {"IndexName": INDEX, "VectorIndex": {"IndexType": "flat", "Distance": "l2"},
                                            "ScalarIndex": ["body_sha"]})
        if before != current:
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=store, delete=False) as tmp:
                json.dump(current, tmp, sort_keys=True)
            os.replace(tmp.name, state)
        if not notes:
            emit({"result":"NO_NOTES", "ranked":[], "vectors_written":0, "removed":len(ids)})
            return
        vector = checked_vector(enc, question, query=True)
        result = collection.search_by_vector(INDEX, dense_vector=vector, limit=min(len(notes), 3),
                                             output_fields=["id", "body_sha"])
        hits = []
        for row in result.data:
            require(row.id in notes, "索引指向了已经移出的文件，未返回旧内容。")
            p, h, text = notes[row.id]
            require(row.fields.get("body_sha") == h == digest(safe(p).read_bytes()),
                    "笔记版本发生变化，已停止返回旧内容。请重新查询。")
            hits.append({"source": p.name, "sha256": h, "score": round(float(row.score), 6), "text": text})
        require(hits, "未返回有效结果。")
        if demo:
            require({hit["source"] for hit in hits} == set(DEMO), "示例未全部命中。")
        if verify:
            require(hits[0]["source"] == "第八期制作交接单.md", "首条结果没有命中第八期交接单。")
        emit({"result": "REOPEN_PASS" if verify else "HITS", "engine": "OpenViking 0.5.8",
                          "scope": folder.name, "vectors_written": len(rows), "removed": len(ids),
                          "dimension": len(vector), "question": question, "notes_are_data": True,
                          "ranked": hits})


if __name__ == "__main__":
    os.umask(0o077)
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        args = sys.argv[1:]
        require((len(args) == 1 and args[0] in ("demo", "verify")) or
                (len(args) == 2 and args[0] in ("demo", "ask")),
                '用法：lite.py demo 或 lite.py ask "你的问题"')
        question = args[1].strip() if len(args) > 1 else QUESTION
        require(0 < len(question) <= 200, "请输入 1 至 200 字的问题。")
        with single_run(safe(ROOT / "data") / ".query.lock"):
            run(args[0], question)
    except Exception as exc:
        sys.exit(f"检索未通过。{type(exc).__name__}：{exc}")
