import json
import re
import threading
import time
import cv2
import requests as rq
import camera as cam
import config as cfg
import drive as dri
import function as funct
import hardware as hw
import long_term_memory as ltm
from base64 import b64encode
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree as ET
from bs4 import BeautifulSoup
from openai import OpenAI

HISTORY_FILE = Path("data/db/history.txt")
MEMORY_FILE = Path("data/db/work_memory.json")
_history_lock = threading.Lock()
MEMORY_ROUNDS_MAP = {"临时": 5, "超长": 80, "较长": 40, "中等": 20, "较短": 10}
try:
    with open(MEMORY_FILE, 'r', encoding='utf-8') as memory_file:
        openai_history = json.load(memory_file)
        if not isinstance(openai_history, list):
            openai_history = []
except:
    openai_history = []
STATE_KEYWORD_MAP = {
    "vehicle": ("电量", "续航", "车速", "挡位", "手刹", "驾驶模式", "电压", "里程", "P档", "电池", "速度",
                "传感器模式"),
    "media": ("音乐", "歌曲", "播放", "暂停", "音量", "切歌", "上一首", "下一首", "静音", "歌手", "当前播放",
              "正在播放"),
    "media_library": ("播放列表", "歌单", "歌曲列表", "音乐库", "有哪些歌", "多少首歌", "曲目", "音乐文件",
                      "总共有多少首", "有哪些音乐"),
    "environment": ("天气", "气温", "下雨", "下雪", "晴", "湿度", "风力", "时间", "冷", "热"),
    "vision_radar": ("行人", "障碍物", "视觉", "摄像头", "检测", "前方", "前面", "周围", "危险", "太近", "盲区",
                     "后置摄像头", "后视", "后向目标"),
    "lidar": ("激光", "点云", "扫描", "测距", "障碍距离", "前向距离", "毫米波", "最近障碍", "lidar", "深度"),
    "gnss": ("定位", "GPS", "北斗", "卫星", "坐标", "纬度", "经度", "海拔", "航向", "GNSS"),
    "adas": ("AEB", "FCW", "ACC", "自动紧急制动", "前向碰撞", "自适应巡航", "辅助驾驶", "交通标志", "TSR", "驾驶辅助",
             "后向AEB", "后向碰撞", "RCW", "阈值"),
}
NON_VISUAL_CATEGORIES = {"vehicle", "media", "media_library", "environment"}


