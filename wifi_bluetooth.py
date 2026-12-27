import asyncio
import time
import pywifi
import config as cfg
from bleak import BleakScanner
from pymanuf import lookup

if cfg.wifi_switch == "on":
    wifi = pywifi.PyWiFi()
    ifaces = wifi.interfaces()
    try:
        iface = ifaces[cfg.net_num]
        iface.scan()
    except:
        print("无线网卡未插入")
bluetooth_cache_ttl = 5
CAR_BRAND_RULES = {
    "银河": "吉利-银河", "BUICK": "别克", "DIRECT-东风": "东风", "MBUX": "奔驰", "NIO ": "蔚来-NOMI",
    "DIRECT-Xiaomi": "小米-小爱同学", "DIRECT-BEIJING": "北京汽车", "元": "比亚迪-小迪", "DIRECT-BMW": "宝马",
    "DIRECT-宝骏": "宝骏", "DIRECT-新宝骏": "宝骏", "myCadillac": "凯迪拉克", "DIRECT-MBUX": "奔驰", "LOTUS": "路特斯",
    "AION": "埃安-北鼻", "Panamera": "保时捷", "BMW": "宝马", "WL-": "五菱-小菱", "ORA_": "欧拉-小欧",
    "WEY": "魏牌-小魏同学", "HAVAL": "哈弗", "Lynk&Co": "领克", "ZEEKR": "极氪-EVA", "Geely": "吉利", "GWM": "长城",
    "GEELY": "吉利", "吉利": "吉利", "BYD": "比亚迪-小迪", "海狮": "比亚迪-小迪", "腾势": "腾势", "Audi": "奥迪",
    "ONVO": "乐道-小乐", "AUDI": "奥迪", "Cadillac": "凯迪拉克", "CADILLAC": "凯迪拉克", "Benz": "奔驰", "VW": "大众",
    "PORSCHE": "保时捷", "Porsche": "保时捷", "TESLA": "特斯拉", "Tesla": "特斯拉", "DEEPAL": "深蓝",
    "LiAuto": "理想-理想同学", "XPED": "小鹏-小P", "TOYOTA": "丰田-小悦", "LEX": "丰田-小悦", "MiCar": "小米-小爱同学",
    "ChangAn": "长安-小安", "CHERY": "奇瑞-小奇", "TANK": "坦克", "WULING": "五菱-小菱", "五菱": "五菱-小菱",
    "AITO_": "问界-小艺", "AVATR": "阿维塔-小塔", "Leapmotor": "零跑-小零", "HONDA": "本田", "HOZON": "哪吒",
    "ARCFOX": "极狐-小狐狸", "NISSAN": "日产", "MAZDA": "马自达", "Hyundai": "现代", "VOLVO": "沃尔沃-小沃",
    "My Peugeot": "标致", "firefly": "萤火虫-Lumo"}
EBIKE_BRAND_RULES = {
    "AIMA": "爱玛", "ShanghaiT": "爱玛", "YD": "雅迪", "NIU": "小牛", "TL_": "台铃", "Q_BASH": "台铃", "LJ1": "绿佳",
    "XiaoDao": "小刀", "LuYuan": "绿源", "Ninebot": "九号", "ZEEHO": "极核", "HE": "国威", "LIMA": "立马"}


def mac_to_manuf(mac):
    try:
        result = lookup(mac)
        return result if result else "unknown"
    except:
        return "unknown"


def get_signal_percent(signal_dbm):
    if signal_dbm >= -25:
        return 100
    elif signal_dbm <= -95:
        return 0
    else:
        return int((signal_dbm - (-95)) / ((-25) - (-95)) * 100)


def signal_to_distance(signal_dbm):
    if signal_dbm is None:
        return None
    # -50dBm 对应 0米，-100dBm 对应 20米
    max_distance = 20.0  # 最大距离 20米
    min_signal = -100  # 最弱信号 -100dBm
    max_signal = -50  # 最强信号 -50dBm
    if signal_dbm <= min_signal:
        return max_distance
    elif signal_dbm >= max_signal:
        return 0.0
    else:
        ratio = (signal_dbm - min_signal) / (max_signal - min_signal)
        distance = max_distance * (1 - ratio)
        return round(distance, 1)


def deduplicate_and_process_networks(results):
    unique = {}
    for net in results:
        bssid = net.bssid.upper().rstrip(':')
        ssid = net.ssid.encode('raw_unicode_escape').decode('utf-8') if net.ssid else "隐藏网络"
        signal = net.signal
        akm = net.akm
        if akm and 0 in akm:
            akm_type = "open"
        else:
            akm_type = "secure"
        manuf = mac_to_manuf(bssid)
        if bssid not in unique or signal > unique[bssid]['signal']:
            unique[bssid] = {
                'ssid': ssid, 'bssid': bssid, 'signal': signal, 'signal_percent': get_signal_percent(signal),
                'distance': signal_to_distance(signal),
                'manuf': manuf, 'secure': akm_type, 'freq': net.freq / 1000}
    return unique


