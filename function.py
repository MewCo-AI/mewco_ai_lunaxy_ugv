import asyncio
import base64
import hashlib
import io
import json
import re
import socket
import threading
import time
import uuid
from collections import deque
from datetime import datetime, timedelta
from pathlib import Path
from threading import Thread
import psutil
import pygame as pg
import pynvml as nv
import requests as rq
import config as cfg
from homeassistant_api import Client as hClient
from ping3 import ping
from PIL import Image
from qrcode.main import QRCode
from openai import OpenAI


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def run_async(coro):
    return asyncio.run(coro)


def valid_hash(value):
    return bool(re.fullmatch(r'[0-9A-F]{4}', str(value).strip().upper()))


def _call_llm(messages, stream=False, enable_thinking=False, base_url=None, api_key=None, model=None):
    client = OpenAI(base_url=base_url or cfg.llm_base_url, api_key=api_key or cfg.llm_api_key)
    kwargs = {"model": model or cfg.llm_model, "messages": messages, "stream": stream}
    if enable_thinking is not None:
        kwargs["extra_body"] = {"enable_thinking": enable_thinking}
    return client.chat.completions.create(**kwargs)


_MAX_LOGS = 5000
_logs = deque(maxlen=_MAX_LOGS)
_log_lock = threading.Lock()
_sequence = 0
_LEVELS = {"DEBUG", "INFO", "WARN", "ERROR"}


def log(level, module, message):
    global _sequence
    level = (str(level) or "INFO").upper()
    if level not in _LEVELS:
        level = "INFO"
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    line = f"[{ts}] [{level:<5}] [{module}] {message}"
    with _log_lock:
        _sequence += 1
        _logs.append({"id": _sequence, "line": line})
    return line


def debug(module, message): log("DEBUG", module, message)


def info(module, message):  log("INFO", module, message)


def warn(module, message):  log("WARN", module, message)


def error(module, message): log("ERROR", module, message)


def get_logs(since_id=0):
    with _log_lock:
        items = [item for item in _logs if item["id"] > since_id]
        return {"logs": items, "max_id": _sequence, "count": len(_logs)}


def export_text():
    with _log_lock:
        return "\n".join(item["line"] for item in _logs)


def clear():
    global _sequence
    with _log_lock:
        _logs.clear()
        _sequence = 0


import audio as aud
import camera as cam
import wifi_bluetooth as wfbt

system_status = {"cpu_percent": 0, "lan_ping_ms": 0, "wan_ping_ms": 0}
FRIENDS_FILE = Path("data/db/friends.json")
VEHICLES_FILE = Path("data/db/my_vehicles.json")
MAINTENANCE_FILE = Path("data/db/maintenance.txt")
WALLPAPER_DIR = Path("data/image/wallpaper")
WALLPAPER_PERIODS = ("morning", "daytime", "evening", "night")


def hash_mac_suffix(mac):
    if not mac:
        return ""
    clean = str(mac).upper().replace(':', '').replace('-', '').replace(' ', '').replace('.', '')
    suffix = clean[-4:] if len(clean) >= 4 else clean
    if len(suffix) != 4:
        return ""
    return hashlib.sha256(suffix.encode('utf-8')).hexdigest()[-4:].upper()


_WEATHER_CACHE_INTERVAL = 15 * 60
_weather_cache = {"display_text": "☀️ 26℃ 💧60% 💨东南2"}


def _fetch_weather_from_wttr():
    try:
        api = f"https://wttr.in/{cfg.weather_city}?format=j1&lang=zh"
        res = rq.get(api, timeout=5).json()
        current = res["current_condition"][0]
        weather_desc = current["lang_zh"][0]["value"] if "lang_zh" in current and current["lang_zh"] else \
            current["weatherDesc"][0]["value"]
        temp_c = current["temp_C"]
        humidity = current["humidity"]
        wind_speed_kmh = int(current["windspeedKmph"])
        wind_scale = int(wind_speed_kmh / 5) if wind_speed_kmh >= 5 else 0
        if wind_scale < 0:
            wind_scale = 0
        elif wind_scale > 12:
            wind_scale = 12
        wind_direction = current["winddir16Point"]
        wind_map = {"SW": "西南", "NW": "西北", "SE": "东南", "NE": "东北", "N": "北", "S": "南", "E": "东", "W": "西"}
        for key, value in wind_map.items():
            if key in wind_direction:
                wind_direction = value
                break
        weather_map = {"light rain shower": "🌦️", "patchy rain nearby": "🌦️", "light drizzle": "🌦️", "sunny": "☀️",
                       "cloudy": "⛅", "overcast": "☁️", "heavy rain": "🌧️", "light rain": "🌦️", "clear": "🌙",
                       "thundery": "🌩️", "torrential rain": "🌧️", "haze": "🌫️", "smoke": "🌫️", "moderate rain": "🌧️"}
        desc_lower = weather_desc.lower()
        weather_emoji = next((emoji for keyword, emoji in weather_map.items() if keyword in desc_lower), weather_desc)
        display_text = f"{weather_emoji} {temp_c}℃ 💧{humidity}% 💨{wind_direction}{wind_scale}"
        return {"display_text": display_text}
    except Exception as e:
        print(f"获取天气数据失败: {e}")
        return {"display_text": "☀️ 26℃ 💧60% 💨东南2"}