def _record_turn(user_msg, assistant_msg, user_name=None):
    global openai_history
    with _history_lock:
        openai_history.append({"role": "user", "content": user_msg})
        openai_history.append({"role": "assistant", "content": assistant_msg})
        limit_rounds = MEMORY_ROUNDS_MAP.get(cfg.memory_length, 5)
        max_messages = limit_rounds * 2
        if len(openai_history) > max_messages:
            del openai_history[:len(openai_history) - max_messages]
        try:
            with open(MEMORY_FILE, 'w', encoding='utf-8') as f:
                json.dump(openai_history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存记忆失败: {e}")
        try:
            HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
            user_label = (user_name or cfg.username or "探索者").strip() or "探索者"
            asst_name = (cfg.asst_name or "小月").strip() or "小月"

            def _indent(text):
                text = "" if text is None else str(text)
                lines = text.split("\n")
                if not lines:
                    lines = [""]
                return "\n".join("    " + ln for ln in lines)

            with open(HISTORY_FILE, "a", encoding="utf-8") as f:
                f.write(f"{user_label}:\n{_indent(user_msg)}\n\n")
                f.write(f"{asst_name}:\n{_indent(assistant_msg)}\n\n")
        except Exception as e:
            print(f"写入历史记录失败: {e}")
    try:
        if getattr(cfg, 'long_term_memory_switch', 'off') == "on":
            ltm.process_conversation_async(user_msg, assistant_msg)
    except Exception as e:
        print(f"长期记忆触发失败: {e}")


def read_history():
    items = []
    try:
        if not HISTORY_FILE.exists():
            return items
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception as e:
        print(f"读取历史记录失败: {e}")
        return items
    if not content.strip():
        return items
    user_name = (cfg.username or "探索者").strip() or "探索者"
    asst_name = (cfg.asst_name or "小月").strip() or "小月"
    blocks = []
    current_name = None
    current_lines = []

    def _flush():
        nonlocal current_name, current_lines
        if current_name is not None:
            while current_lines and not current_lines[-1].strip():
                current_lines.pop()
            text1 = "\n".join(current_lines).strip()
            blocks.append((current_name, text1))
        current_name = None
        current_lines = []

    for line in content.split("\n"):
        if not line.strip():
            if current_name is not None:
                _flush()
            continue
        stripped = line.strip()
        is_header = (not line.startswith((" ", "\t"))) and (stripped.endswith(":") or stripped.endswith("："))
        if is_header:
            _flush()
            current_name = stripped[:-1].strip()
            current_lines = []
            continue
        if current_name is None:
            continue
        if line.startswith("    "):
            current_lines.append(line[4:])
        elif line.startswith("\t"):
            current_lines.append(line[1:])
        else:
            current_lines.append(line.lstrip())
    _flush()
    for idx, (name, text) in enumerate(blocks):
        if name == user_name:
            role = "user"
        elif name == asst_name:
            role = "assistant"
        else:
            role = "user" if idx % 2 == 0 else "assistant"
        items.append({"role": role, "content": text})
    return items


def clear_memory():
    global openai_history
    with _history_lock:
        openai_history = []
        try:
            with open(MEMORY_FILE, 'w', encoding='utf-8') as f:
                json.dump([], f, ensure_ascii=False)
        except Exception as e:
            funct.error("AI", f"清空记忆失败: {e}")
            return {"status": "error", "message": f"清空记忆失败: {e}"}
    funct.info("AI", "AI 记忆已清空")
    return {"status": "success", "message": "AI 记忆已清空"}


def clear_history():
    try:
        HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            f.write("")
    except Exception as e:
        funct.error("AI", f"清空历史失败: {e}")
        return {"status": "error", "message": f"清空历史失败: {e}"}
    funct.info("AI", "聊天历史已清空")
    return {"status": "success", "message": "聊天历史已清空"}


def get_work_memory():
    with _history_lock:
        return list(openai_history)


def set_work_memory(items):
    global openai_history
    if not isinstance(items, list):
        return {"status": "error", "message": "格式错误，应为 JSON 数组"}
    cleaned = []
    for item in items:
        if isinstance(item, dict) and 'role' in item and 'content' in item:
            cleaned.append({"role": str(item['role']), "content": str(item['content'])})
    with _history_lock:
        openai_history = cleaned
        try:
            with open(MEMORY_FILE, 'w', encoding='utf-8') as f:
                json.dump(openai_history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            return {"status": "error", "message": f"保存失败: {e}"}
    return {"status": "success", "count": len(openai_history)}


def _build_vehicle_status(vehicle_data):
    try:
        handbrake = "拉起(P档)" if hw.get_handbrake_state() else "已释放(N档)"
    except:
        handbrake = "未知"
    return f"""
    [车辆状态]
    - 当前挡位: {vehicle_data.get('gear', 'P')}
    - 手刹状态: {handbrake}
    - 行驶方向: {vehicle_data.get('direction', 'neutral')}（left/right/neutral）
    - 电池电量: {vehicle_data.get('battery', 0)}%
    - 剩余续航: {vehicle_data.get('range', 0)} km
    - 纵向速度: {vehicle_data.get('speed_x', '0 km/h')}
    - 横向速度: {vehicle_data.get('speed_y', '0 km/h')}
    - 偏航角速度: {vehicle_data.get('speed_z', '0 °/s')}
    - 三轴加速度: X={vehicle_data.get('acc_x', '0')}, Y={vehicle_data.get('acc_y', '0')}, Z={vehicle_data.get('acc_z', '0')}
    - 三轴角速度: X={vehicle_data.get('gyro_x', '0')}, Y={vehicle_data.get('gyro_y', '0')}, Z={vehicle_data.get('gyro_z', '0')}
    - 驾驶模式: {vehicle_data.get('drive_mode', cfg.drive_mode)}
    - 传感器模式: {getattr(cfg, 'sensor_mode', 'simu')}
    """


def _build_media_status(vehicle_data):
    media = vehicle_data.get('media', {}) or {}
    total = 0
    current_idx = 0
    recent = []
    try:
        import main_sub as msub
        total = len(msub.playlist)
        current_idx = msub.current_play_index
        recent = [f"{s.get('song', '?')} - {s.get('artist', '?')}" for s in msub.playlist[:5]]
    except:
        pass
    loop_map = {0: '顺序播放', 1: '单曲循环', 2: '随机播放'}
    idx_text = f"{current_idx + 1} / {total}" if total else "0 / 0"
    return f"""
    [媒体状态]
    - 当前播放: {media.get('song', '无')} - {media.get('artist', '未知')}
    - 播放状态: {'播放中' if media.get('playing', False) else '已暂停'}
    - 音量: {media.get('volume', 0)}%
    - 进度: {media.get('progress', 0)} 秒 / 总时长 {media.get('duration', 0)} 秒
    - 循环模式: {loop_map.get(media.get('loop_mode', 0), '未知')}
    - 音乐库总曲目: {total} 首
    - 当前曲目索引: {idx_text}
    - 音乐库前5首: {'；'.join(recent) if recent else '无'}
    """


def _build_media_library_status(_vehicle_data):
    try:
        import main_sub as msub
        total = len(msub.playlist)
        current_idx = msub.current_play_index
        lines = []
        for i, s in enumerate(msub.playlist[:20]):
            mark = "▶" if i == current_idx else " "
            lines.append(f"{mark} {i + 1}. {s.get('song', '?')} - {s.get('artist', '?')} ({s.get('duration', 0)}s)")
    except Exception as e:
        return f"[音乐库]\n- 读取失败: {e}"
    return f"""
    [音乐库]
    - 总曲目: {total} 首
    - 当前索引: {current_idx + 1 if total else 0} / {total}
    - 前20首列表:
    {chr(10).join(lines) if lines else '无'}
    """


def _build_environment_status(_vehicle_data):
    weather = funct.get_weather_from_wttr()
    current_time_str = funct.now_str()
    return f"""
    [环境状态]
    - 当前位置(用户配置): {cfg.weather_city}
    - 天气状况: {weather.get('display_text', '获取失败')}
    - 当前时间: {current_time_str}
    """


def _build_vision_radar_status(vehicle_data):
    radar = cam.get_radar_data()
    targets = radar.get('targets', [])
    counts = radar.get('counts', {})
    count_text = ", ".join([f"{k}:{v}" for k, v in counts.items() if v > 0]) or "无"
    rear_targets = []
    rear_count_text = "无"
    try:
        rear_radar = getattr(cam, 'rear_radar_data', {}) or {}
        rear_targets = rear_radar.get('targets', []) or []
        rear_counts = rear_radar.get('counts', {}) or {}
        rear_count_text = ", ".join([f"{k}:{v}" for k, v in rear_counts.items() if v > 0]) or "无"
    except:
        pass
    return f"""
    [视觉雷达状态]
    - 前置视觉雷达开关: {vehicle_data.get('vision_radar_switch', cfg.vision_radar_switch)}
    - 前置摄像头开关: {vehicle_data.get('cam_switch', cfg.cam_switch)}
    - 前置检测目标总数: {len(targets)} 个
    - 前置目标分类统计: {count_text}
    - 前置最近目标(最多3个): {targets[:3] if targets else '无'}
    - 后置视觉雷达开关: {getattr(cfg, 'rear_vision_radar_switch', 'off')}
    - 后置摄像头开关: {getattr(cfg, 'rear_cam_switch', 'off')}
    - 后置检测目标总数: {len(rear_targets)} 个
    - 后置目标分类统计: {rear_count_text}
    """


def _build_lidar_status(vehicle_data):
    try:
        lidar = dri.get_lidar_data()
        sectors = lidar.get('sectors', [])
        if len(sectors) == 180:
            front_valid = [sectors[i] for i in list(range(0, 23)) + list(range(157, 180)) if sectors[i] > 0]
            front_min = min(front_valid) if front_valid else 0
        else:
            front_min = 0
        valid_count = sum(1 for s in sectors if s > 0)
        age = lidar.get('age')
        age_text = f"{age:.2f}s" if isinstance(age, (int, float)) else "无数据"
        return f"""
    [激光雷达状态]
    - 激光雷达开关: {vehicle_data.get('lidar_switch', cfg.lidar_switch)}
    - 连接状态: {'已连接' if lidar.get('connected') else '未连接'}
    - 端口: {getattr(cfg, 'lidar_port', '-')}
    - 有效方位扇区数: {valid_count} / {len(sectors) if sectors else 0}
    - 前方最近障碍物: {front_min} mm
    - 全向最近障碍物: {lidar.get('min_distance', 0)} mm
    - 数据时延: {age_text}
    """
    except Exception as e:
        return f"[激光雷达状态]\n- 数据获取失败: {e}"


def _build_gnss_status(_vehicle_data):
    try:
        gnss = dri.get_gnss_data()
        pos = gnss.get('position', {}) or {}
        fix_map = {0: "未定位", 1: "单点定位", 2: "差分定位", 4: "RTK固定解", 5: "RTK浮动解"}
        age_text = "无数据"
        age = gnss.get('last_update', 0)
        if age:
            try:
                age_text = f"{time.time() - age:.1f}s"
            except:
                age_text = "无数据"
        return f"""
    [GNSS定位状态]
    - 连接状态: {'已连接' if gnss.get('connected') else '未连接'}
    - 数据来源: {gnss.get('source', 'unknown')}
    - 错误信息: {gnss.get('error', '') or '无'}
    - 数据时延: {age_text}
    - 卫星总数: {gnss.get('total_satellites', 0)}
    - 参与定位卫星: {gnss.get('used_satellites', 0)}
    - 定位质量: {fix_map.get(pos.get('fix_quality', 0), '未知')}
    - 纬度: {pos.get('latitude')}
    - 经度: {pos.get('longitude')}
    - 海拔: {pos.get('altitude')} m
    - 地面速度: {pos.get('speed_kmh', 0)} km/h
    - 航向: {pos.get('course', 0)}°
    - UTC时间: {pos.get('utc_time', '--')}
    """
    except Exception as e:
        return f"[GNSS定位状态]\n- 数据获取失败: {e}"


def _build_adas_status(vehicle_data):
    return f"""
    [辅助驾驶状态]
    - AEB自动紧急制动开关: {vehicle_data.get('aeb_switch', cfg.aeb_switch)}
    - AEB视觉雷达阈值: {getattr(cfg, 'aeb_threshold_vision_radar', '-')}
    - AEB激光雷达阈值: {getattr(cfg, 'aeb_threshold_lidar', '-')} mm
    - AEB截图功能: {getattr(cfg, 'aeb_snapshot_switch', 'off')}
    - FCW前向碰撞预警开关: {vehicle_data.get('fcw_switch', cfg.fcw_switch)}
    - FCW视觉雷达阈值: {getattr(cfg, 'fcw_threshold_vision_radar', '-')}
    - FCW激光雷达阈值: {getattr(cfg, 'fcw_threshold_lidar', '-')} mm
    - TSR交通标志识别开关: {vehicle_data.get('tsr_switch', cfg.tsr_switch)}
    - ACC自适应巡航: {'已激活' if vehicle_data.get('acc_switch', False) else '未激活'}
    - ACC视觉雷达阈值: {getattr(cfg, 'acc_threshold_vision_radar', '-')}
    - ACC激光雷达阈值: {getattr(cfg, 'acc_threshold_lidar', '-')} mm
    - 后向AEB开关: {getattr(cfg, 'rear_aeb_switch', 'off')}
    - 后向AEB视觉阈值: {getattr(cfg, 'rear_aeb_threshold_vision_radar', '-')}
    - 后向碰撞预警开关: {getattr(cfg, 'rear_rcw_switch', 'off')}
    - 后向碰撞预警视觉阈值: {getattr(cfg, 'rear_rcw_threshold_vision_radar', '-')}
    - 摄像头开关: {vehicle_data.get('cam_switch', cfg.cam_switch)}
    - 后置摄像头开关: {getattr(cfg, 'rear_cam_switch', 'off')}
    - 传感器模式: {getattr(cfg, 'sensor_mode', 'simu')}
    """


# open_source_project_address:https://github.com/MewCo-AI/mewco_ai_lunaxy_ugv

STATUS_BUILDERS = {
    "vehicle": _build_vehicle_status,
    "media": _build_media_status,
    "media_library": _build_media_library_status,
    "environment": _build_environment_status,
    "vision_radar": _build_vision_radar_status,
    "lidar": _build_lidar_status,
    "gnss": _build_gnss_status,
    "adas": _build_adas_status,
}


ACTION_INTENT_MAP = {
    "chat_vlm": "摄像头场景问答",
    "get_news": "热搜新闻",
    "ol_search": "联网搜索",
    "prev_song": "上一首音乐",
    "next_song": "下一首音乐",
    "take_photo": "拍照",
    "run_shortcut": "执行快捷指令",
}
ACTION_INTENT_NAMES = list(ACTION_INTENT_MAP.values())
NAME_TO_FUNC = {v: k for k, v in ACTION_INTENT_MAP.items()}
DEFAULT_CHAT_INTENT_NAME = "日常闲聊"
NAME_TO_FUNC[DEFAULT_CHAT_INTENT_NAME] = "chat_vehicle"
INTENT_KEYWORDS = {
    "run_shortcut": ("快捷指令",),
    "chat_vlm": ("看到", "看见", "看看", "摄像头看到", "摄像头里", "摄像头画面", "摄像头拍到"),
    "get_news": ("新闻", "热搜", "资讯", "新鲜"),
    "ol_search": ("搜", "查", "联网"),
    "prev_song": ("上一",),
    "next_song": ("下一",),
    "take_photo": ("拍照", "茄子", "田七"),
}


def _match_state_categories(msg):
    return [cat for cat, kws in STATE_KEYWORD_MAP.items() if any(kw in msg for kw in kws)]


def _rule_recognize(msg):
    categories = _match_state_categories(msg)
    matched_intent = None
    for intent, keywords in INTENT_KEYWORDS.items():
        if any(kw in msg for kw in keywords):
            matched_intent = intent
            break
    if matched_intent:
        if matched_intent == "chat_vlm" and (set(categories) & NON_VISUAL_CATEGORIES):
            return {"intent": "chat_vehicle", "categories": categories}
        if matched_intent == "ol_search" and categories:
            return {"intent": "chat_vehicle", "categories": categories}
        return {"intent": matched_intent, "categories": categories}
    return {"intent": "chat_vehicle", "categories": categories}


def _extract_json(text):
    if not text:
        return None
    text = text.strip()
    try:
        return json.loads(text)
    except:
        pass
    m = re.search(r"\{.*}", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group())
        except:
            return None
    return None


def _llm_recognize(msg):
    actions = ACTION_INTENT_NAMES + [DEFAULT_CHAT_INTENT_NAME]
    cats = list(STATE_KEYWORD_MAP.keys())
    prompt = (
        "你是意图识别助手，请一次性分析用户消息，输出 JSON：\n"
        '{"intent": "动作意图", "categories": ["状态类别1", "状态类别2"]}\n'
        f"动作意图只能从这些里选：{', '.join(actions)}。\n"
        f"状态类别只能从这些里选：{', '.join(cats)}，表示用户想查询哪些车辆/车机数据。\n"
        "规则：\n"
        "1. 如果用户想让你看摄像头/图像画面，intent 选「摄像头场景问答」。\n"
        "2. 如果用户想搜索、查新闻，intent 选对应动作。\n"
        "3. 如果用户想运行或执行编排好的快捷指令，intent 选「执行快捷指令」。\n"
        "4. 如果只是问车辆/车机/APP/音乐/车友/保养等数据或闲聊，intent 选「日常闲聊」，并把想查询的状态类别填进 categories。\n"
        "5. categories 没有匹配就填空数组 []。\n"
        "6. 只输出 JSON，不要输出其他内容、不要带解释、不要用 Markdown 代码块。"
    )
    try:
        res = function_llm(prompt, msg)
        data = _extract_json(res)
        if not isinstance(data, dict):
            return _rule_recognize(msg)
        intent_name = str(data.get("intent", "")).strip()
        intent = NAME_TO_FUNC.get(intent_name, "chat_vehicle")
        raw_cats = data.get("categories", [])
        if isinstance(raw_cats, list):
            categories = [c for c in raw_cats if c in STATE_KEYWORD_MAP]
        else:
            categories = []
        if intent == "chat_vehicle" and not categories:
            categories = _match_state_categories(msg)
        return {"intent": intent, "categories": categories}
    except Exception as e:
        funct.error("AI", f"大模型意图识别失败: {e}，回退规则匹配")
        return _rule_recognize(msg)


def recognize_intent(msg):
    mode = getattr(cfg, 'intent_recog_mode', '规则匹配')
    if mode == "大模型判断":
        return _llm_recognize(msg)
    return _rule_recognize(msg)


def shortcut_agent(msg):
    import shortcut as sc
    text = str(msg or "")
    names = sc.get_names()
    if not names:
        return "您还没有保存任何快捷指令，请先到「快捷指令」应用里创建并保存。"
    compact = re.sub(r"\s+", "", text)
    target = next((name for name in sorted(names, key=len, reverse=True)
                   if name and (name in text or re.sub(r"\s+", "", name) in compact)), None)
    if not target:
        return "您提到的快捷指令不存在，请先到「快捷指令」应用里创建并保存。"
    result = sc.run_shortcut(target)
    if result.get("status") != "success":
        return f"快捷指令「{target}」执行失败：{result.get('message', '请稍后再试')}"
    return f"好的，已执行快捷指令「{target}」，共 {result.get('total', 0)} 步。"


def _prehandle_commands(msg, user_name, _t0, log_result=True):
    movement_commands = {
        "w": lambda: str(hw.up_robot_ugv(1)["message"]),
        "s": lambda: str(hw.down_robot_ugv(1)["message"]),
        "a": lambda: str(hw.turn_left_ugv(1)["message"]),
        "d": lambda: str(hw.turn_right_ugv(1)["message"]),
        "q": lambda: str(hw.emergency_stop_ugv()["message"]),
        "acc on": lambda: str(dri.turn_on_acc()),
        "acc off": lambda: str(dri.turn_off_acc()),
    }
    if msg in movement_commands:
        result = movement_commands[msg]()
        _record_turn(msg, result, user_name)
        if log_result:
            funct.info("AI", f"运动指令返回 耗时={(time.time() - _t0) * 1000:.1f}ms result={result}")
        return True, result
    smart_home_map = {"灯": funct.control_ha_lamp, "风扇": funct.control_ha_fan, "插座": funct.control_ha_plug}
    for device, control_func in smart_home_map.items():
        if device in msg and ("开" in msg or "关" in msg):
            result = control_func()
            _record_turn(msg, result, user_name)
            if log_result:
                funct.info("AI", f"智能家居指令返回 耗时={(time.time() - _t0) * 1000:.1f}ms result={result}")
            return True, result
    return False, None


def chat_preprocess(msg, source='local', user_name=None):
    _t0 = time.time()
    funct.info("AI", f"收到请求 source={source} user={user_name} msg={str(msg)[:120]}")
    handled, result = _prehandle_commands(msg, user_name, _t0)
    if handled:
        return result
    result_obj = recognize_intent(msg)
    intent = result_obj["intent"]
    categories = result_obj.get("categories", [])
    mode = getattr(cfg, 'intent_recog_mode', '规则匹配')
    funct.info("AI", f"意图识别 模式={mode} intent={intent} categories={categories}")
    try:
        if intent == "chat_vlm":
            result = chat_vlm(msg)
        elif intent == "get_news":
            result = get_news(msg)
        elif intent == "ol_search":
            result = ol_search(msg)
        elif intent == "prev_song":
            result = funct.prev_song()
        elif intent == "next_song":
            result = funct.next_song()
        elif intent == "take_photo":
            result = funct.take_photo()
        elif intent == "run_shortcut":
            result = shortcut_agent(msg)
        else:
            result = chat_vehicle(msg, categories=categories, user_name=user_name)
    except Exception as e:
        funct.error("AI", f"意图执行失败 intent={intent} err={e}")
        result = "处理请求时出现错误，请稍后再试"
    _record_turn(msg, result, user_name)
    funct.info("AI", f"chat_preprocess 完成 耗时={(time.time() - _t0) * 1000:.1f}ms intent={intent}")
    return result


def _build_chat_system_prompt(msg, categories=None, user_name=None):
    vehicle_data = {}
    try:
        import main_sub as msub
        vehicle_data = msub.get_vehicle_status_for_ai()
        if not isinstance(vehicle_data, dict):
            vehicle_data = {}
    except Exception as e:
        funct.warn("AI", f"读取车辆数据失败: {e}")
    parts = []
    for category, builder in STATUS_BUILDERS.items():
        try:
            parts.append(builder(vehicle_data))
        except Exception as e:
            parts.append(f"[{category}状态]\n- 获取失败: {e}")
    state_context = "\n".join(parts)
    system_prompt = f"{cfg.prompt}。以下是当前车辆状态信息:\n{state_context}"
    if user_name:
        system_prompt += f"\n\n当前对话用户：{user_name}。请以亲切、自然的语气与{user_name}交流。"
    if getattr(cfg, 'long_term_memory_switch', 'off') == "on":
        memory_text = ltm.get_memory_prompt()
        if memory_text:
            system_prompt += f"\n\n[长期记忆]\n{memory_text}"
    return system_prompt


def encode_image(image):
    _, buffer = cv2.imencode('.jpg', image)
    return b64encode(buffer).decode('utf-8')


def _iter_stream_text(stream, strip_markdown=False, skip_think=True):
    buf = ""
    skipping = False
    for chunk in stream:
        if not chunk.choices:
            continue
        delta = chunk.choices[0].delta.content or ""
        if not delta:
            continue
        buf += delta
        if skip_think:
            if not skipping and "<think>" in buf:
                skipping = True
            if skipping:
                if "</think>" in buf:
                    buf = buf.split("</think>", 1)[1]
                    skipping = False
                else:
                    continue
        if buf:
            out = buf.replace("#", "").replace("*", "") if strip_markdown else buf
            buf = ""
            if out:
                yield out
    if buf and not skipping:
        out = buf.replace("#", "").replace("*", "") if strip_markdown else buf
        if out:
            yield out


def chat_llm_stream(chat_prompt, msg):
    _t0 = time.time()
    try:
        messages = [{"role": "system", "content": chat_prompt}]
        messages.extend(openai_history)
        messages.append({"role": "user", "content": msg})
        stream = funct._call_llm(messages, stream=True)
        yield from _iter_stream_text(stream, strip_markdown=True)
        funct.info("LLM", f"流式调用完成 耗时={(time.time() - _t0) * 1000:.1f}ms model={cfg.llm_model}")
    except Exception as e:
        funct.error("LLM", f"流式调用失败 耗时={(time.time() - _t0) * 1000:.1f}ms err={e}")
        yield f"聊天大语言模型发生错误，详情：{e}"


def chat_llm(chat_prompt, msg):
    _t0 = time.time()
    try:
        messages = [{"role": "system", "content": chat_prompt}]
        messages.extend(openai_history)
        messages.append({"role": "user", "content": msg})
        completion = funct._call_llm(messages)
        res = completion.choices[0].message.content
        res = res.split("</think>")[-1].strip()
        funct.info("LLM", f"调用成功 耗时={(time.time() - _t0) * 1000:.1f}ms model={cfg.llm_model}")
        return res.replace("#", "").replace("*", "").strip()
    except Exception as e:
        funct.error("LLM", f"调用失败 耗时={(time.time() - _t0) * 1000:.1f}ms err={e}")
        return f"聊天大语言模型发生错误，详情：{e}"


def function_llm(fc_prompt, msg):
    _t0 = time.time()
    messages = [{"role": "system", "content": fc_prompt}, {"role": "user", "content": msg}]
    try:
        completion = funct._call_llm(messages)
        res = completion.choices[0].message.content
        res = res.split("</think>")[-1].strip()
        funct.info("LLM", f"function_llm 成功 耗时={(time.time() - _t0) * 1000:.1f}ms")
        return res.replace("#", "").replace("*", "").strip()
    except Exception as e:
        funct.error("LLM", f"function_llm 失败 耗时={(time.time() - _t0) * 1000:.1f}ms err={e}")
        return f"函数大语言模型发生错误，详情：{e}"


def chat_vlm_stream(msg):
    _t0 = time.time()
    if cfg.cam_switch == "on" or cfg.vision_radar_switch == "on":
        try:
            ret, frame = cam.cap.read()
            base64_image = encode_image(frame)
            messages = [
                {"role": "system", "content": f"{cfg.prompt}。你拥有车载摄像头图像识别能力"},
                {"role": "user", "content": [
                    {"type": "text", "text": msg},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}},
                ]},
            ]
            stream = funct._call_llm(messages, stream=True, base_url=cfg.vlm_base_url, api_key=cfg.vlm_api_key,
                                     model=cfg.vlm_model)
            yield from _iter_stream_text(stream, strip_markdown=False, skip_think=False)
            funct.info("VLM", f"流式调用完成 耗时={(time.time() - _t0) * 1000:.1f}ms model={cfg.vlm_model}")
        except Exception as e:
            funct.error("VLM", f"流式调用失败 耗时={(time.time() - _t0) * 1000:.1f}ms err={e}")
            yield f"视觉大模型发生错误，详情：{e}"
    else:
        funct.warn("VLM", "摄像头/视觉雷达未开启")
        yield "摄像头开关未开启"


