import math
import time
import cv2
import numpy as np
import audio as aud
import config as cfg
from datetime import datetime
from pathlib import Path
from threading import Thread, Lock

radar_data = {"targets": [], "counts": {}}
rear_radar_data = {"targets": [], "counts": {}}
auto_drive_data = {"has_person": False, "max_height_ratio": 0.0, "has_traffic_light": False, "has_stop_sign": False,
                   "person_position": "center"}
rear_auto_drive_data = {"has_person": False, "max_height_ratio": 0.0, "has_vehicle": False, "person_position": "center"}
current_frame = None
current_rear_frame = None
SNAPSHOT_FOLDER = Path("data/snapshots/photo")
SENTINEL_FOLDER = Path("data/snapshots/sentinel")
AEB_FOLDER = Path("data/snapshots/aeb")
SENTINEL_FOLDER.mkdir(parents=True, exist_ok=True)
AEB_FOLDER.mkdir(parents=True, exist_ok=True)
TARGET_CLASSES = {0, 1, 2, 3, 5, 6, 7, 9, 11}
YOLO_CONF = 0.25
CLASS_EMOJIS = {0: "🚶", 1: "🚲", 2: "🚗", 3: "🏍️", 5: "🚌", 6: "🚆", 7: "🚛", 9: "🚦", 11: "🛑"}
CLASS_NAMES = {0: "行人", 1: "自行车", 2: "汽车", 3: "摩托车", 5: "公交", 6: "火车", 7: "卡车", 9: "红绿灯",
               11: "停车标志"}
cap = None
rear_cap = None
if cfg.vision_radar_switch == "on" or cfg.cam_switch == "on":
    try:
        cap = cv2.VideoCapture(cfg.cam_num)
    except Exception as e:
        print(f"前置摄像头初始化失败: {e}")
if cfg.rear_cam_switch == "on" or cfg.rear_vision_radar_switch == "on":
    try:
        rear_cap = cv2.VideoCapture(cfg.rear_cam_num)
    except Exception as e:
        print(f"后置摄像头初始化失败: {e}")
sentinel_state = {"enabled": cfg.sentinel_switch == "on", "last_capture_time": 0, "lock": Lock()}


def _process_single_detection(boxes, boxes_xyxy, filtered_classes, frame, allowed_classes):
    new_targets = []
    total_counts = {0: 0, 1: 0, 2: 0, 3: 0, 5: 0, 6: 0, 7: 0, 9: 0, 11: 0}
    has_person = False
    has_vehicle = False
    max_height_ratio = 0.0
    has_traffic_light = False
    has_stop_sign = False
    person_positions = []
    if len(filtered_classes) == 0:
        return new_targets, total_counts, has_person, has_vehicle, max_height_ratio, has_traffic_light, has_stop_sign, "center"
    frame_h, frame_w = frame.shape[:2]
    center_x_screen = frame_w / 2
    center_y_screen = frame_h / 2
    left_boundary = frame_w / 3
    right_boundary = 2 * frame_w / 3
    for i, box in enumerate(boxes):
        cls_id = int(filtered_classes[i])
        if cls_id not in allowed_classes:
            continue
        obj_x = box[0]
        obj_y = box[1]
        rel_x = (obj_x - center_x_screen) / (frame_w / 2)
        rel_y = (obj_y - center_y_screen) / (frame_h / 2)
        dist_px = math.sqrt((obj_x - center_x_screen) ** 2 + (obj_y - center_y_screen) ** 2)
        radius = min(1.0, (dist_px / (frame_w / 2)) * 1.2)
        angle_rad = math.atan2(rel_y, rel_x)
        angle_deg = math.degrees(angle_rad)
        height_ratio = 0.1
        if boxes_xyxy is not None and i < len(boxes_xyxy):
            x1, y1, x2, y2 = boxes_xyxy[i]
            target_height = y2 - y1
            height_ratio = max(0.1, min(1.0, target_height / frame_h))
        if cls_id == 0:
            has_person = True
            if obj_x < left_boundary:
                person_positions.append("left")
            elif obj_x > right_boundary:
                person_positions.append("right")
            else:
                person_positions.append("center")
        if cls_id in (2, 3, 5, 7):
            has_vehicle = True
        if cls_id == 9:
            has_traffic_light = True
        if cls_id == 11:
            has_stop_sign = True
        if height_ratio > max_height_ratio:
            max_height_ratio = height_ratio
        target_info = {
            "name": CLASS_NAMES[cls_id], "cls_id": cls_id, "dist": float(radius), "angle": float(angle_deg),
            "emoji": CLASS_EMOJIS.get(cls_id, "❓"), "height_ratio": float(height_ratio)}
        new_targets.append(target_info)
        total_counts[cls_id] = total_counts.get(cls_id, 0) + 1
    person_position = "center"
    if person_positions:
        if "left" in person_positions:
            person_position = "left"
        elif "right" in person_positions:
            person_position = "right"
    return new_targets, total_counts, has_person, has_vehicle, max_height_ratio, has_traffic_light, has_stop_sign, person_position


