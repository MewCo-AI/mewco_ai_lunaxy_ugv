import asyncio
import json
import os
import random
import re
import threading
import time
import webbrowser as wb
import agent as agt
import audio as aud
import camera as cam
import config as cfg
import drive as drv
import function as funct
import hardware as hw
import messaging as mes
import wifi_bluetooth as wfbt
from datetime import datetime
from pathlib import Path
from threading import Thread

APPS_FILE = Path("data/db/app.json")
PREINSTALLED_APPS = [
    {"id": 1, "name": "控制", "icon": "gamepad", "action": "window", "url": "/control", "preinstalled": True},
    {"id": 2, "name": "音乐", "icon": "music", "action": "player_extended", "preinstalled": True},
    {"id": 3, "name": "小月助手", "icon": "assistant", "action": "window", "url": "/assistant", "preinstalled": True},
    {"id": 4, "name": "行车影像", "icon": "camera", "action": "window", "url": "/dash_cam", "preinstalled": True},
    {"id": 5, "name": "设置", "icon": "settings", "action": "window", "url": "/settings", "preinstalled": True},
    {"id": 6, "name": "全部应用", "icon": "all", "action": "os_desktop", "preinstalled": True},
    {"id": 18, "name": "快捷指令", "icon": "shortcut", "action": "window", "url": "/shortcuts", "preinstalled": True},
    {"id": 7, "name": "辅助驾驶", "icon": "asst_drive", "action": "window", "url": "/asst_drive", "preinstalled": True},
    {"id": 8, "name": "电话", "icon": "phone", "action": "window", "url": "/phone", "preinstalled": True},
    {"id": 9, "name": "枫云车友会", "icon": "club", "action": "window", "url": "/club", "preinstalled": True},
    {"id": 10, "name": "我的车辆", "icon": "vehicle", "action": "window", "url": "/my_vehicle", "preinstalled": True},
    {"id": 11, "name": "跨端互联", "icon": "link", "action": "window", "url": "/link", "preinstalled": True},
    {"id": 12, "name": "VRM角色", "icon": "vrm", "action": "window", "url": "/vrm", "preinstalled": True},
    {"id": 13, "name": "弦月小车APP", "icon": "mobile", "action": "window", "url": "/mobile", "preinstalled": True},
    {"id": 14, "name": "应用商店", "icon": "app_store", "action": "window", "url": "/app_store", "preinstalled": True},
    {"id": 15, "name": "资源管理", "icon": "resource", "action": "window", "url": "/resource", "preinstalled": True},
    {"id": 16, "name": "枫云全景声", "icon": "panorama", "action": "window", "url": "/panorama", "preinstalled": True},
    {"id": 17, "name": "哨兵模式", "icon": "sentinel", "action": "window", "url": "/sentinel", "preinstalled": True},
]
OPTIONAL_APPS = [
    {"id": 101, "name": "在线广播", "icon": "radio", "action": "embedded",
     "url": "https://www.radio.cn/pc-portal/erji/radioStation.html", "title": "📻 在线广播",
     "description": "全国广播电台在线收听", "category": "音频"},
    {"id": 102, "name": "地图", "icon": "map", "action": "embedded", "url": "https://ditu.amap.com/",
     "title": "🗺️ 地图", "description": "高德地图导航服务", "category": "出行"},
    {"id": 103, "name": "哔哩哔哩", "icon": "tv", "action": "embedded", "url": "https://www.bilibili.com/v/popular/all",
     "title": "📺 哔哩哔哩", "description": "B站热门视频，随时看", "category": "影音"},
    {"id": 104, "name": "虚境计划", "icon": "never_realm", "action": "embedded",
     "url": "https://car.babelnucleus.com/?access_type=car",
     "title": "💤 虚境计划·Never Realm", "description": "享受AI猫娘Ruby放松和助眠", "category": "健康"},
    {"id": 105, "name": "HA智家", "icon": "ha_home", "action": "embedded", "url": "https://demo.home-assistant.io/",
     "title": "🏠 HA智家", "description": "智能家居中控台", "category": "扩展"},
    {"id": 106, "name": "喜马拉雅", "icon": "ximalaya", "action": "embedded",
     "url": "https://www.ximalaya.com/category/a1005/",
     "title": "🎧 喜马拉雅", "description": "每一天的精神食粮", "category": "音频"},
    {"id": 107, "name": "明日方舟：终末地", "icon": "endfield", "action": "embedded",
     "url": "https://endfield.hypergryph.com/cloud",
     "title": "🎮 明日方舟：终末地", "description": "跨越边境，直至前线", "category": "游戏"},
    {"id": 108, "name": "异环", "icon": "nte", "action": "embedded", "url": "https://yh.wanmei.com/cloud/",
     "title": "🎮 异环", "description": "一切正常，就是异常", "category": "游戏"},
    {"id": 109, "name": "鸣潮", "icon": "mingchao", "action": "embedded", "url": "https://mc.kurogames.com/cloud/#/",
     "title": "🎮 鸣潮", "description": "鸣潮往复，文明不屈", "category": "游戏"},
    {"id": 110, "name": "蓝色星原", "icon": "lsxy", "action": "embedded", "url": "https://azurpromilia.manjuu.com/cloudgame",
     "title": "🎮 蓝色星原", "description": "美少女・抓宠・大世界，我全都要", "category": "游戏"},
    {"id": 111, "name": "原神", "icon": "genshin", "action": "window", "url": "https://ys.mihoyo.com/cloud/#/",
     "description": "跨越尘世的探索之旅", "category": "游戏"},
    {"id": 112, "name": "崩坏：星穹铁道", "icon": "starrail", "action": "window",
     "url": "https://sr.mihoyo.com/cloud/#/", "description": "愿此行，终抵群星", "category": "游戏"},
    {"id": 113, "name": "休闲模拟驾驶", "icon": "drive_game", "action": "window", "url": "https://slowroads.io/",
     "description": "慢生活驾驶模拟游戏", "category": "游戏"}]