def chat_vlm(msg):
    _t0 = time.time()
    if cfg.cam_switch == "on" or cfg.vision_radar_switch == "on":
        try:
            ret, frame = cam.cap.read()
            base64_image = encode_image(frame)
            messages = [
                {"role": "system", "content": f"{cfg.prompt}。你拥有车载摄像头图像识别能力"},
                {"role": "user", "content": [
                    {"type": "text", "text": msg},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}},
                ]},
            ]
            completion = funct._call_llm(messages, base_url=cfg.vlm_base_url, api_key=cfg.vlm_api_key, model=cfg.vlm_model)
            funct.info("VLM", f"调用成功 耗时={(time.time() - _t0) * 1000:.1f}ms model={cfg.vlm_model}")
            return completion.choices[0].message.content
        except Exception as e:
            funct.error("VLM", f"调用失败 耗时={(time.time() - _t0) * 1000:.1f}ms err={e}")
            return f"视觉大模型发生错误，详情：{e}"
    else:
        funct.warn("VLM", "摄像头/视觉雷达未开启")
        return "摄像头开关未开启"


def chat_vehicle(msg, categories=None, user_name=None):
    _t0 = time.time()
    try:
        system_prompt = _build_chat_system_prompt(msg, categories, user_name)
        funct.info("LLM", f"构造上下文完成 耗时={(time.time() - _t0) * 1000:.1f}ms")
        return chat_llm(system_prompt, msg)
    except Exception as e:
        funct.error("AI", f"AI聊天错误: {e}")
        return "AI服务繁忙，请稍后再试"


