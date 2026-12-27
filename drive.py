import time
import threading
import audio as aud
import camera as cam
import config as cfg
import hardware as hw
from serial import Serial
from threading import Thread

acc_switch = False
LIDAR_BAUD = 460800
LIDAR_SECTOR_COUNT = 180
LIDAR_SECTOR_ANGLE = 360.0 / LIDAR_SECTOR_COUNT
LIDAR_POINT_STEP = 1.0
LIDAR_STALE_SECONDS = 1.5
LIDAR_MAX_RANGE_MM = 8000
lidar_data = {
    "connected": False, "sectors": [0] * LIDAR_SECTOR_COUNT, "timestamps": [0.0] * LIDAR_SECTOR_COUNT,
    "last_update": 0.0, "min_distance": 0, "max_range": LIDAR_MAX_RANGE_MM}
_lidar_lock = threading.Lock()


def _lidar_set_sector(angle_deg, distance_mm):
    if distance_mm <= 0:
        return
    angle_deg = angle_deg % 360.0
    sector = int(angle_deg / LIDAR_SECTOR_ANGLE) % LIDAR_SECTOR_COUNT
    now = time.time()
    with _lidar_lock:
        lidar_data["sectors"][sector] = distance_mm
        lidar_data["timestamps"][sector] = now
        lidar_data["last_update"] = now


def _lidar_cleanup_loop():
    while True:
        now = time.time()
        with _lidar_lock:
            for i in range(LIDAR_SECTOR_COUNT):
                ts = lidar_data["timestamps"][i]
                if ts > 0 and now - ts > LIDAR_STALE_SECONDS:
                    lidar_data["sectors"][i] = 0
                    lidar_data["timestamps"][i] = 0
        time.sleep(0.5)


def _lidar_read_loop():
    try:
        ser = Serial(cfg.lidar_port, LIDAR_BAUD, timeout=1)
    except Exception as e:
        print(f"激光雷达连接失败 (端口 {cfg.lidar_port})，详情：{e}")
        lidar_data["connected"] = False
        return
    lidar_data["connected"] = True
    print(f"激光雷达已连接: {cfg.lidar_port} @ {LIDAR_BAUD}")
    while True:
        try:
            b1 = ser.read(1)
            if not b1 or b1[0] != 0xA5:
                continue
            b2 = ser.read(1)
            if not b2 or b2[0] != 0x5A:
                continue
            b3 = ser.read(1)
            if not b3 or b3[0] != 0x6C:
                continue
            payload = ser.read(105)
            if len(payload) < 98:
                continue
            start_angle = (payload[2] * 256 + payload[3]) / 100.0
            for idx, x in enumerate(range(4, 98, 3)):
                if x + 1 >= len(payload):
                    break
                distance = payload[x] * 256 + payload[x + 1]
                if distance <= 0:
                    continue
                angle = (start_angle + idx * LIDAR_POINT_STEP) % 360.0
                _lidar_set_sector(angle, distance)
        except:
            pass
            time.sleep(1)


def get_lidar_data():
    now = time.time()
    with _lidar_lock:
        sectors = list(lidar_data["sectors"])
        valid = [d for d in sectors if d > 0]
        result = {
            "connected": lidar_data["connected"],
            "sectors": sectors,
            "last_update": lidar_data["last_update"],
            "age": (now - lidar_data["last_update"]) if lidar_data["last_update"] > 0 else None,
            "min_distance": min(valid) if valid else 0,
            "max_range": lidar_data["max_range"],
            "sector_count": LIDAR_SECTOR_COUNT,
            "sector_angle": LIDAR_SECTOR_ANGLE,
        }
    return result


def get_lidar_front_min_distance():
    if cfg.lidar_switch != "on":
        return None
    lidar = get_lidar_data()
    if not lidar.get("connected"):
        return None
    age = lidar.get("age")
    if age is None or age > 2.0:
        return None
    sectors = lidar.get("sectors", [])
    if len(sectors) != LIDAR_SECTOR_COUNT:
        return None
    front_indices = list(range(0, 23)) + list(range(157, 180))
    valid = [sectors[i] for i in front_indices if sectors[i] > 0]
    if not valid:
        return None
    return min(valid)