def _dets_to_detection_data(dets):
    boxes = []
    boxes_xyxy = []
    filtered_classes = []
    for det in dets:
        cls_id = int(det["class"])
        if cls_id not in TARGET_CLASSES:
            continue
        x1, y1, x2, y2 = det["box"]
        boxes.append([(x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1])
        boxes_xyxy.append([x1, y1, x2, y2])
        filtered_classes.append(cls_id)
    return boxes, boxes_xyxy, filtered_classes


def process_detection_results(frame, dets):
    boxes, boxes_xyxy, filtered_classes = _dets_to_detection_data(dets)
    new_targets, total_counts, has_person, has_vehicle, max_height_ratio, has_traffic_light, has_stop_sign, person_position = \
        _process_single_detection(boxes, boxes_xyxy, filtered_classes, frame, TARGET_CLASSES)
    return new_targets, total_counts, has_person, max_height_ratio, has_traffic_light, has_stop_sign, person_position


def process_rear_detection_results(frame, dets):
    boxes, boxes_xyxy, filtered_classes = _dets_to_detection_data(dets)
    new_targets, total_counts, has_person, has_vehicle, max_height_ratio, has_traffic_light, has_stop_sign, person_position = \
        _process_single_detection(boxes, boxes_xyxy, filtered_classes, frame, TARGET_CLASSES)
    return new_targets, total_counts, has_person, has_vehicle, max_height_ratio, person_position


def _cam_capture_loop(cap_ref, set_frame):
    if cap_ref is None:
        return
    while True:
        ret, frame = cap_ref.read()
        if ret:
            set_frame(frame.copy())
        else:
            time.sleep(0.05)


def dash_cam_capture_loop():
    def _set(frame):
        global current_frame
        current_frame = frame
    _cam_capture_loop(cap, _set)


def rear_dash_cam_capture_loop():
    def _set(frame):
        global current_rear_frame
        current_rear_frame = frame
    _cam_capture_loop(rear_cap, _set)


def generate_dash_cam_feed(rear=False):
    while True:
        if rear:
            frame = current_rear_frame.copy() if current_rear_frame is not None else None
        else:
            frame = current_frame.copy() if current_frame is not None else None
        if frame is not None:
            ret, jpg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
            if ret:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + jpg.tobytes() + b'\r\n')
        else:
            blank = np.zeros((480, 640, 3), dtype=np.uint8)
            ret, jpg = cv2.imencode('.jpg', blank)
            if ret:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + jpg.tobytes() + b'\r\n')
        time.sleep(0.05)


# open_source_project_address:https://github.com/MewCo-AI/mewco_ai_lunaxy_ugv

def _save_snapshot(frame, folder, prefix, with_thumb=False):
    folder.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{prefix}_{timestamp}.jpg"
    cv2.imwrite(str(folder / filename), frame)
    if with_thumb:
        thumb_frame = cv2.resize(frame, (200, 150))
        cv2.imwrite(str(folder / f"thumb_{filename}"), thumb_frame)
    return filename


def take_snapshot(rear=False):
    source = current_rear_frame if rear else current_frame
    if source is None:
        return None
    prefix = "rear" if rear else "front"
    return _save_snapshot(source.copy(), SNAPSHOT_FOLDER, prefix, with_thumb=True)


def take_sentinel_snapshot(frame):
    return _save_snapshot(frame, SENTINEL_FOLDER, "sentinel")


def take_aeb_snapshot():
    if current_frame is None:
        return None
    return _save_snapshot(current_frame.copy(), AEB_FOLDER, "aeb")


def _yolo_predict(decoder, frame):
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    return decoder.predict(rgb, conf=YOLO_CONF)


def yolo_loop():
    from yolo26_kit import from_ort
    global radar_data, auto_drive_data
    decoder = from_ort(cfg.yolo_model_path)
    while True:
        if cap is None:
            time.sleep(1)
            continue
        ret, frame = cap.read()
        if not ret:
            print("无法读取摄像头帧，尝试重连...")
            time.sleep(1)
            continue
        dets = _yolo_predict(decoder, frame)
        new_targets, total_counts, has_person, max_height_ratio, has_traffic_light, has_stop_sign, person_position = \
            process_detection_results(frame, dets)
        radar_data["targets"] = new_targets
        radar_data["counts"] = total_counts
        auto_drive_data = {"has_person": has_person, "max_height_ratio": max_height_ratio,
                           "has_traffic_light": has_traffic_light, "has_stop_sign": has_stop_sign,
                           "person_position": person_position}
        _check_sentinel(frame, auto_drive_data)
        time.sleep(1)


