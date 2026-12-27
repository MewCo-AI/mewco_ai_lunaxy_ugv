import json
import threading
import time
import audio as aud
import function as logs
from pathlib import Path

SHORTCUT_FILE = Path("data/db/shortcuts.json")
STEP_GAP = 0.45
STEP_TYPES = {
    "forward": {"label": "前进", "icon": "▲", "color": "blue", "params": {"gear": 1}, "ranges": {"gear": [1, 6]}},
    "backward": {"label": "后退", "icon": "▼", "color": "orange", "params": {"gear": 1}, "ranges": {"gear": [1, 6]}},
    "left": {"label": "左转", "icon": "◀", "color": "cyan", "params": {"gear": 2}, "ranges": {"gear": [1, 6]}},
    "right": {"label": "右转", "icon": "▶", "color": "cyan", "params": {"gear": 2}, "ranges": {"gear": [1, 6]}},
    "stop": {"label": "停止", "icon": "⏹", "color": "red", "params": {}},
    "wait": {"label": "等待", "icon": "⏳", "color": "slate", "params": {"seconds": 3}, "ranges": {"seconds": [0.1, 600]}},
    "horn": {"label": "鸣笛", "icon": "📢", "color": "amber", "params": {}},
    "park": {"label": "拉手刹", "icon": "🅿", "color": "purple", "params": {}},
    "unpark": {"label": "放手刹", "icon": "🆓", "color": "green", "params": {}},
    "speak": {"label": "语音播报", "icon": "🔊", "color": "indigo", "params": {"text": "你好呀，我是弦月小车"}},
}
_run_lock = threading.Lock()
_run_state = {"running": False, "name": "", "index": -1, "total": 0, "step": "", "message": "空闲", "start_ts": 0}
_stop_flag = threading.Event()


def _default_payload():
    return {"shortcuts": [], "updated": 0}