GNSS_BAUD = 9600
GNSS_READ_TIMEOUT = 1.0
GNSS_FALLBACK_PRINT = 2.0
GNSS_VERIFY_CHECKSUM = True
CONSTELLATION_NAMES = {"GP": "GPS", "GL": "GLONASS", "GA": "Galileo", "GB": "BeiDou", "GQ": "QZSS", "GN": "GNSS"}
gnss_data = {"satellites": [],
             "constellations": {},
             "total_satellites": 0,
             "used_satellites": 0,
             "position": {},
             "last_update": 0.0,
             "source": "disabled",
             "connected": False,
             "port": "",
             "error": ""}
_gnss_lock = threading.Lock()
_gnss_serial = None
_gnss_stop = False


def _gnss_checksum_ok(line):
    if not GNSS_VERIFY_CHECKSUM:
        return True
    if "*" not in line:
        return True
    body, _, cs = line[1:].partition("*")
    cs = cs.strip()
    if len(cs) < 2:
        return False
    try:
        expected = int(cs[:2], 16)
    except ValueError:
        return False
    calc = 0
    for ch in body:
        calc ^= ord(ch)
    return calc == expected


def _gnss_is_gga(line):
    body = line[1:].split("*", 1)[0]
    return len(body) >= 5 and body[2:5] == "GGA"


def _nmea_decimal(coord, direction, deg_len):
    if not coord or not direction:
        return None
    try:
        deg = float(coord[:deg_len])
        minutes = float(coord[deg_len:])
    except:
        return None
    val = deg + minutes / 60.0
    if direction in ("S", "W"):
        val = -val
    return round(val, 8)


def _parse_gsv(parts, bucket):
    fields = parts[4:]
    for i in range(0, len(fields), 4):
        if i + 3 >= len(fields):
            break
        prn_s = fields[i]
        if not prn_s:
            continue
        try:
            prn = int(prn_s)
        except:
            continue
        try:
            elev = int(fields[i + 1]) if fields[i + 1] else 0
        except:
            elev = 0
        try:
            az = int(fields[i + 2]) if fields[i + 2] else 0
        except:
            az = 0
        try:
            snr = int(fields[i + 3]) if fields[i + 3] else 0
        except:
            snr = 0
        bucket[prn] = {"prn": prn, "elevation": elev, "azimuth": az, "snr": snr}


def _parse_nmea_lines(lines):
    sat_buckets = {}
    position = {"latitude": None, "longitude": None, "altitude": None,
                "geoid_sep": None, "fix_quality": 0, "hdop": None,
                "used_satellites": 0, "speed_kmh": 0.0, "speed_knots": 0.0,
                "course": 0.0, "utc_time": "", "date": "", "status": ""}
    for raw in lines:
        raw = raw.strip()
        if not raw or not raw.startswith("$"):
            continue
        body = raw[1:]
        if "*" in body:
            body = body.split("*", 1)[0]
        parts = body.split(",")
        if len(parts) < 2:
            continue
        tag = parts[0]
        if len(tag) < 5:
            continue
        talker = tag[0:2]
        kind = tag[2:5]
        try:
            if kind == "GSV":
                bucket = sat_buckets.setdefault(talker, {})
                _parse_gsv(parts, bucket)
            elif kind == "GGA":
                utc = parts[1] if len(parts) > 1 else ""
                if utc and len(utc) >= 6:
                    position["utc_time"] = f"{utc[0:2]}:{utc[2:4]}:{utc[4:6]}"
                position["latitude"] = _nmea_decimal(
                    parts[2] if len(parts) > 2 else "",
                    parts[3] if len(parts) > 3 else "", 2)
                position["longitude"] = _nmea_decimal(
                    parts[4] if len(parts) > 4 else "",
                    parts[5] if len(parts) > 5 else "", 3)
                position["fix_quality"] = int(parts[6]) if len(parts) > 6 and parts[6] else 0
                position["used_satellites"] = int(parts[7]) if len(parts) > 7 and parts[7] else 0
                position["hdop"] = float(parts[8]) if len(parts) > 8 and parts[8] else 0.0
                position["altitude"] = float(parts[9]) if len(parts) > 9 and parts[9] else 0.0
                position["geoid_sep"] = float(parts[11]) if len(parts) > 11 and parts[11] else 0.0
            elif kind == "RMC":
                if len(parts) > 2:
                    position["status"] = "有效" if parts[2] == "A" else "无效"
                if len(parts) > 7 and parts[7]:
                    try:
                        position["speed_knots"] = float(parts[7])
                    except:
                        pass
                if len(parts) > 8 and parts[8]:
                    try:
                        position["course"] = float(parts[8])
                    except:
                        pass
                if len(parts) > 9 and parts[9] and len(parts[9]) >= 6:
                    d = parts[9]
                    position["date"] = f"20{d[4:6]}-{d[2:4]}-{d[0:2]}"
            elif kind == "VTG":
                if len(parts) > 7 and parts[7]:
                    try:
                        position["speed_kmh"] = float(parts[7])
                    except:
                        pass
                if len(parts) > 1 and parts[1]:
                    try:
                        position["course"] = float(parts[1])
                    except:
                        pass
        except:
            continue
    sats = []
    counts = {}
    for talker, bucket in sat_buckets.items():
        name = CONSTELLATION_NAMES.get(talker, talker)
        counts[name] = len(bucket)
        for prn, info in bucket.items():
            sats.append({
                "constellation": name,
                "talker": talker,
                "prn": info["prn"],
                "elevation": info["elevation"],
                "azimuth": info["azimuth"],
                "snr": info["snr"],
            })
    sats.sort(key=lambda s: (s["constellation"], s["prn"]))
    return sats, counts, position