def _weather_cache_loop():
    global _weather_cache
    while True:
        _weather_cache = _fetch_weather_from_wttr()
        time.sleep(_WEATHER_CACHE_INTERVAL)


def get_weather_from_wttr():
    return _weather_cache


def compute_range(battery_percent):
    if isinstance(battery_percent, str):
        battery_percent = int(battery_percent.replace('%', ''))
    full_range = 550 if cfg.sensor_mode == "simu" else 15
    return int(full_range * (battery_percent / 100))


def system_status_loop():
    global system_status
    last_ping_time = 0
    last_wan_ping_time = 0
    while True:
        system_status["cpu_percent"] = psutil.cpu_percent(interval=1)
        current_time = time.time()
        if current_time - last_ping_time >= 2:
            try:
                lan_ping_ms = ping(cfg.router_ip, timeout=3)
                if lan_ping_ms is not None:
                    system_status["lan_ping_ms"] = int(lan_ping_ms * 1000)
                else:
                    system_status["lan_ping_ms"] = 999
            except Exception as e:
                print(f"局域网Ping失败: {e}")
                system_status["lan_ping_ms"] = 999
            last_ping_time = current_time
        if current_time - last_wan_ping_time >= 5:
            try:
                wan_ping_ms = ping("119.29.29.29", timeout=3)
                if wan_ping_ms is not None:
                    system_status["wan_ping_ms"] = int(wan_ping_ms * 1000)
                else:
                    system_status["wan_ping_ms"] = 999
            except Exception as e:
                print(f"公网Ping失败: {e}")
                system_status["wan_ping_ms"] = 999
            last_wan_ping_time = current_time
        time.sleep(1)


def get_system_status():
    return system_status


def _control_ha(entity_key, label):
    try:
        client = hClient(f"{cfg.ha_api}/api/", cfg.ha_key)
        button = client.get_domain("button")
    except Exception as e:
        return f"Home Assistant配置错误，详情：{e}"
    try:
        result = button.press(entity_id=getattr(cfg, entity_key))
        if len(result) == 0:
            return f"{label}不在线"
    except:
        return f"{label}不在线"
    return f"操作{label}成功"


def control_ha_lamp():
    return _control_ha("entity_id_lamp", "灯")


def control_ha_fan():
    return _control_ha("entity_id_fan", "风扇")


def control_ha_plug():
    return _control_ha("entity_id_plug", "插座")


def get_speed_by_gear(gear, direction):
    if gear < 1:
        gear = 1
    if gear > 6:
        gear = 6
    speed = gear * 0.05
    return speed * direction


def calculate_gear(speed_x):
    try:
        if isinstance(speed_x, str):
            speed_val = float(speed_x.split()[0])
        else:
            speed_val = float(speed_x)
        if speed_val > 0.1:
            if cfg.engine_sound_switch == "on":
                if not pg.mixer.music.get_busy():
                    if speed_val > 96:
                        aud.play_forward_sound(aud.forward_sound_very_high)
                    elif speed_val > 72:
                        aud.play_forward_sound(aud.forward_sound_high)
                    elif speed_val > 48:
                        aud.play_forward_sound(aud.forward_sound_medium)
                    elif speed_val > 24:
                        aud.play_forward_sound(aud.forward_sound_low)
                    else:
                        aud.play_forward_sound(aud.forward_sound_very_low)
            return "D"
        elif speed_val < -0.1:
            if cfg.reverse_beep_switch == "on":
                aud.reverse_sound.play()
            return "R"
        else:
            import hardware as _hw
            if _hw.get_handbrake_state():
                return "P"
            else:
                return "N"
    except (ValueError, IndexError, AttributeError):
        import hardware as _hw
        try:
            return "P" if _hw.get_handbrake_state() else "N"
        except:
            return "P"