def load_data():
    if not SHORTCUT_FILE.exists():
        return _default_payload()
    try:
        with open(SHORTCUT_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return _default_payload()
        data.setdefault("shortcuts", [])
        data.setdefault("updated", 0)
        if not isinstance(data["shortcuts"], list):
            data["shortcuts"] = []
        seen = set()
        shortcuts = []
        for item in data["shortcuts"]:
            if not isinstance(item, dict):
                continue
            item.pop("id", None)
            name = str(item.get("name") or "").strip()
            if not name or name in seen:
                continue
            seen.add(name)
            shortcuts.append(item)
        data["shortcuts"] = shortcuts
        return data
    except Exception as e:
        logs.error("SHORTCUT", f"读取快捷指令失败: {e}")
        return _default_payload()


def _clean_step(step):
    if not isinstance(step, dict):
        return None
    step_type = step.get("type")
    meta = STEP_TYPES.get(step_type)
    if not meta:
        return None
    clean = {"type": step_type, "params": {}}
    for key, default in meta["params"].items():
        value = step.get("params", {}).get(key, default)
        if key == "text":
            text = str(value or default).strip()[:120]
            clean["params"]["text"] = text or default
        elif key == "seconds":
            try:
                seconds = float(value)
            except (TypeError, ValueError):
                seconds = float(default)
            low, high = meta["ranges"]["seconds"]
            clean["params"]["seconds"] = round(min(high, max(low, seconds)), 1)
        else:
            try:
                gear = int(value)
            except (TypeError, ValueError):
                gear = int(default)
            low, high = meta["ranges"]["gear"]
            clean["params"]["gear"] = min(high, max(low, gear))
    return clean


def _clean_shortcut(item):
    if not isinstance(item, dict):
        return None
    name = str(item.get("name") or "未命名指令").strip()[:24]
    steps = [_clean_step(s) for s in item.get("steps", []) if s]
    return {
        "name": name or "未命名指令",
        "icon": str(item.get("icon") or "⚡")[:4],
        "steps": [s for s in steps if s][:40],
        "updated": int(time.time()),
    }


def save_data(payload):
    raw = payload.get("shortcuts", []) if isinstance(payload, dict) else []
    if not isinstance(raw, list):
        return False, "保存快捷指令失败"
    shortcuts = [c for c in (_clean_shortcut(i) for i in raw) if c]
    names = [s["name"] for s in shortcuts]
    duplicate = next((n for n in names if names.count(n) > 1), None)
    if duplicate:
        logs.warn("SHORTCUT", f"快捷指令名称重复: {duplicate}")
        return False, f"快捷指令名称「{duplicate}」重复，请改名后再保存"
    data = {"shortcuts": shortcuts[:30], "updated": int(time.time())}
    try:
        SHORTCUT_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(SHORTCUT_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logs.info("SHORTCUT", f"快捷指令已保存，共 {len(data['shortcuts'])} 条")
        return True, "快捷指令已保存"
    except Exception as e:
        logs.error("SHORTCUT", f"保存快捷指令失败: {e}")
        return False, "保存快捷指令失败"

# open_source_project_address:https://github.com/MewCo-AI/mewco_ai_lunaxy_ugv
def get_payload():
    data = load_data()
    return {
        "shortcuts": data.get("shortcuts", []),
        "types": {k: {"label": v["label"], "icon": v["icon"], "color": v["color"],
                      "params": v["params"], "ranges": v.get("ranges", {})} for k, v in STEP_TYPES.items()},
        "status": get_status(),
    }


def get_status():
    with _run_lock:
        return dict(_run_state)


def _set_state(**kwargs):
    with _run_lock:
        _run_state.update(kwargs)


def stop_run():
    if not _run_state.get("running"):
        return False
    _stop_flag.set()
    return True


def _execute_step(step):
    import main_sub as msub
    step_type = step.get("type")
    params = step.get("params", {})
    if step_type == "forward":
        return msub.control_command("up", params.get("gear"))
    if step_type == "backward":
        return msub.control_command("down", params.get("gear"))
    if step_type == "left":
        return msub.control_command("left", params.get("gear"))
    if step_type == "right":
        return msub.control_command("right", params.get("gear"))
    if step_type == "stop":
        return msub.control_command("stop")
    if step_type == "wait":
        seconds = float(params.get("seconds", 3))
        end_ts = time.time() + seconds
        while time.time() < end_ts:
            if _stop_flag.is_set():
                break
            time.sleep(0.05)
        return {"status": "success", "message": f"等待 {seconds} 秒"}
    if step_type == "horn":
        aud.horn_sound.play()
        return {"status": "success", "message": "鸣笛"}
    if step_type == "park":
        return msub.handbrake_pull()
    if step_type == "unpark":
        return msub.handbrake_release()
    if step_type == "speak":
        text = params.get("text", "你好呀，我是弦月小车")
        aud.gen_tts(text)
        aud.play_tts()
        return {"status": "success", "message": "语音播报完成"}
    return {"status": "error", "message": f"未知指令: {step_type}"}


def _run_worker(shortcut):
    steps = shortcut.get("steps", [])
    name = shortcut.get("name", "未命名指令")
    aud.play_ui("shortcut_start", 0.7)
    aud.play_voice("指令开始")
    logs.info("SHORTCUT", f"开始执行: {name}，共 {len(steps)} 步")
    for index, step in enumerate(steps):
        if _stop_flag.is_set():
            break
        label = STEP_TYPES.get(step.get("type"), {}).get("label", "未知")
        _set_state(index=index, step=label, message=f"执行中 {index + 1}/{len(steps)} · {label}")
        try:
            result = _execute_step(step) or {}
            if result.get("status") == "error":
                logs.warn("SHORTCUT", f"{name} 第 {index + 1} 步失败: {result.get('message')}")
                aud.play_ui("error", 0.6)
                aud.play_voice("执行失败")
                _set_state(running=False, message=f"中断：{result.get('message', '执行失败')}", index=-1)
                return
        except Exception as e:
            logs.error("SHORTCUT", f"{name} 第 {index + 1} 步异常: {e}")
            aud.play_ui("error", 0.6)
            aud.play_voice("执行失败")
            _set_state(running=False, message=f"异常：{e}", index=-1)
            return
        if index < len(steps) - 1 and not _stop_flag.is_set():
            time.sleep(STEP_GAP)
    stopped = _stop_flag.is_set()
    _set_state(running=False, index=-1, step="",
               message="已停止" if stopped else f"{name} 执行完成")
    if not stopped:
        aud.play_ui("shortcut_done", 0.7)
        aud.play_voice("指令完成")
    logs.info("SHORTCUT", f"结束执行: {name}，{'已停止' if stopped else '已完成'}")


def get_names():
    return [str(s.get("name", "")).strip() for s in load_data().get("shortcuts", []) if s.get("name")]


def run_shortcut(name):
    if _run_state.get("running"):
        return {"status": "error", "message": "已有快捷指令正在执行"}
    keyword = str(name or "").strip()
    if not keyword:
        return {"status": "error", "message": "请提供快捷指令名称"}
    data = load_data()
    target = next((s for s in data.get("shortcuts", []) if str(s.get("name", "")).strip() == keyword), None)
    if not target:
        return {"status": "error", "message": f"快捷指令「{keyword}」不存在"}
    steps = target.get("steps", [])
    if not steps:
        return {"status": "error", "message": "该指令还没有拼装步骤"}
    _stop_flag.clear()
    _set_state(running=True, name=target.get("name", ""), index=0, total=len(steps),
               step="准备中", message="准备执行", start_ts=time.time())
    threading.Thread(target=_run_worker, args=(target,), daemon=True, name="shortcut_run").start()
    return {"status": "success", "message": f"开始执行 {target.get('name', '')}", "total": len(steps)}