# open_source_project_address:https://github.com/MewCo-AI/mewco_ai_lunaxy_ugv

def _gnss_update_shared(sats, counts, position):
    with _gnss_lock:
        gnss_data["satellites"] = sats
        gnss_data["constellations"] = counts
        gnss_data["total_satellites"] = len(sats)
        gnss_data["used_satellites"] = position.get("used_satellites", 0)
        gnss_data["position"] = position
        gnss_data["last_update"] = time.time()
        gnss_data["connected"] = True
        gnss_data["error"] = ""


def _gnss_read_loop():
    global _gnss_serial, _gnss_stop
    port = cfg.gnss_port
    while not _gnss_stop:
        try:
            _gnss_serial = Serial(port, GNSS_BAUD, timeout=GNSS_READ_TIMEOUT)
            with _gnss_lock:
                gnss_data["source"] = "real"
                gnss_data["port"] = port
                gnss_data["connected"] = True
                gnss_data["error"] = ""
            print(f"GNSS串口已打开: {port}")
        except Exception as e:
            with _gnss_lock:
                gnss_data["source"] = "error"
                gnss_data["port"] = port
                gnss_data["connected"] = False
                gnss_data["error"] = str(e)
                gnss_data["satellites"] = []
                gnss_data["constellations"] = {}
                gnss_data["total_satellites"] = 0
                gnss_data["used_satellites"] = 0
                gnss_data["position"] = {}
            print(f"GNSS 串口打开失败 ({port})：{e}，5 秒后重试")
            time.sleep(5)
            continue
        buf = []
        last_rx = time.time()
        last_parse = time.time()
        while not _gnss_stop:
            try:
                raw = _gnss_serial.readline()
            except Exception as e:
                print(f"GNSS 串口读取异常: {e}")
                break
            if not raw:
                if time.time() - last_rx > 10.0:
                    with _gnss_lock:
                        gnss_data["connected"] = False
                    break
                continue
            last_rx = time.time()
            try:
                line = raw.decode("ascii", errors="ignore").strip()
            except:
                continue
            if not line or not line.startswith("$"):
                continue
            if not _gnss_checksum_ok(line):
                continue
            buf.append(line)
            if _gnss_is_gga(line):
                try:
                    sats, counts, position = _parse_nmea_lines(buf)
                    _gnss_update_shared(sats, counts, position)
                except Exception as e:
                    print(f"GNSS 解析错误: {e}")
                buf = []
                last_parse = time.time()
            elif buf and (time.time() - last_parse) > GNSS_FALLBACK_PRINT:
                try:
                    sats, counts, position = _parse_nmea_lines(buf)
                    _gnss_update_shared(sats, counts, position)
                except Exception as e:
                    print(f"GNSS 解析错误: {e}")
                buf = []
                last_parse = time.time()
        try:
            if _gnss_serial:
                _gnss_serial.close()
        except:
            pass
        _gnss_serial = None
        with _gnss_lock:
            gnss_data["connected"] = False
        if not _gnss_stop:
            print("GNSS 串口断开，3 秒后重连")
            time.sleep(3)