def rear_yolo_loop():
    from yolo26_kit import from_ort
    global rear_radar_data, rear_auto_drive_data
    decoder = from_ort(cfg.yolo_model_path)
    while True:
        if rear_cap is None:
            time.sleep(1)
            continue
        ret, frame = rear_cap.read()
        if not ret:
            time.sleep(1)
            continue
        dets = _yolo_predict(decoder, frame)
        new_targets, total_counts, has_person, has_vehicle, max_height_ratio, person_position = \
            process_rear_detection_results(frame, dets)
        rear_radar_data["targets"] = new_targets
        rear_radar_data["counts"] = total_counts
        rear_auto_drive_data = {
            "has_person": has_person,
            "has_vehicle": has_vehicle,
            "max_height_ratio": max_height_ratio,
            "person_position": person_position,
        }
        time.sleep(1)


def _check_sentinel(frame, ad_data):
    import main_sub as _msub
    global sentinel_state
    try:
        live_cfg = cfg.load_config()
        live_interval = float(live_cfg.get("sentinel_interval", cfg.sentinel_interval))
        live_min_ratio = float(live_cfg.get("sentinel_min_height_ratio", cfg.sentinel_min_height_ratio))
        live_enabled = str(live_cfg.get("sentinel_switch", cfg.sentinel_switch)) == "on"
    except:
        live_interval = float(cfg.sentinel_interval)
        live_min_ratio = float(cfg.sentinel_min_height_ratio)
        live_enabled = cfg.sentinel_switch == "on"
    if not live_enabled:
        sentinel_state["enabled"] = False
        return
    sentinel_state["enabled"] = True
    try:
        gear = _msub.vehicle_data.get("gear", "P")
    except:
        gear = "P"
    if gear != "P":
        return
    max_ratio = ad_data.get("max_height_ratio", 0.0)
    has_person = ad_data.get("has_person", False)
    has_vehicle = ad_data.get("has_vehicle", False)
    if not (has_person or has_vehicle):
        return
    if max_ratio < live_min_ratio:
        return
    now = time.time()
    with sentinel_state["lock"]:
        if now - sentinel_state["last_capture_time"] < live_interval:
            return
        sentinel_state["last_capture_time"] = now
        filename = take_sentinel_snapshot(frame)
        try:
            aud.sentinel_sound.play()
        except:
            pass
        try:
            import messaging
            tag = "行人" if has_person else "车辆"
            messaging.push("哨兵模式告警", f"P档驻车时检测到{tag}靠近，已自动拍照：{filename}")
        except Exception as e1:
            print(f"哨兵推送失败: {e1}")


def get_radar_data():
    return radar_data


def get_display_radar_data():
    front_on = cfg.vision_radar_switch == "on"
    rear_on = cfg.rear_vision_radar_switch == "on"
    dual = front_on and rear_on
    targets = []
    counts = {}
    if front_on:
        for t in radar_data.get("targets", []) or []:
            item = dict(t)
            if dual:
                a = math.radians(item.get("angle", 0) or 0)
                item["angle"] = -math.degrees(math.acos(max(-1.0, min(1.0, math.cos(a)))))
            targets.append(item)
        for k, v in (radar_data.get("counts", {}) or {}).items():
            counts[k] = counts.get(k, 0) + v
    if rear_on:
        for t in rear_radar_data.get("targets", []) or []:
            item = dict(t)
            if dual:
                a = math.radians(item.get("angle", 0) or 0)
                item["angle"] = math.degrees(math.acos(max(-1.0, min(1.0, math.cos(a)))))
            targets.append(item)
        for k, v in (rear_radar_data.get("counts", {}) or {}).items():
            counts[k] = counts.get(k, 0) + v
    return {"targets": targets, "counts": counts}


def get_auto_drive_data():
    return auto_drive_data


def get_rear_auto_drive_data():
    return rear_auto_drive_data


def list_sentinel_snapshots():
    items = []
    for f in sorted(SENTINEL_FOLDER.glob("sentinel_*.jpg"), reverse=True):
        items.append({
            "filename": f.name,
            "url": f"/api/sentinel/snapshot/{f.name}",
            "size": f.stat().st_size,
            "mtime": int(f.stat().st_mtime),
        })
    return {"snapshots": items}


def delete_sentinel_snapshot(filename):
    safe = Path(filename).name
    filepath = SENTINEL_FOLDER / safe
    if filepath.exists():
        filepath.unlink()
        return True
    return False


if cfg.cam_switch == "on":
    Thread(target=dash_cam_capture_loop, daemon=True).start()
if cfg.rear_cam_switch == "on":
    Thread(target=rear_dash_cam_capture_loop, daemon=True).start()
if cfg.vision_radar_switch == "on":
    Thread(target=yolo_loop, daemon=True).start()
if cfg.rear_vision_radar_switch == "on":
    Thread(target=rear_yolo_loop, daemon=True).start()