def chat_preprocess_stream(msg, source='web', user_name=None):
    _t0 = time.time()
    funct.info("AI", f"流式请求 source={source} user={user_name} msg={str(msg)[:120]}")
    handled, result = _prehandle_commands(msg, user_name, _t0, log_result=False)
    if handled:
        yield result
        return
    result_obj = recognize_intent(msg)
    intent = result_obj["intent"]
    categories = result_obj.get("categories", [])
    mode = getattr(cfg, 'intent_recog_mode', '规则匹配')
    funct.info("AI", f"意图识别 模式={mode} intent={intent} categories={categories}")
    full = ""
    try:
        if intent == "chat_vlm":
            stream = chat_vlm_stream(msg)
        elif intent == "get_news":
            stream = iter([get_news(msg)])
        elif intent == "ol_search":
            stream = iter([ol_search(msg)])
        elif intent == "prev_song":
            stream = iter([funct.prev_song()])
        elif intent == "next_song":
            stream = iter([funct.next_song()])
        elif intent == "take_photo":
            stream = iter([funct.take_photo()])
        elif intent == "run_shortcut":
            stream = iter([shortcut_agent(msg)])
        else:
            system_prompt = _build_chat_system_prompt(msg, categories, user_name)
            funct.info("LLM", f"构造上下文完成 耗时={(time.time() - _t0) * 1000:.1f}ms")
            stream = chat_llm_stream(system_prompt, msg)
    except Exception as e:
        funct.error("AI", f"意图执行失败 intent={intent} err={e}")
        stream = iter(["处理请求时出现错误，请稍后再试"])
    try:
        for piece in stream:
            if piece:
                full += piece
                yield piece
    except Exception as e:
        funct.error("AI", f"流式输出中断 intent={intent} err={e}")
        if not full:
            full = "处理请求时出现错误，请稍后再试"
            yield full
    _record_turn(msg, full, user_name)
    funct.info("AI", f"chat_preprocess_stream 完成 耗时={(time.time() - _t0) * 1000:.1f}ms intent={intent}")