def get_gnss_data():
    with _gnss_lock:
        return {
            "satellites": list(gnss_data["satellites"]),
            "constellations": dict(gnss_data["constellations"]),
            "total_satellites": gnss_data["total_satellites"],
            "used_satellites": gnss_data["used_satellites"],
            "position": dict(gnss_data["position"]),
            "last_update": gnss_data["last_update"],
            "source": gnss_data["source"],
            "connected": gnss_data["connected"],
            "port": gnss_data["port"],
            "error": gnss_data["error"],
        }


def _check_trigger(vision_ratio, lidar_min, vision_threshold, lidar_threshold):
    vision_trigger = vision_ratio > vision_threshold
    lidar_trigger = (lidar_min is not None) and (lidar_min < lidar_threshold)
    return vision_trigger or lidar_trigger


def aeb_system():
    while True:
        auto_drive_data2 = cam.get_auto_drive_data()
        ugv_data = hw.get_ugv_robot_state()
        speed_str = ugv_data.get('speed_x', '0 km/h')
        current_speed = float(speed_str.split()[0])
        vision_ratio = auto_drive_data2["max_height_ratio"]
        lidar_min = get_lidar_front_min_distance()
        if _check_trigger(vision_ratio, lidar_min, cfg.aeb_threshold_vision_radar, cfg.aeb_threshold_lidar) and current_speed > 0:
            hw.emergency_stop_ugv()
            print(
                f"AEB系统触发，车辆已停止 (视觉阈值: {cfg.aeb_threshold_vision_radar} 当前视觉高度比: {vision_ratio:.2f}; 激光阈值: {cfg.aeb_threshold_lidar}mm, 当前激光前方最小距离: {lidar_min}mm)")
            aud.aeb_sound.play()
            turn_off_acc()
            try:
                snap_name = None
                if getattr(cfg, 'aeb_snapshot_switch', 'off') == "on":
                    snap_name = cam.take_aeb_snapshot()
                try:
                    import messaging
                    content = (f"车辆已紧急制动。视觉比 {vision_ratio:.2f}，"
                               f"激光前方最近距离 {lidar_min if lidar_min is not None else '--'} mm。")
                    if snap_name:
                        content += f"\n截图：data/snapshots/aeb/{snap_name}"
                    messaging.push("AEB 紧急制动", content)
                except Exception as _ne:
                    print(f"AEB 推送失败: {_ne}")
            except Exception as _e:
                print(f"AEB 截图失败: {_e}")
            time.sleep(1)
            aud.play_drive_voice("aeb")
        time.sleep(0.5)


def acc_system():
    global acc_switch
    last_command = None
    last_command_time = 0
    while True:
        if acc_switch:
            auto_drive_data2 = cam.get_auto_drive_data()
            vision_ratio = auto_drive_data2["max_height_ratio"]
            lidar_min = get_lidar_front_min_distance()
            vision_safe = vision_ratio <= cfg.acc_threshold_vision_radar
            lidar_safe = (lidar_min is None) or (lidar_min >= cfg.acc_threshold_lidar)
            if vision_safe and lidar_safe:
                if auto_drive_data2["has_person"] is True:
                    person_pos = auto_drive_data2.get("person_position", "center")
                    if person_pos == "left":
                        current_command = "turn_left_ugv"
                    elif person_pos == "right":
                        current_command = "turn_right_ugv"
                    else:
                        current_command = "up_robot_ugv"
                else:
                    current_command = "up_robot_ugv"
            else:
                ugv_data = hw.get_ugv_robot_state()
                speed_str = ugv_data.get('speed_x', '0 km/h')
                current_speed = float(speed_str.split()[0])
                if current_speed > 0:
                    current_command = "emergency_stop_ugv"
                else:
                    current_command = None
            if current_command is not None:
                current_time = time.time()
                if (current_command != last_command or
                        current_time - last_command_time >= 3.0):
                    if current_command == "up_robot_ugv":
                        hw.up_robot_ugv(1)
                    elif current_command == "turn_left_ugv":
                        hw.turn_left_ugv(1)
                    elif current_command == "turn_right_ugv":
                        hw.turn_right_ugv(1)
                    elif current_command == "emergency_stop_ugv":
                        hw.emergency_stop_ugv()
                    last_command = current_command
                    last_command_time = current_time
        time.sleep(0.5)


