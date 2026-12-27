import time
from serial import Serial

PORT = "COM5"
BAUD = 9600
TIMEOUT = 1.0
SHOW_RAW = False
FALLBACK_PRINT = 2.0
VERIFY_CHECKSUM = True
CONSTELLATION_NAMES = {"GP": "GPS", "GL": "GLONASS", "GA": "Galileo", "GB": "BeiDou", "GQ": "QZSS", "GN": "GNSS"}


def _checksum_ok(line: str) -> bool:
    if not VERIFY_CHECKSUM:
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


def _is_gga(line: str) -> bool:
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
    position = {
        "latitude": None, "longitude": None, "altitude": None,
        "geoid_sep": None, "fix_quality": 0, "hdop": None,
        "used_satellites": 0, "speed_kmh": 0.0, "speed_knots": 0.0,
        "course": 0.0, "utc_time": "", "date": "", "status": "",
    }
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


def print_report(sats, counts, position):
    ts = time.strftime("%H:%M:%S")
    print("=" * 66)
    print(f"[{ts}] GNSS 实时解析结果")
    status = position.get("status") or "--"
    print(f"  定位状态 : {status}   质量:{position.get('fix_quality', 0)}   "
          f"参与定位卫星:{position.get('used_satellites', 0)}   HDOP:{position.get('hdop')}")
    lat, lon = position.get("latitude"), position.get("longitude")
    if lat is not None and lon is not None:
        print(f"  纬度/经度: {lat:.8f}, {lon:.8f}")
    else:
        print("  纬度/经度: 尚未定位")
    print(f"  海拔高度 : {position.get('altitude')} m   "
          f"大地水准面差距: {position.get('geoid_sep')} m")
    print(f"  速度/航向: {position.get('speed_kmh')} km/h "
          f"({position.get('speed_knots')} kn)   航向 {position.get('course')}°")
    print(f"  UTC/日期 : {position.get('utc_time') or '--'}   "
          f"{position.get('date') or '--'}")
    total = len(sats)
    dist = ", ".join(f"{k}={v}" for k, v in counts.items()) if counts else "无"
    print(f"  可见卫星 : {total} 颗   ({dist})")
    by_const = {}
    for s in sats:
        by_const.setdefault(s["constellation"], []).append(s)
    for name, group in by_const.items():
        group.sort(key=lambda s: s["prn"])
        items = " ".join(
            f"#{s['prn']}(el{s['elevation']:>2}°,az{s['azimuth']:>3}°,snr{s['snr']:>2})"
            for s in group
        )
        print(f"    {name:<8}: {items}")
    print()


def main():
    print(f"正在打开串口 {PORT} @ {BAUD} ...")
    try:
        ser = Serial(PORT, BAUD, timeout=TIMEOUT)
    except Exception as e:
        print(f"打开 {PORT} 失败：{e}")
        return
    print("串口已打开，等待 NMEA 数据（按 Ctrl+C 退出）\n")
    buf = []
    last_print = time.time()
    last_rx = time.time()
    first_data = False
    try:
        while True:
            try:
                raw = ser.readline()
            except Exception as e:
                print(f"串口读取异常：{e}")
                break
            if not raw:
                if time.time() - last_rx > 5.0:
                    print(f"⚠ 已有 5 秒未收到数据，请检查接线 / 端口 / 波特率（当前 {BAUD}）")
                    last_rx = time.time()
                continue
            last_rx = time.time()
            line = raw.decode("ascii", errors="ignore").strip()
            if not line or not line.startswith("$"):
                continue
            if SHOW_RAW:
                print("RAW>", line)
            if not _checksum_ok(line):
                print(f"⚠ 校验和错误，已跳过：{line}")
                continue
            if not first_data:
                first_data = True
                print("✔ 已收到 NMEA 数据\n")
            buf.append(line)
            if _is_gga(line):
                sats, counts, position = _parse_nmea_lines(buf)
                print_report(sats, counts, position)
                buf = []
                last_print = time.time()
            elif buf and (time.time() - last_print) > FALLBACK_PRINT:
                sats, counts, position = _parse_nmea_lines(buf)
                print_report(sats, counts, position)
                buf = []
                last_print = time.time()
    except KeyboardInterrupt:
        print("\n已停止（Ctrl+C）")
    finally:
        try:
            ser.close()
            print("串口已关闭")
        except:
            pass


main()