ALLOWED_IMAGE_EXT = {'.png', '.jpg', '.jpeg', '.webp', '.bmp', '.gif'}
ALLOWED_AUDIO_EXT = {'.mp3', '.flac', '.wav', '.m4a', '.ogg', '.aac'}
ALLOWED_VRM_EXT = {'.vrm'}
PHONE_CHAT_MAX_MESSAGES = 500
current_move_gear = cfg.ugv_move_gear
current_rotate_gear = cfg.ugv_rotate_gear
playlist = aud.scan_music_files()
current_play_index = 0
current_loop_mode = 0
bluetooth_cache = {'devices': [], 'last_scan': 0, 'best_signal': None}
vehicle_data = {"speed_x": "0 km/h", "speed_y": "0 km/h", "speed_z": "0 °/s", "acc_x": "0 m/s²", "acc_y": "0 m/s²",
                "acc_z": "0 m/s²", "gyro_x": "0 °/s", "gyro_y": "0 °/s", "gyro_z": "0 °/s", "battery": 99,
                "range": funct.compute_range(99), "gear": "P",
                "media": {"playing": False, "song": playlist[current_play_index]["song"] if playlist else "暂无歌曲",
                          "artist": playlist[current_play_index]["artist"] if playlist else "未知歌手",
                          "album": playlist[current_play_index]["album"] if playlist else "暂无专辑",
                          "album_art": playlist[current_play_index]["album_art"] if playlist else None, "progress": 0,
                          "duration": playlist[current_play_index]["duration"] if playlist else 0, "volume": 99,
                          "current_index": current_play_index, "loop_mode": current_loop_mode}}
hardware_temp = "-"
vehicle_state = {"gear": "P", "direction": "neutral"}
phone_chat_messages = []
phone_chat_max_id = 0
voice_ui_state = {"awake": False, "phase": "idle", "user_text": "", "ai_text": "", "timestamp": 0}
low_battery_warned = False
_voice_ui_lock = threading.Lock()


def refresh_playlist():
    playlist.clear()
    playlist.extend(aud.scan_music_files())


def _set_voice_ui(**kwargs):
    with _voice_ui_lock:
        voice_ui_state.update(kwargs)
        voice_ui_state["timestamp"] = time.time()


def get_voice_ui_state():
    with _voice_ui_lock:
        return dict(voice_ui_state)


def update_current_song():
    global current_play_index, vehicle_data
    if playlist:
        song = playlist[current_play_index]
        vehicle_data["media"]["song"] = song["song"]
        vehicle_data["media"]["artist"] = song["artist"]
        vehicle_data["media"]["album"] = song["album"]
        vehicle_data["media"]["album_art"] = song["album_art"]
        vehicle_data["media"]["duration"] = song["duration"]
        vehicle_data["media"]["progress"] = 0
        vehicle_data["media"]["current_index"] = current_play_index


def get_lyrics(filename):
    name = Path(str(filename or "")).name
    if not name:
        return {"found": False, "lyrics": [], "song": ""}
    stem = Path(name).stem
    lrc_path = Path(cfg.music_path) / f"{stem}.lrc"
    result = {"found": False, "lyrics": [], "song": stem}
    if not lrc_path.exists():
        return result
    try:
        raw = lrc_path.read_text(encoding="utf-8", errors="ignore")
    except Exception as e:
        funct.warn("MEDIA", f"读取歌词失败 {lrc_path}: {e}")
        return result
    tag_re = re.compile(r"\[(\d{1,3}):(\d{1,2})(?:[.:](\d{1,3}))?]")
    offset = 0.0
    offset_match = re.search(r"\[offset:\s*(-?\d+)]", raw, re.IGNORECASE)
    if offset_match:
        try:
            offset = int(offset_match.group(1)) / 1000.0
        except:
            offset = 0.0
    lines = []
    for line in raw.splitlines():
        stamps = tag_re.findall(line)
        if not stamps:
            continue
        text = tag_re.sub("", line).strip()
        if not text:
            continue
        for minute, second, fraction in stamps:
            try:
                millis = float(fraction) / (1000.0 if len(fraction) == 3 else 100.0) if fraction else 0.0
                ts = int(minute) * 60 + int(second) + millis + offset
            except:
                continue
            lines.append({"time": round(max(0.0, ts), 2), "text": text})
    lines.sort(key=lambda x: x["time"])
    result["lyrics"] = lines
    result["found"] = bool(lines)
    return result