# open_source_project_address:https://github.com/MewCo-AI/mewco_ai_lunaxy_ugv
def calculate_wifi_stats(networks):
    count_24g = count_52g = count_58g = 0
    unsafety_count = 0
    cmcc_count = chinanet_count = cu_count = hitv_count = 0
    cmcc_max = chinanet_max = cu_max = hitv_max = -110
    for net in networks:
        ssid = net['ssid']
        signal = net['signal']
        freq_ghz = net['freq']
        if 2400 <= freq_ghz <= 2500:
            count_24g += 1
        elif 5150 <= freq_ghz <= 5350:
            count_52g += 1
        elif 5725 <= freq_ghz <= 5850:
            count_58g += 1
        if net['secure'] == 'open':
            unsafety_count += 1
        if "CMCC" in ssid or "移动" in ssid:
            cmcc_count += 1
            if signal > cmcc_max:
                cmcc_max = signal
        elif "ChinaNet" in ssid or "aWiFi" in ssid or "电信" in ssid:
            chinanet_count += 1
            if signal > chinanet_max:
                chinanet_max = signal
        elif ssid.startswith("CU") or "ChinaUnicom" in ssid or "联通" in ssid:
            cu_count += 1
            if signal > cu_max:
                cu_max = signal
        elif "HiTV" in ssid:
            hitv_count += 1
            if signal > hitv_max:
                hitv_max = signal
    return {'2.4G': count_24g, '5.2G': count_52g, '5.8G': count_58g, 'unsafe': unsafety_count, 'cmcc': cmcc_count,
            'chinanet': chinanet_count, 'cu': cu_count, 'hitv': hitv_count, 'cmcc_max_signal': cmcc_max,
            'chinanet_max_signal': chinanet_max, 'cu_max_signal': cu_max, 'hitv_max_signal': hitv_max}


async def scan_bluetooth_devices(timeout=5):
    if cfg.bt_switch == "on":
        try:
            devices = await BleakScanner.discover(timeout=timeout, return_adv=True)
            device_list = []
            for device, adv_data in devices.values():
                name = device.name if device.name else "匿名设备"
                mac = device.address
                manuf = mac_to_manuf(mac)
                rssi = adv_data.rssi if adv_data.rssi is not None else -110
                device_list.append(
                    {'name': name, 'mac': mac, 'rssi': rssi, 'signal_percent': get_signal_percent(rssi),
                     'distance': signal_to_distance(rssi),
                     'manuf': manuf})
            device_list.sort(key=lambda x: x['rssi'], reverse=True)
            best_signal = device_list[0] if device_list else None
            return {'count': len(device_list), 'best_signal': best_signal, 'devices': device_list}
        except Exception as e:
            print(f"蓝牙扫描错误: {e}")
            return {'count': 0, 'best_signal': None, 'devices': []}
    else:
        return {'count': 0, 'best_signal': None, 'devices': []}


def identify_vehicle_brand(name):
    if not name:
        return None
    if len(name) == 18 and name.startswith("S") and name.endswith("C"):
        return "特斯拉"
    for keyword, brand in CAR_BRAND_RULES.items():
        if keyword in name:
            return brand
    return None


def get_vehicle_info(name):
    if not name:
        return None, None
    for keyword, brand in CAR_BRAND_RULES.items():
        if keyword in name:
            return brand, "car"
    for keyword, brand in EBIKE_BRAND_RULES.items():
        if keyword in name:
            return brand, "ebike"
    return None, None


def scan_vehicles_for_bind():
    devices = []
    try:
        iface.scan()
        time.sleep(2)
        results = iface.scan_results()
        unique = deduplicate_and_process_networks(results)
        for net in unique.values():
            ssid = net.get('ssid', '')
            brand, vtype = get_vehicle_info(ssid)
            if brand:
                devices.append(
                    {'type': vtype, 'mac': net['bssid'], 'brand': brand, 'source': 'wifi', 'signal': net['signal'],
                     'distance': net.get('distance')})
    except Exception as e:
        print(f"WiFi扫描识别车辆失败: {e}")
    try:
        result = asyncio.run(scan_bluetooth_devices(timeout=3))
        for dev in result.get('devices', []):
            name = dev.get('name', '')
            brand, vtype = get_vehicle_info(name)
            if brand:
                devices.append(
                    {'type': vtype, 'mac': dev['mac'], 'brand': brand, 'source': 'bluetooth', 'signal': dev['rssi'],
                     'distance': dev.get('distance')})
    except Exception as e:
        print(f"蓝牙扫描识别车辆失败: {e}")
    unique = {}
    for d in devices:
        mac = d['mac']
        if mac not in unique or d['signal'] > unique[mac]['signal']:
            unique[mac] = d
    return list(unique.values())