def fcw_system():
    while True:
        auto_drive_data2 = cam.get_auto_drive_data()
        ugv_data = hw.get_ugv_robot_state()
        speed_str = ugv_data.get('speed_x', '0 km/h')
        current_speed = float(speed_str.split()[0])
        vision_ratio = auto_drive_data2["max_height_ratio"]
        lidar_min = get_lidar_front_min_distance()
        if _check_trigger(vision_ratio, lidar_min, cfg.fcw_threshold_vision_radar, cfg.fcw_threshold_lidar) and current_speed > 0:
            print(
                f"FCW系统触发 (视觉阈值: {cfg.fcw_threshold_vision_radar} 当前视觉高度比: {vision_ratio:.2f}; 激光阈值: {cfg.fcw_threshold_lidar}mm, 当前激光前方最小距离: {lidar_min}mm)")
            aud.fcw_sound.play()
            time.sleep(1)
            aud.play_drive_voice("fcw")
        time.sleep(0.5)


def tsr_system():
    while True:
        auto_drive_data2 = cam.get_auto_drive_data()
        if auto_drive_data2["has_stop_sign"] is True:
            print(f"TSR系统触发：停止标志")
            aud.play_drive_voice("stop_sign")
        if auto_drive_data2["has_traffic_light"] is True:
            print(f"TSR系统触发：交通信号灯")
            aud.play_drive_voice("traffic_light")
        time.sleep(2)


def turn_on_acc():
    global acc_switch
    if not acc_switch:
        acc_switch = True
        aud.play_drive_voice("acc_on")
        return "自适应巡航控制系统已开启"
    return "自适应巡航控制系统已经是开启状态"


def turn_off_acc():
    global acc_switch
    if acc_switch:
        acc_switch = False
        aud.play_drive_voice("acc_off")
        return "自适应巡航控制系统已关闭"
    return "自适应巡航控制系统已经是关闭状态"


def _rear_trigger_check(threshold):
    import main_sub as _msub
    gear = _msub.vehicle_data.get("gear", "P")
    if gear != "R":
        return None
    rear_data = cam.get_rear_auto_drive_data()
    vision_ratio = rear_data.get("max_height_ratio", 0.0)
    if vision_ratio > threshold:
        return vision_ratio
    return None


def rear_aeb_system():
    while True:
        try:
            vision_ratio = _rear_trigger_check(cfg.rear_aeb_threshold_vision_radar)
            if vision_ratio is not None:
                hw.emergency_stop_ugv()
                print(f"后向AEB触发：视觉高度比 {vision_ratio:.2f}")
                aud.aeb_sound.play()
                turn_off_acc()
                time.sleep(1)
                aud.play_drive_voice("aeb")
        except Exception as e:
            print(f"后向AEB异常: {e}")
        time.sleep(0.5)


def rear_rcw_system():
    while True:
        try:
            vision_ratio = _rear_trigger_check(cfg.rear_rcw_threshold_vision_radar)
            if vision_ratio is not None:
                print(f"后向碰撞预警触发：视觉高度比 {vision_ratio:.2f}")
                aud.fcw_sound.play()
                time.sleep(1)
                aud.play_drive_voice("rcw")
        except Exception as e:
            print(f"后向碰撞预警异常: {e}")
        time.sleep(0.5)


if cfg.rear_aeb_switch == "on":
    Thread(target=rear_aeb_system, daemon=True).start()
if cfg.rear_rcw_switch == "on":
    Thread(target=rear_rcw_system, daemon=True).start()
if cfg.aeb_switch == "on":
    Thread(target=aeb_system, daemon=True).start()
if cfg.fcw_switch == "on":
    Thread(target=fcw_system, daemon=True).start()
if cfg.tsr_switch == "on":
    Thread(target=tsr_system, daemon=True).start()
Thread(target=acc_system, daemon=True).start()
if cfg.lidar_switch == "on":
    Thread(target=_lidar_read_loop, daemon=True).start()
    Thread(target=_lidar_cleanup_loop, daemon=True).start()
if cfg.gnss_switch == "on":
    Thread(target=_gnss_read_loop, daemon=True).start()
else:
    with _gnss_lock:
        gnss_data["source"] = "disabled"
        gnss_data["connected"] = False