def ugv_state_loop():
    global vehicle_data, hardware_temp, vehicle_state, low_battery_warned
    while True:
        hw.update_ugv_robot_state()
        ugv_robot_data1 = hw.get_ugv_robot_state()
        battery_str = ugv_robot_data1.get('battery_percent', '0%')
        vehicle_data["battery"] = int(battery_str.replace('%', ''))
        vehicle_data["range"] = funct.compute_range(vehicle_data["battery"])
        if vehicle_data["battery"] <= 20 and not low_battery_warned:
            low_battery_warned = True
            funct.warn("POWER", f"电量偏低 {vehicle_data['battery']}%，请及时补能")
        elif vehicle_data["battery"] > 25:
            low_battery_warned = False
        vehicle_data["speed_x"] = ugv_robot_data1.get('speed_x', '0 km/h')
        vehicle_data["speed_y"] = ugv_robot_data1.get('speed_y', '0 km/h')
        vehicle_data["speed_z"] = ugv_robot_data1.get('speed_z', '0 °/s')
        vehicle_data["acc_x"] = ugv_robot_data1.get('acc_x', '0 m/s²')
        vehicle_data["acc_y"] = ugv_robot_data1.get('acc_y', '0 m/s²')
        vehicle_data["acc_z"] = ugv_robot_data1.get('acc_z', '0 m/s²')
        vehicle_data["gyro_x"] = ugv_robot_data1.get('gyro_x', '0 °/s')
        vehicle_data["gyro_y"] = ugv_robot_data1.get('gyro_y', '0 °/s')
        vehicle_data["gyro_z"] = ugv_robot_data1.get('gyro_z', '0 °/s')
        new_gear = funct.calculate_gear(vehicle_data["speed_x"])
        vehicle_data["gear"] = new_gear
        vehicle_state["gear"] = new_gear
        if int(time.time()) % 5 == 0:
            hardware_temp = funct.get_hardware_temp()
        time.sleep(1)


def get_vehicle_data():
    return {"battery": vehicle_data["battery"], "range": vehicle_data["range"], "speed_x": vehicle_data["speed_x"],
            "speed_y": vehicle_data["speed_y"], "speed_z": vehicle_data["speed_z"], "acc_x": vehicle_data["acc_x"],
            "acc_y": vehicle_data["acc_y"], "acc_z": vehicle_data["acc_z"], "gyro_x": vehicle_data["gyro_x"],
            "gyro_y": vehicle_data["gyro_y"], "gyro_z": vehicle_data["gyro_z"], "media": vehicle_data["media"],
            "gear": vehicle_data.get("gear", "P"), "direction": vehicle_state.get("direction", "neutral")}


def get_vehicle_status_for_ai():
    status = dict(vehicle_data)
    status["direction"] = vehicle_state.get("direction", "neutral")
    status["acc_switch"] = bool(drv.acc_switch)
    status["drive_mode"] = cfg.drive_mode
    status["cam_switch"] = cfg.cam_switch
    status["vision_radar_switch"] = cfg.vision_radar_switch
    status["lidar_switch"] = cfg.lidar_switch
    status["aeb_switch"] = cfg.aeb_switch
    status["fcw_switch"] = cfg.fcw_switch
    status["tsr_switch"] = cfg.tsr_switch
    return status


def control_command(command, gear=None):
    global current_move_gear, current_rotate_gear, vehicle_state
    if command in ('up', 'down', 'left', 'right'):
        if hw.get_handbrake_state():
            funct.warn("CONTROL", f"指令被拒绝(手刹已拉起): {command}")
            return {"status": "error", "message": "车辆处于P档（手刹已拉起），请先释放手刹后再操作"}
    if command == 'up':
        vehicle_state["direction"] = "neutral"
        result = hw.up_robot_ugv(gear if gear else current_move_gear)
    elif command == 'down':
        vehicle_state["direction"] = "neutral"
        result = hw.down_robot_ugv(gear if gear else current_move_gear)
    elif command == 'left':
        result = hw.turn_left_ugv(gear if gear else current_rotate_gear)
        if result["status"] == "success":
            vehicle_state["direction"] = "left"
    elif command == 'right':
        result = hw.turn_right_ugv(gear if gear else current_rotate_gear)
        if result["status"] == "success":
            vehicle_state["direction"] = "right"
    elif command == 'stop':
        vehicle_state["direction"] = "neutral"
        result = hw.emergency_stop_ugv()
    else:
        result = {"status": "error", "message": "无效的命令"}
    funct.info("CONTROL", f"命令={command} gear={gear} 结果={result.get('status')} {result.get('message')}")
    return result


def set_gear(gear_type, value):
    global current_move_gear, current_rotate_gear
    if gear_type == 'move':
        current_move_gear = value
    elif gear_type == 'rotate':
        current_rotate_gear = value
    else:
        return {"status": "error", "message": "无效的挡位类型"}
    funct.info("CONTROL", f"挡位设置 {gear_type}={value}")
    return {"status": "success", "message": f"{gear_type}挡位已设置为 {value}"}