def get_hardware_temp():
    try:
        nv.nvmlInit()
        handle = nv.nvmlDeviceGetHandleByIndex(0)
        temp = nv.nvmlDeviceGetTemperature(handle, nv.NVML_TEMPERATURE_GPU)
        nv.nvmlShutdown()
        if temp is not None:
            return temp
    except:
        pass
    try:
        temps = psutil.sensors_temperatures()
        if temps:
            temp = int(temps[next(iter(temps))][0].current)
            return temp
    except:
        pass
    return "-"


def prev_song():
    rq.get(f"{cfg.http_type}://127.0.0.1:{cfg.web_port}/api/media/prev")
    return "已切换上一首"


def next_song():
    rq.get(f"{cfg.http_type}://127.0.0.1:{cfg.web_port}/api/media/next")
    return "已切换下一首"


def take_photo():
    filename = cam.take_snapshot()
    if filename:
        return f"拍照成功"
    else:
        return "拍照失败，请检查摄像头是否开启"


def load_friends():
    try:
        if FRIENDS_FILE.exists():
            with open(FRIENDS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("friends", [])
        return []
    except Exception as e:
        print(f"加载车友列表失败: {e}")
        return []


def save_friends_list(friends):
    try:
        FRIENDS_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(FRIENDS_FILE, "w", encoding="utf-8") as f:
            json.dump({"friends": friends}, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"保存车友列表失败: {e}")
        return False


def load_my_vehicles():
    try:
        if not VEHICLES_FILE.exists():
            return []
    except Exception as e:
        print(f"检查车辆列表文件失败: {e}")
        return []
    try:
        text = VEHICLES_FILE.read_text(encoding="utf-8").strip()
    except Exception as e:
        print(f"读取车辆列表文件失败: {e}")
        return []
    if not text:
        save_my_vehicles([])
        return []
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        print(f"车辆列表文件不是合法 JSON，已重置为空列表：{e}")
        save_my_vehicles([])
        return []
    except Exception as e:
        print(f"加载车辆列表失败: {e}")
        return []
    if not isinstance(data, dict):
        print("车辆列表文件格式异常（根节点不是对象），已重置为空列表")
        save_my_vehicles([])
        return []
    vehicles = data.get("vehicles", [])
    if not isinstance(vehicles, list):
        print("车辆列表字段格式异常（不是数组），已重置为空列表")
        save_my_vehicles([])
        return []
    if not vehicles:
        return []
    result = []
    need_save = False
    for v in vehicles:
        if not isinstance(v, dict):
            need_save = True
            continue
        device_hash = str(v.get("hash", "")).strip().upper()
        if len(device_hash) != 4 or any(c not in "0123456789ABCDEF" for c in device_hash):
            need_save = True
            continue
        item = {"type": v.get("type"), "brand": v.get("brand"), "source": v.get("source", "unknown"),
                "hash": device_hash}
        if item not in result:
            result.append(item)
    if need_save:
        save_my_vehicles(result)
    return result

# open_source_project_address:https://github.com/MewCo-AI/mewco_ai_lunaxy_ugv

def save_my_vehicles(vehicles):
    try:
        VEHICLES_FILE.parent.mkdir(parents=True, exist_ok=True)
        safe_list = []
        if isinstance(vehicles, list):
            for v in vehicles:
                if not isinstance(v, dict):
                    continue
                device_hash = str(v.get("hash", "")).strip().upper()
                if len(device_hash) != 4 or any(c not in "0123456789ABCDEF" for c in device_hash):
                    continue
                item = {"type": v.get("type"), "brand": v.get("brand"), "source": v.get("source", "unknown"),
                        "hash": device_hash}
                if item not in safe_list:
                    safe_list.append(item)
        with open(VEHICLES_FILE, "w", encoding="utf-8") as f:
            json.dump({"vehicles": safe_list}, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"保存车辆列表失败: {e}")
        return False


def gen_qr_code(url):
    logo_path = Path("data/image/logo.png")
    try:
        qr = QRCode(version=10, error_correction=2, box_size=10, border=2)
        qr.add_data(url)
        qr.make(fit=True)
        qr_img = qr.make_image(fill_color="#1e293b", back_color="#ffffff").convert('RGB')
        try:
            logo = Image.open(logo_path)
            qr_width, qr_height = qr_img.size
            logo_size = qr_width // 4
            logo = logo.resize((logo_size, logo_size), Image.LANCZOS)
            if logo.mode == 'RGBA':
                logo = logo.convert('RGB')
            pos = ((qr_width - logo_size) // 2, (qr_height - logo_size) // 2)
            qr_img.paste(logo, pos)
        except Exception as e:
            print(f"加载Logo失败: {e}")
        buffer = io.BytesIO()
        qr_img.save(buffer, format='PNG')
        base64_str = base64.b64encode(buffer.getvalue()).decode('utf-8')
        return f"data:image/png;base64,{base64_str}"
    except Exception as e:
        print(f"生成二维码失败: {e}")
        return None


def sanitize_filename(name):
    if not name:
        return ""
    name = str(name).replace('\\', '/').split('/')[-1]
    name = name.replace('\x00', '')
    name = ''.join(c for c in name if c.isprintable())
    return name.strip()


def format_size(size_bytes):
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('119.29.29.29', 1))
        ip = s.getsockname()[0]
    except:
        ip = '127.0.0.1'
    return ip


def get_disk_usage():
    disk_usage = psutil.disk_usage('.')
    total_gb = disk_usage.total / (1024 ** 3)
    used_gb = disk_usage.used / (1024 ** 3)
    free_gb = disk_usage.free / (1024 ** 3)
    percent = disk_usage.percent
    return {'total': round(total_gb, 1), 'used': round(used_gb, 1), 'free': round(free_gb, 1),
            'percent': round(percent, 1), 'display': f"{round(used_gb, 1)}GB / {round(total_gb, 1)}GB"}


def get_system_info_payload():
    mem = psutil.virtual_memory()
    used_mem = round(mem.used / (1024 ** 3), 1)
    total_mem = round(mem.total / (1024 ** 3), 1)
    sn_hex = uuid.uuid1().hex[-6:].upper()
    return {'memory': f"{used_mem}GB / {total_mem}GB", 'memory_used': used_mem, 'memory_total': total_mem,
            'memory_percent': round(mem.percent, 1), 'sn': sn_hex}


def wifi_scan():
    try:
        wfbt.iface.scan()
        time.sleep(2)
        results = wfbt.iface.scan_results()
        unique = wfbt.deduplicate_and_process_networks(results)
        stats = wfbt.calculate_wifi_stats(unique.values())
        networks_list = sorted(unique.values(), key=lambda x: x['signal'], reverse=True)
        return {'total': len(unique), 'networks': networks_list, 'stats': stats}, 200
    except Exception as e:
        print(f"WLAN扫描错误: {e}")
        return {'error': str(e)}, 500


def _aggregate_brands(items, name_key, signal_key, count_key):
    brand_count = {}
    brand_details = {}
    brand_best_signal = {}
    total = 0
    for item in items:
        name = item.get(name_key, '')
        signal = item.get(signal_key, -110)
        brand = wfbt.identify_vehicle_brand(name)
        if brand:
            brand_count[brand] = brand_count.get(brand, 0) + 1
            total += 1
            if brand not in brand_best_signal or signal > brand_best_signal[brand]:
                brand_best_signal[brand] = signal
            if brand not in brand_details:
                brand_details[brand] = {'wifi': 0, 'bt': 0, 'best_signal': signal, 'distance': None}
            brand_details[brand][count_key] = brand_count[brand]
            brand_details[brand]['best_signal'] = brand_best_signal[brand]
            brand_details[brand]['distance'] = wfbt.signal_to_distance(brand_best_signal[brand])
    return total, brand_count, brand_details


def club_scan_wifi():
    try:
        wfbt.iface.scan()
        time.sleep(3)
        results = wfbt.iface.scan_results()
        unique = wfbt.deduplicate_and_process_networks(results)
        total, brand_count, brand_details = _aggregate_brands(unique.values(), 'ssid', 'signal', 'wifi')
        return {'status': 'success', 'total': total, 'brands': brand_count, 'brand_details': brand_details,
                'all_networks': list(unique.values())[:100]}, 200
    except Exception as e:
        print(f"Wi-Fi扫描识别失败: {e}")
        return {'status': 'error', 'error': str(e), 'total': 0, 'brands': {}, 'brand_details': {}}, 500


def club_scan_bluetooth():
    try:
        result = run_async(wfbt.scan_bluetooth_devices(timeout=5))
        total, brand_count, brand_details = _aggregate_brands(result.get('devices', []), 'name', 'rssi', 'bt')
        return {'status': 'success', 'total': total, 'brands': brand_count, 'brand_details': brand_details,
                'all_devices': result.get('devices', [])[:100]}, 200
    except Exception as e:
        print(f"蓝牙扫描识别失败: {e}")
        return {'status': 'error', 'error': str(e), 'total': 0, 'brands': {}, 'brand_details': {}}, 500


def my_vehicle_list():
    vehicles = load_my_vehicles()
    cleaned = []
    for v in vehicles:
        device_hash = str(v.get('hash', '')).upper()
        if len(device_hash) != 4:
            continue
        cleaned.append(
            {'type': v.get('type'), 'brand': v.get('brand'), 'source': v.get('source', 'unknown'), 'hash': device_hash})
    signal_map = {}
    try:
        wfbt.iface.scan()
        time.sleep(1)
        results = wfbt.iface.scan_results()
        unique = wfbt.deduplicate_and_process_networks(results)
        for full_mac, net in unique.items():
            device_hash = hash_mac_suffix(full_mac)
            if not device_hash:
                continue
            if device_hash not in signal_map or net['signal'] > signal_map[device_hash]['signal']:
                signal_map[device_hash] = {'signal': net['signal'], 'distance': net.get('distance')}
    except:
        pass
    try:
        bt_result = run_async(wfbt.scan_bluetooth_devices(timeout=2))
        for dev in bt_result.get('devices', []):
            device_hash = hash_mac_suffix(dev.get('mac', ''))
            if not device_hash:
                continue
            signal = dev['rssi']
            if device_hash not in signal_map or signal > signal_map[device_hash]['signal']:
                signal_map[device_hash] = {'signal': signal, 'distance': dev.get('distance')}
    except:
        pass
    result = []
    for v in cleaned:
        info = signal_map.get(v['hash'])
        result.append({'type': v['type'], 'brand': v['brand'], 'hash': v['hash'], 'source': v['source'],
                       'online': info is not None, 'distance': info['distance'] if info else None})
    return {'vehicles': result}


def my_vehicle_scan():
    vehicles = load_my_vehicles()
    exclude_hashes = set(str(v.get('hash', '')).upper() for v in vehicles if v.get('hash'))
    devices = wfbt.scan_vehicles_for_bind()
    result = []
    seen = set()
    for dev in devices:
        device_hash = hash_mac_suffix(dev.get('mac', ''))
        if not device_hash or device_hash in exclude_hashes or device_hash in seen:
            continue
        seen.add(device_hash)
        result.append({'type': dev.get('type'), 'brand': dev.get('brand'), 'source': dev.get('source', 'unknown'),
                       'hash': device_hash, 'distance': dev.get('distance')})
    result.sort(key=lambda x: (x['type'], x['brand']))
    return {'devices': result}


def my_vehicle_bind(type_, mac_hash, brand, source):
    mac_hash = str(mac_hash).strip().upper()
    if not type_ or not brand or not mac_hash:
        return {'success': False, 'message': '缺少必要参数'}
    if not valid_hash(mac_hash):
        return {'success': False, 'message': '无效的设备标识'}
    vehicles = load_my_vehicles()
    for v in vehicles:
        if str(v.get('hash', '')).upper() == mac_hash:
            return {'success': False, 'message': '该设备已绑定'}
    new_vehicle = {'type': type_, 'hash': mac_hash, 'brand': brand, 'source': source}
    vehicles.append(new_vehicle)
    if save_my_vehicles(vehicles):
        return {'success': True, 'vehicle': new_vehicle}
    return {'success': False, 'message': '保存失败'}


def my_vehicle_unbind(device_hash):
    device_hash = str(device_hash).strip().upper()
    if not valid_hash(device_hash):
        return {'success': False, 'message': '无效的设备标识'}
    vehicles = load_my_vehicles()
    new_list = [v for v in vehicles if str(v.get('hash', '')).upper() != device_hash]
    if len(new_list) == len(vehicles):
        return {'success': False, 'message': '设备不存在'}
    if save_my_vehicles(new_list):
        return {'success': True}
    return {'success': False, 'message': '保存失败'}


def phone_voice_send(text):
    def _speak():
        aud.gen_tts(text)
        aud.play_tts()

    text = (text or '').strip()[:200]
    if not text:
        return {"status": "error", "message": "消息不能为空"}, 400
    Thread(target=_speak).start()
    return {"status": "success", "message": "已发送到车辆"}, 200


local_ip = get_local_ip()


def get_link_info():
    url = f"{cfg.http_type}://{local_ip}:{cfg.web_port}"
    qr_code = gen_qr_code(url)
    return {'url': url, 'qr_code': qr_code, 'status': 'success'}


def get_maintenance_status():
    MAINTENANCE_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not MAINTENANCE_FILE.exists():
        today = datetime.now()
        MAINTENANCE_FILE.write_text(today.strftime("%Y-%m-%d"), encoding="utf-8")
        last_date = today
    else:
        try:
            s = MAINTENANCE_FILE.read_text(encoding="utf-8").strip()
            last_date = datetime.strptime(s, "%Y-%m-%d")
        except:
            last_date = datetime.now()
            MAINTENANCE_FILE.write_text(last_date.strftime("%Y-%m-%d"), encoding="utf-8")
    next_date = last_date + timedelta(days=180)
    days_left = (next_date - datetime.now()).days
    return {
        "last_date": last_date.strftime("%Y-%m-%d"),
        "next_date": next_date.strftime("%Y-%m-%d"),
        "days_left": days_left,
        "is_due": days_left <= 0,
    }


def reset_maintenance():
    MAINTENANCE_FILE.parent.mkdir(parents=True, exist_ok=True)
    today = datetime.now()
    MAINTENANCE_FILE.write_text(today.strftime("%Y-%m-%d"), encoding="utf-8")
    return get_maintenance_status()


def get_wallpaper_period(hour=None):
    if hour is None:
        hour = datetime.now().hour
    if 5 <= hour < 9:
        return "morning"
    if 9 <= hour < 17:
        return "daytime"
    if 17 <= hour < 20:
        return "evening"
    return "night"


def get_wallpaper_info():
    period = get_wallpaper_period()
    return {
        "period": period,
        "url": f"/api/wallpaper/{period}",
        "periods": list(WALLPAPER_PERIODS),
    }


CHAT_FOLDER = Path("data/db/friend_chat")
CHAT_FOLDER.mkdir(parents=True, exist_ok=True)
MAX_ROUNDS = 10


def get_chat_history(friend_name):
    file_path = CHAT_FOLDER / f"{friend_name}.json"
    if file_path.exists():
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
    return []


def save_chat_history(friend_name, messages):
    file_path = CHAT_FOLDER / f"{friend_name}.json"
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(messages, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"保存聊天记录失败: {e}")
        return False


def trim_history(messages):
    if len(messages) <= MAX_ROUNDS * 2:
        return messages
    trimmed = messages[-MAX_ROUNDS * 2:]
    return trimmed


def add_chat_message(friend_name, role, content):
    messages = get_chat_history(friend_name)
    messages.append({"role": role, "content": content, "timestamp": now_str()})
    messages = trim_history(messages)
    save_chat_history(friend_name, messages)
    return messages


def get_ai_reply(friend_name, user_message):
    messages = get_chat_history(friend_name)
    system_prompt = f"你是搭载于{friend_name}的智能车机助手，正在和{cfg.username}进行对话，回答尽量不超过100个字"
    openai_messages = [{"role": "system", "content": system_prompt}]
    for msg in messages:
        openai_messages.append({"role": msg["role"], "content": msg["content"]})
    openai_messages.append({"role": "user", "content": user_message})
    try:
        response = _call_llm(openai_messages)
        reply = response.choices[0].message.content
        return reply
    except Exception as e:
        print(f"AI回复失败: {e}")
        return f"抱歉，小月暂时无法回复，请稍后再试。错误: {str(e)[:50]}"


def clear_chat_history(friend_name):
    file_path = CHAT_FOLDER / f"{friend_name}.json"
    if file_path.exists():
        try:
            file_path.unlink()
            return True
        except:
            return False
    return True


Thread(target=system_status_loop).start()
Thread(target=_weather_cache_loop, daemon=True, name="weather_cache").start()