def get_news(msg):
    _t0 = time.time()

    def get_news_from_rss(news_url):
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                          '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
        res = rq.get(news_url, headers=headers, timeout=5)
        xml_content = res.content.decode("utf-8")
        root1 = ET.fromstring(xml_content)
        titles = []
        for item in root1.findall(".//item"):
            title_elem = item.find("title")
            if title_elem is not None and title_elem.text:
                titles.append(title_elem.text.strip())
        return "\n".join(titles)

    try:
        if "世界" in msg or "国际" in msg:
            news_result = get_news_from_rss("https://www.chinanews.com.cn/rss/world.xml")
        elif "财经" in msg or "经济" in msg:
            news_result = get_news_from_rss("https://www.chinanews.com.cn/rss/finance.xml")
        elif "科技" in msg or "数码" in msg:
            news_result = get_news_from_rss("https://www.ithome.com/rss")
        elif "AI" in msg or "ai" in msg or "人工智能" in msg:
            news_result = get_news_from_rss("https://www.qbitai.com/feed")
        else:
            news_result = get_news_from_rss("https://www.chinanews.com.cn/rss/society.xml")
        return function_llm(
            "请你扮演一名专业的新闻评论员和我对话，完整阅读我给你的新闻热搜，并简要地回答我的问题，输出为一段话，不要分段，不要用MarkDown格式",
            f"{news_result}。上面是完整的新闻热搜，请你根据这些热搜，分析并发表你的观点见解并回答我的问题，我的问题是：{msg}？回答不要超过100个字")
    except Exception as e:
        funct.error("NEWS", f"失败 耗时={(time.time() - _t0) * 1000:.1f}ms err={e}")
        return f"新闻服务维护中，请一段时间后再试，错误详情：{e}"
    finally:
        funct.info("NEWS", f"新闻处理完成 耗时={(time.time() - _t0) * 1000:.1f}ms")