def media_play_pause(playing):
    global vehicle_data
    vehicle_data["media"]["playing"] = playing
    return {"status": "success", "playing": vehicle_data["media"]["playing"]}


def media_next():
    global current_play_index, vehicle_data
    if playlist:
        current_play_index = (current_play_index + 1) % len(playlist)
        update_current_song()
    return {"status": "success", "media": vehicle_data["media"]}


def media_prev():
    global current_play_index, vehicle_data
    if playlist:
        current_play_index = (current_play_index - 1) % len(playlist)
        update_current_song()
    return {"status": "success", "media": vehicle_data["media"]}


def media_play_index(index):
    global current_play_index, vehicle_data
    if playlist and 0 <= index < len(playlist):
        current_play_index = index
        update_current_song()
    return {"status": "success", "media": vehicle_data["media"]}


def set_loop_mode(mode):
    global current_loop_mode, vehicle_data
    if mode in [0, 1, 2]:
        current_loop_mode = mode
        vehicle_data['media']['loop_mode'] = current_loop_mode
    return {"status": "success", "mode": current_loop_mode}


def get_loop_mode():
    return {"mode": current_loop_mode}


def update_media(data):
    global vehicle_data
    if 'playing' in data:
        vehicle_data['media']['playing'] = data['playing']
    if 'volume' in data:
        vehicle_data['media']['volume'] = int(data['volume'])
    if 'progress' in data:
        vehicle_data['media']['progress'] = int(data['progress'])
    return {"status": "success", "media": vehicle_data['media']}


def get_system_status_payload():
    system_status2 = funct.get_system_status()
    return {"cpu_percent": system_status2["cpu_percent"], "lan_ping_ms": system_status2["lan_ping_ms"],
            "wan_ping_ms": system_status2.get("wan_ping_ms", 0), "hardware_temp": hardware_temp}


def get_snapshots():
    snapshots = []
    files = []
    for pattern in ("front_*.jpg", "rear_*.jpg", "snapshot_*.jpg"):
        files.extend(cam.SNAPSHOT_FOLDER.glob(pattern))
    files = sorted(files, key=lambda f: f.name, reverse=True)
    for img_file in files:
        filename = img_file.name
        thumbnail_file = cam.SNAPSHOT_FOLDER / f"thumb_{filename}"
        if filename.startswith("rear_"):
            cam_type = "rear"
        elif filename.startswith("front_"):
            cam_type = "front"
        else:
            cam_type = "unknown"
        snapshots.append({
            "filename": filename,
            "url": f"/api/snapshots/{filename}",
            "thumbnail_url": f"/api/snapshots/thumb_{filename}" if thumbnail_file.exists() else f"/api/snapshots/{filename}",
            "type": cam_type
        })
    return {"snapshots": snapshots}


def delete_snapshot(filename):
    filepath = cam.SNAPSHOT_FOLDER / filename
    thumb_path = cam.SNAPSHOT_FOLDER / f"thumb_{filename}"
    if filepath.exists():
        filepath.unlink()
    if thumb_path.exists():
        thumb_path.unlink()
    return True


def load_installed_ids():
    try:
        if APPS_FILE.exists():
            with open(APPS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                ids = data.get('installed', [])
                if isinstance(ids, list):
                    return set(int(i) for i in ids if isinstance(i, (int, str)) and str(i).isdigit())
    except Exception as e:
        print(f"加载app配置失败: {e}")
    return set()


def save_installed_ids(ids):
    try:
        APPS_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(APPS_FILE, 'w', encoding='utf-8') as f:
            json.dump({"installed": sorted(list(ids))}, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"保存app配置失败: {e}")
        return False


apps = []


def _resolve_app(app):
    item = dict(app)
    if item.get('name') == 'HA智家':
        ha_url = (getattr(cfg, 'ha_api', '') or '').strip()
        if ha_url:
            if not ha_url.startswith(('http://', 'https://')):
                ha_url = 'http://' + ha_url
            item['url'] = ha_url.rstrip('/')
    return item


def rebuild_apps():
    global apps
    installed_ids = load_installed_ids()
    result = [dict(a) for a in PREINSTALLED_APPS]
    for app in OPTIONAL_APPS:
        if app['id'] in installed_ids:
            result.append(_resolve_app(app))
    apps = result


rebuild_apps()


def install_app(app_id):
    try:
        app_id = int(app_id)
    except:
        return False, "无效的应用ID"
    valid_ids = {a['id'] for a in OPTIONAL_APPS}
    if app_id not in valid_ids:
        return False, "该应用不属于可安装应用"
    installed = load_installed_ids()
    if app_id in installed:
        return False, "该应用已安装"
    installed.add(app_id)
    if save_installed_ids(installed):
        rebuild_apps()
        funct.info("APP", f"安装应用 id={app_id}")
        return True, "安装成功"
    return False, "保存失败"


def uninstall_app(app_id):
    try:
        app_id = int(app_id)
    except:
        return False, "无效的应用ID"
    preinstalled_ids = {a['id'] for a in PREINSTALLED_APPS}
    if app_id in preinstalled_ids:
        return False, "预装应用不可卸载"
    installed = load_installed_ids()
    if app_id not in installed:
        return False, "已卸载"
    installed.discard(app_id)
    if save_installed_ids(installed):
        rebuild_apps()
        funct.info("APP", f"卸载应用 id={app_id}")
        return True, "卸载成功"
    return False, "保存失败"


def get_app_market():
    installed = load_installed_ids()
    market = []
    for app in OPTIONAL_APPS:
        item = _resolve_app(app)
        item['installed'] = app['id'] in installed
        market.append(item)
    return market


def get_installed_apps():
    return [dict(a) for a in apps]


def get_app_store_list_payload():
    return {"market": get_app_market(), "installed": get_installed_apps()}


# open_source_project_address:https://github.com/MewCo-AI/mewco_ai_lunaxy_ugv
def get_resource_info():
    music_path = Path(cfg.music_path)
    vrm_dir = Path("dist/assets/vrm_model")
    music_files = []
    if music_path.exists():
        for f in music_path.glob('*'):
            if f.is_file() and f.suffix.lower() in ALLOWED_AUDIO_EXT:
                base = f.stem
                album_art = None
                for ext in ALLOWED_IMAGE_EXT:
                    candidate = music_path / (base + ext)
                    if candidate.exists():
                        album_art = f"/api/resource/album_art/{candidate.name}"
                        break
                lrc = music_path / (base + ".lrc")
                music_files.append(
                    {"name": f.name, "size": f.stat().st_size, "size_display": funct.format_size(f.stat().st_size),
                     "mtime": int(f.stat().st_mtime), "album_art": album_art,
                     "lyrics": lrc.name if lrc.exists() else None,
                     "lyrics_size": lrc.stat().st_size if lrc.exists() else 0})
    vrm_models = []
    if vrm_dir.exists():
        for f in vrm_dir.glob('*.vrm'):
            vrm_models.append(
                {"name": f.name, "size": f.stat().st_size, "size_display": funct.format_size(f.stat().st_size),
                 "is_current": f.name == cfg.vrm_model_name})
    wallpaper_dir = Path("data/image/wallpaper")
    periods = ["morning", "daytime", "evening", "night"]
    period_wallpapers = {}
    for p in periods:
        f = wallpaper_dir / f"{p}.jpg"
        period_wallpapers[p] = f"/api/wallpaper/{p}" if f.exists() else ""
    ts = int(time.time())
    return {"music_files": sorted(music_files, key=lambda x: x['name']),
            "vrm_models": sorted(vrm_models, key=lambda x: x['name']), "music_path": str(music_path),
            "vrm_dir": str(vrm_dir), "user_avatar_url": f"/api/resource/image/user_avatar?v={ts}",
            "asst_avatar_url": f"/api/resource/image/asst_avatar?v={ts}",
            "wallpaper_url": f"/api/resource/image/wallpaper?v={ts}",
            "vrm_bg_url": f"/api/resource/image/vrm_bg?v={ts}", "current_vrm": cfg.vrm_model_name,
            "period_wallpapers": period_wallpapers}


def resource_upload(resource_type, file, custom_name=""):
    if not file:
        return {"success": False, "message": "没有收到文件"}, 400
    raw_name = custom_name if custom_name else file.filename
    filename = funct.sanitize_filename(raw_name)
    if not filename:
        return {"success": False, "message": "无效的文件名"}, 400
    ext = os.path.splitext(funct.sanitize_filename(file.filename or ''))[1].lower() if resource_type == 'lyrics' \
        else os.path.splitext(filename)[1].lower()
    try:
        if resource_type == 'user_avatar':
            save_path = Path("data/image/ch/user_head.png")
            save_path.parent.mkdir(parents=True, exist_ok=True)
            file.save(str(save_path))
        elif resource_type == 'asst_avatar':
            save_path = Path("data/image/ch/asst_head.png")
            save_path.parent.mkdir(parents=True, exist_ok=True)
            file.save(str(save_path))
        elif resource_type == 'wallpaper':
            save_path = Path("data/image/wallpaper/daytime.jpg")
            save_path.parent.mkdir(parents=True, exist_ok=True)
            file.save(str(save_path))
        elif resource_type == 'vrm_bg':
            save_path = Path("dist/assets/image/bg.jpg")
            save_path.parent.mkdir(parents=True, exist_ok=True)
            file.save(str(save_path))
        elif resource_type == 'vrm_model':
            if ext not in ALLOWED_VRM_EXT:
                return {"success": False, "message": "只支持 .vrm 文件"}, 400
            save_path = Path("dist/assets/vrm_model") / filename
            save_path.parent.mkdir(parents=True, exist_ok=True)
            if save_path.exists():
                return {"success": False, "message": "同名文件已存在"}, 400
            file.save(str(save_path))
        elif resource_type == 'music':
            if ext not in ALLOWED_AUDIO_EXT:
                return {"success": False, "message": f"不支持的音频格式: {ext}"}, 400
            music_dir = Path(cfg.music_path)
            music_dir.mkdir(parents=True, exist_ok=True)
            save_path = music_dir / filename
            if save_path.exists():
                return {"success": False, "message": "同名音乐已存在"}, 400
            file.save(str(save_path))
            refresh_playlist()
        elif resource_type == 'lyrics':
            music_name = funct.sanitize_filename(custom_name)
            if not music_name:
                return {"success": False, "message": "请先选择对应的音乐文件"}, 400
            if ext not in {'.lrc', '.txt'}:
                return {"success": False, "message": "只支持 .lrc 歌词文件"}, 400
            music_dir = Path(cfg.music_path)
            if not (music_dir / music_name).is_file():
                return {"success": False, "message": "对应的音乐文件不存在"}, 400
            save_path = music_dir / (os.path.splitext(music_name)[0] + ".lrc")
            existed = save_path.exists()
            file.save(str(save_path))
            if existed:
                return {"success": True, "message": "歌词已更新", "filename": save_path.name,
                        "size_display": funct.format_size(save_path.stat().st_size)}, 200
        elif resource_type == 'album_art':
            if ext not in ALLOWED_IMAGE_EXT:
                return {"success": False, "message": f"不支持的图片格式: {ext}"}, 400
            music_dir = Path(cfg.music_path)
            music_dir.mkdir(parents=True, exist_ok=True)
            save_path = music_dir / filename
            file.save(str(save_path))
            refresh_playlist()
        elif resource_type in ('wallpaper_morning', 'wallpaper_daytime', 'wallpaper_evening', 'wallpaper_night'):
            period = resource_type.split('_', 1)[1]
            save_path = Path(f"data/image/wallpaper/{period}.jpg")
            save_path.parent.mkdir(parents=True, exist_ok=True)
            file.save(str(save_path))
        else:
            return {"success": False, "message": f"未知的资源类型: {resource_type}"}, 400
        funct.info("RESOURCE", f"上传成功 type={resource_type} name={filename}")
        return {"success": True, "message": "上传成功", "filename": filename,
                "size_display": funct.format_size(save_path.stat().st_size)}, 200
    except Exception as e:
        funct.error("RESOURCE", f"上传失败 type={resource_type} name={filename} err={e}")
        return {"success": False, "message": f"上传失败: {e}"}, 500


def resource_delete(resource_type, name):
    name = funct.sanitize_filename(name)
    if not name:
        return {"success": False, "message": "缺少文件名"}, 400
    try:
        if resource_type == 'music':
            target = Path(cfg.music_path) / name
            if not target.exists():
                return {"success": False, "message": "文件不存在"}, 404
            target.unlink()
            base = os.path.splitext(name)[0]
            for ext in ALLOWED_IMAGE_EXT:
                album = Path(cfg.music_path) / (base + ext)
                if album.exists():
                    try:
                        album.unlink()
                    except:
                        pass
            refresh_playlist()
        elif resource_type == 'lyrics':
            if not name.lower().endswith('.lrc'):
                return {"success": False, "message": "只能删除 .lrc 歌词文件"}, 400
            target = Path(cfg.music_path) / name
            if not target.is_file():
                return {"success": False, "message": "歌词文件不存在"}, 404
            target.unlink()
        elif resource_type == 'album_art':
            target = Path(cfg.music_path) / name
            if not target.exists():
                return {"success": False, "message": "文件不存在"}, 404
            target.unlink()
            refresh_playlist()
        elif resource_type == 'vrm_model':
            if name == cfg.vrm_model_name:
                return {"success": False, "message": "当前正在使用的VRM模型不可删除"}, 400
            target = Path("dist/assets/vrm_model") / name
            if not target.exists():
                return {"success": False, "message": "文件不存在"}, 404
            target.unlink()
        else:
            return {"success": False, "message": "该资源类型不支持删除"}, 400
        funct.info("RESOURCE", f"删除成功 type={resource_type} name={name}")
        return {"success": True, "message": "删除成功"}, 200
    except Exception as e:
        funct.error("RESOURCE", f"删除失败 type={resource_type} name={name} err={e}")
        return {"success": False, "message": f"删除失败: {e}"}, 500


def resource_lyrics_path(name):
    name = funct.sanitize_filename(name)
    if not name or not name.lower().endswith('.lrc'):
        return None
    return Path(cfg.music_path) / name


def resource_lyrics_read(name):
    path = resource_lyrics_path(name)
    if not path:
        return {"success": False, "message": "无效的歌词文件名"}, 400
    if not path.is_file():
        return {"success": True, "content": "", "exists": False}, 200
    try:
        content = path.read_text(encoding='utf-8', errors='ignore')
        return {"success": True, "content": content, "exists": True}, 200
    except Exception as e:
        funct.error("RESOURCE", f"读取歌词失败 name={name} err={e}")
        return {"success": False, "message": f"读取歌词失败: {e}"}, 500


def resource_lyrics_save(name, content):
    path = resource_lyrics_path(name)
    if not path:
        return {"success": False, "message": "无效的歌词文件名"}, 400
    if not str(content or '').strip():
        return {"success": False, "message": "歌词内容不能为空"}, 400
    text = str(content)[:200000]
    stem = os.path.splitext(path.name)[0]
    music_dir = Path(cfg.music_path)
    if not any((music_dir / (stem + ext)).is_file() for ext in ALLOWED_AUDIO_EXT):
        return {"success": False, "message": "对应的音乐文件不存在"}, 400
    try:
        music_dir.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        funct.info("RESOURCE", f"歌词已保存 name={path.name}")
        return {"success": True, "message": "歌词已保存", "filename": path.name}, 200
    except Exception as e:
        funct.error("RESOURCE", f"保存歌词失败 name={name} err={e}")
        return {"success": False, "message": f"保存歌词失败: {e}"}, 500


def set_vrm_model(name):
    name = funct.sanitize_filename(name)
    if not name:
        return {"success": False, "message": "缺少模型名称"}, 400
    target = Path("dist/assets/vrm_model") / name
    if not target.exists():
        return {"success": False, "message": "模型不存在"}, 404
    config = cfg.load_config()
    config['vrm_model_name'] = name
    if cfg.save_config(config):
        cfg.reload_config()
        funct.info("RESOURCE", f"切换 VRM 模型 -> {name}")
        return {"success": True, "message": f"已切换到 {name}，请重启生效"}, 200
    return {"success": False, "message": "保存配置失败"}, 500


def get_cached_bluetooth_data():
    global bluetooth_cache
    current_time = time.time()
    if bluetooth_cache['last_scan'] > 0 and (current_time - bluetooth_cache['last_scan']) < wfbt.bluetooth_cache_ttl:
        return bluetooth_cache
    return None


def update_bluetooth_cache(data):
    global bluetooth_cache
    bluetooth_cache = data
    bluetooth_cache['last_scan'] = time.time()


def bluetooth_status():
    cached = get_cached_bluetooth_data()
    if cached and cached.get('best_signal'):
        return {'status': 'success', 'best_signal': cached['best_signal']}
    return {'status': 'scanning', 'best_signal': None, 'message': '扫描中，请稍后再试'}


def bluetooth_scan():
    cached = get_cached_bluetooth_data()
    if cached:
        return {'count': len(cached.get('devices', [])), 'devices': cached.get('devices', []),
                'best_signal': cached.get('best_signal'), 'from_cache': True}, 200
    try:
        result = asyncio.run(wfbt.scan_bluetooth_devices(timeout=5))
        update_bluetooth_cache({'devices': result.get('devices', []), 'best_signal': result.get('best_signal'),
                                'count': result.get('count', 0), 'last_scan': time.time()})
        return {'count': result.get('count', 0), 'devices': result.get('devices', []),
                'best_signal': result.get('best_signal')}, 200
    except Exception as e:
        funct.error("BT", f"蓝牙扫描失败: {e}")
        return {'error': str(e), 'count': 0, 'devices': []}, 500


def phone_chat_get_messages():
    messages = list(phone_chat_messages)
    return {"status": "success", "messages": messages, "server_max_id": phone_chat_max_id}


def phone_chat_send_message(name, text):
    global phone_chat_max_id
    name = (name or '').strip()[:20]
    text = (text or '').strip()[:500]
    if not name or not text:
        return {"status": "error", "message": "昵称和消息都不能为空"}, 400
    phone_chat_max_id += 1
    msg = {"id": phone_chat_max_id, "name": name, "text": text, "time": datetime.now().strftime("%H:%M:%S")}
    phone_chat_messages.append(msg)
    if len(phone_chat_messages) > PHONE_CHAT_MAX_MESSAGES:
        del phone_chat_messages[:len(phone_chat_messages) - PHONE_CHAT_MAX_MESSAGES]
    return {"status": "success", "message": msg}, 200


_voice_tts_lock = threading.Lock()


def _voice_speak(text):
    import asr
    with _voice_tts_lock:
        try:
            asr.set_speaking(True)
            aud.gen_tts(text)
            aud.play_tts()
        except Exception as e:
            funct.error("VOICE", f"TTS出错: {e}")
        finally:
            asr.set_speaking(False)
            asr.clear_audio_queue()


def _voice_play_reply(text):
    import asr
    with _voice_tts_lock:
        try:
            asr.set_speaking(True)
            aud.play_voice_reply(text)
        except Exception as e:
            funct.error("VOICE", f"语音播放出错: {e}")
        finally:
            asr.set_speaking(False)
            asr.clear_audio_queue()


def sense_voice_th():
    import asr
    import asr as vp
    WAKE_TIMEOUT_SEC = 30
    quit_words_str = "退出,退下,再见,拜拜,关闭,不聊,关机,停下,停止,打住,不用了,不必了,到此为止,休息,歇着吧,结束,不要说,够了,取消"
    QUIT_WORDS_RAW = tuple(w.strip() for w in quit_words_str.split(",") if w.strip())
    WAKE_REPLIES = ("我在呢", "我来啦", "我在听")
    SLEEP_REPLIES = ("下次见", "再见啦", "拜拜啦")
    wake_word_clean = asr.normalize_text(cfg.wake_word)
    if not wake_word_clean:
        funct.error("VOICE", "唤醒词归一化后为空，语音识别线程退出")
        return
    QUIT_WORDS = tuple(w for w in (asr.normalize_text(x) for x in QUIT_WORDS_RAW) if w)

    def extract_command(text_clean):
        if wake_word_clean not in text_clean:
            return ""
        return text_clean.partition(wake_word_clean)[2]

    state = {"awake": False, "last_activity": time.time()}
    state_lock = threading.Lock()

    def touch():
        with state_lock:
            state["last_activity"] = time.time()

    def set_awake(v):
        with state_lock:
            state["awake"] = v

    def is_awake():
        with state_lock:
            return state["awake"]

    def handle_command(msg, user_name=None):
        touch()
        _t0 = time.time()
        _set_voice_ui(awake=True, phase="thinking", user_text=msg, ai_text="")
        try:
            res = agt.chat_preprocess(msg, source='voice', user_name=user_name)
        except Exception as e1:
            funct.error("VOICE", f"处理指令失败: {e1}")
            res = "抱歉，出了点问题"
        funct.info("VOICE", f"指令处理完成 耗时={(time.time() - _t0) * 1000:.1f}ms user={user_name}")
        print(f"{cfg.asst_name}：{res}")
        _set_voice_ui(awake=True, phase="ai_reply", user_text=msg, ai_text=res)
        _voice_speak(res)
        touch()

    def timeout_worker():
        while True:
            time.sleep(0.5)
            if not is_awake():
                continue
            if _voice_tts_lock.locked():
                touch()
                continue
            with state_lock:
                idle = time.time() - state["last_activity"]
            if idle >= WAKE_TIMEOUT_SEC:
                set_awake(False)
                _set_voice_ui(awake=False, phase="idle", user_text="", ai_text="")
                funct.warn("VOICE", f"{WAKE_TIMEOUT_SEC}s 无交互，回到待唤醒")
                _voice_play_reply(random.choice(SLEEP_REPLIES))

    try:
        asr.init_models()
        asr.start_mic_stream()
        funct.info("VOICE", "麦克风与模型初始化完成，进入待唤醒")
    except Exception as e:
        funct.error("VOICE", f"初始化失败: {e}")
        return
    threading.Thread(target=timeout_worker, daemon=True, name="voice_timeout").start()
    for seg in asr.iter_speech_segments():
        if seg is None:
            continue
        try:
            text_raw = asr.transcribe(seg)
        except Exception as e:
            funct.error("ASR", f"识别出错: {e}")
            continue
        text = asr.normalize_text(text_raw)
        if not text:
            continue
        has_wake = wake_word_clean in text
        command = extract_command(text)
        if not is_awake():
            if not has_wake:
                continue
            if command and any(w in command for w in QUIT_WORDS):
                continue
            set_awake(True)
            touch()
            _set_voice_ui(awake=True, phase="listening", user_text="", ai_text="")
            funct.info("VOICE", f"唤醒触发 text={text_raw}")
            aud.play_ui("wake", 0.5)
            if command:
                speaker_name = None
                try:
                    if getattr(cfg, 'voiceprint_switch', 'off') == "on":
                        sp = vp.identify(seg)
                        if sp is None:
                            funct.warn("VOICE", "未识别到已录入声纹，忽略本次回答")
                            continue
                        speaker_name = sp["name"]
                        funct.info("VOICE", f"声纹识别命中 user={speaker_name} score={sp['score']}")
                except Exception as e:
                    funct.error("VOICE", f"声纹识别失败: {e}")
                handle_command(command, user_name=speaker_name)
            else:
                _voice_play_reply(random.choice(WAKE_REPLIES))
            continue
        print(f"{cfg.username}：{text_raw}")
        if any(w in text for w in QUIT_WORDS):
            set_awake(False)
            _set_voice_ui(awake=False, phase="idle", user_text="", ai_text="")
            funct.info("VOICE", f"收到退出指令 text={text_raw}")
            _voice_play_reply(random.choice(SLEEP_REPLIES))
            continue
        if has_wake:
            if not command:
                touch()
                continue
            text = command
        speaker_name = None
        try:
            if getattr(cfg, 'voiceprint_switch', 'off') == "on":
                sp = vp.identify(seg)
                if sp is None:
                    funct.warn("VOICE", "未识别到已录入声纹，忽略本次回答")
                    continue
                speaker_name = sp["name"]
                funct.info("VOICE", f"声纹识别命中 user={speaker_name} score={sp['score']}")
        except Exception as e:
            funct.error("VOICE", f"声纹识别失败: {e}")
        handle_command(text, user_name=speaker_name)


def handbrake_pull():
    funct.info("CONTROL", "手刹拉起")
    result = hw.pull_handbrake()
    if result.get("status") == "success":
        aud.play_voice("电子驻车已启动")
    return result


def handbrake_release():
    funct.info("CONTROL", "手刹释放")
    result = hw.release_handbrake()
    if result.get("status") == "success":
        aud.play_voice("电子驻车已解除")
    return result


def get_handbrake_state():
    return {"handbrake": hw.get_handbrake_state()}


def open_home_web():
    time.sleep(2)
    wb.open(f"{cfg.http_type}://127.0.0.1:{cfg.web_port}")


if cfg.voice_switch == "on":
    Thread(target=sense_voice_th).start()
if cfg.open_home_web_switch == "on":
    Thread(target=open_home_web).start()
if cfg.dingding_switch == "on":
    Thread(target=mes.run_dingding).start()
if cfg.qq_switch == "on":
    Thread(target=mes.run_qqbot).start()
Thread(target=ugv_state_loop).start()