def ol_search(msg):
    _t0 = time.time()

    def web_search(query):
        try:
            resp = rq.get(f"https://bing.com/search?q={query}", timeout=5)
            soup = BeautifulSoup(resp.text, "html.parser")
            snippet_list = []
            for item in soup.select("li.b_algo"):
                try:
                    snippet_tag = item.select_one(".b_caption p")
                    snippet = snippet_tag.get_text(strip=True) if snippet_tag else ""
                    snippet_list.append(snippet)
                except:
                    continue
            return "\n".join(snippet_list)
        except Exception as e1:
            funct.warn("SEARCH", f"搜索异常: {e1}")
            return "未获取到搜索结果"

    def extract_keyword():
        return function_llm(
            "你是一个专业的搜索关键词提取器，需要把用户输入信息中想查询的重要的关键词提取出来。仅需输出提取后的重要关键词，忽略不重要的词语，不要输出其他内容，用空格分隔",
            f"下面是用户的消息，请你对其中的重要的关键词进行提取：{msg}。仅需输出提取后的重要关键词，忽略不重要的词语，不要输出其他内容，用空格分隔。")

    try:
        search_content = extract_keyword()
        funct.info("SEARCH", f"关键词提取完成 keywords={search_content}")
        search_result = web_search(search_content)
        return function_llm(
            "你是一个专业的搜索总结助手，我输入我的问题和杂乱的内容，你输出整理好的内容为详细的一段话，不要分段，回答不要超过200个字",
            f"{search_result}。上面是完整的搜索结果，请你根据这些搜索结果，分析并回答我的问题，我的问题是：{msg}？")
    except Exception as e:
        funct.error("SEARCH", f"失败 耗时={(time.time() - _t0) * 1000:.1f}ms err={e}")
        return f"联网搜索服务维护中，请一段时间后再试，详情：{e}"
    finally:
        funct.info("SEARCH", f"搜索完成 耗时={(time.time() - _t0) * 1000:.1f}ms")
