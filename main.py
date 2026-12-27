import json
import logging
import pygame as pg
import agent as agt
import audio as aud
import camera as cam
import config as cfg
import drive as drv
import function as funct
import long_term_memory as ltm
import main_sub as msub
import shortcut as sc
from datetime import datetime
from functools import wraps
from pathlib import Path
from flask import Flask, render_template_string, jsonify, request, send_file, Response, send_from_directory, session, \
    redirect

logging.getLogger('werkzeug').setLevel(logging.ERROR)
app = Flask(__name__, static_folder='dist', static_url_path='/dist')
app.secret_key = "lunaxy_ugv_session_secret_key_mewco_2026"
RESTART_REQUIRED_FIELDS = {
    "web_port", "http_type",
    "drive_mode", "sensor_mode", "ugv_robot_port", "ugv_move_gear", "ugv_rotate_gear",
    "cam_num", "cam_switch", "rear_cam_num", "rear_cam_switch",
    "vision_radar_switch", "rear_vision_radar_switch", "yolo_model_path",
    "lidar_switch", "lidar_port", "gnss_switch", "gnss_port",
    "aeb_switch", "fcw_switch", "tsr_switch", "rear_aeb_switch", "rear_rcw_switch",
    "voice_switch", "mic_num", "qq_switch", "dingding_switch",
    "wifi_switch", "bt_switch", "net_num", "open_home_web_switch",
    "vrm_model_name", "vits_model_name", "music_path",
}


def get_device_password():
    config = cfg.load_config()
    return str(config.get("device_password", "mewco168"))


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('logged_in'):
            return redirect('/login')
        return f(*args, **kwargs)

    return decorated_function


@app.route('/login')
def login_page():
    if session.get('logged_in'):
        return redirect('/')
    return send_from_directory("dist", "web_login.html")


@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json(silent=True) or {}
    password = str(data.get('password', ''))
    if not password:
        return jsonify({'status': 'error', 'message': '请输入密码'}), 400
    if password == get_device_password():
        session.permanent = True
        session['logged_in'] = True
        aud.play_ui("unlock", 0.6)
        return jsonify({'status': 'success', 'message': '登录成功'})
    return jsonify({'status': 'error', 'message': '密码错误，请重试'}), 401


@app.route('/api/logout', methods=['POST', 'GET'])
def api_logout():
    session.pop('logged_in', None)
    aud.play_ui("lock", 0.6)
    return jsonify({'status': 'success', 'message': '已退出登录'})


@app.route('/')
@login_required
def index_page():
    return send_from_directory("dist", "web_home.html")


@app.route('/control')
@login_required
def control_page():
    with open("dist/web_control.html", 'r', encoding='utf-8') as f:
        html_control = f.read()
    return render_template_string(html_control, move_gear=msub.current_move_gear, rotate_gear=msub.current_rotate_gear)


@app.route('/dash_cam')
@login_required
def dash_cam_page():
    return send_from_directory("dist", "web_dash_cam.html")


@app.route('/phone')
@login_required
def phone_web():
    return send_from_directory("dist", "web_phone.html")


@app.route('/settings')
@login_required
def settings_page():
    return send_from_directory("dist", "web_settings.html")


@app.route('/assistant')
@login_required
def chat_web():
    return send_from_directory("dist", "web_chat.html")


@app.route('/club')
@login_required
def club_web():
    return send_from_directory("dist", "web_club.html")


@app.route('/my_vehicle')
@login_required
def my_vehicle_web():
    return send_from_directory("dist", "web_vehicle.html")


@app.route('/link')
@login_required
def link_web():
    return send_from_directory("dist", "web_link.html")


@app.route('/mobile')
@login_required
def mobile_web():
    return send_from_directory("dist", "web_mobile.html")


@app.route('/app_store')
@login_required
def app_store_page():
    return send_from_directory("dist", "web_app_store.html")


@app.route('/resource')
@login_required
def resource_page():
    return send_from_directory("dist", "web_resource.html")


@app.route('/asst_drive')
@login_required
def asst_drive_page():
    return send_from_directory("dist", "web_asst_drive.html")


@app.route('/vrm')
@login_required
def index_vrm():
    with open("dist/web_vrm.html", 'r', encoding='utf-8') as f:
        html_vrm = f.read()
    return render_template_string(html_vrm, model_name=cfg.vrm_model_name)


@app.route('/api/vehicle')
def api_vehicle_data():
    return jsonify(msub.get_vehicle_data())


@app.route('/api/control/command')
def control_command():
    command = request.args.get('command')
    gear = request.args.get('gear', type=int)
    result = msub.control_command(command, gear)
    aud.switch_gear_sound.play()
    if result.get("status") == "success":
        aud.play_ui("confirm" if command == "stop" else "tap", 0.4)
    else:
        aud.play_ui("error", 0.6)
    return jsonify(result)


@app.route('/api/control/set-gear')
def set_gear():
    gear_type = request.args.get('type')
    value = request.args.get('value', type=int)
    return jsonify(msub.set_gear(gear_type, value))


@app.route('/api/control/acc')
def control_acc():
    action = request.args.get('action')
    if action == 'on':
        result = drv.turn_on_acc()
        aud.play_ui("unlock", 0.55)
        return jsonify({"status": "success", "message": result})
    elif action == 'off':
        result = drv.turn_off_acc()
        aud.play_ui("lock", 0.55)
        return jsonify({"status": "success", "message": result})
    else:
        return jsonify({"status": "error", "message": "无效的ACC操作"})


@app.route('/api/control/horn')
def control_horn():
    aud.horn_sound.play()
    return jsonify({"status": "success", "message": "鸣笛成功"})


@app.route('/api/control/turn-signal')
def control_turn_signal():
    aud.turn_signal_sound.play()
    return jsonify({"status": "success", "message": "转向灯音效播放"})


@app.route('/api/playlist')
def api_playlist():
    return jsonify(msub.playlist)


@app.route('/api/media/play-pause', methods=['POST'])
def media_play_pause():
    data = request.get_json() or {}
    aud.play_ui("tap", 0.45)
    return jsonify(msub.media_play_pause(data.get("playing", True)))


@app.route('/api/media/next', methods=['GET', 'POST'])
def media_next():
    aud.play_ui("tap", 0.4)
    return jsonify(msub.media_next())


@app.route('/api/media/prev', methods=['GET', 'POST'])
def media_prev():
    aud.play_ui("tap", 0.4)
    return jsonify(msub.media_prev())


@app.route('/api/media/play-index', methods=['POST'])
def media_play_index():
    data = request.get_json() or {}
    aud.play_ui("tap", 0.4)
    return jsonify(msub.media_play_index(data.get("index", 0)))


@app.route('/api/media/loop-mode', methods=['GET', 'POST'])
def media_loop_mode():
    if request.method == 'POST':
        data = request.get_json() or {}
        return jsonify(msub.set_loop_mode(data.get('mode', 0)))
    return jsonify(msub.get_loop_mode())


@app.route('/api/update-media', methods=['POST'])
def update_media():
    data = request.get_json() or {}
    return jsonify(msub.update_media(data))


@app.route('/api/music/<path:filename>')
def api_music_file(filename):
    music_file = aud.MUSIC_FOLDER / filename
    if music_file.exists():
        return send_file(music_file, mimetype='audio/mpeg')
    return {"error": "File not found"}, 404


@app.route('/api/album-art/<path:filename>')
def api_album_art(filename):
    image_path = aud.MUSIC_FOLDER / filename
    if image_path.exists():
        return send_file(image_path, mimetype='image/png')
    return "", 404


@app.route('/api/weather')
def api_weather_data():
    return jsonify(funct.get_weather_from_wttr())


@app.route('/api/apps')
def get_apps():
    return jsonify(msub.get_installed_apps())


@app.route('/api/radar')
def api_radar_data():
    return jsonify(cam.get_display_radar_data())


@app.route('/api/system-status')
def api_system_status():
    return jsonify(msub.get_system_status_payload())


@app.route('/api/storage')
def api_storage_status():
    return jsonify(funct.get_disk_usage())


@app.route('/api/system-info')
def api_system_info():
    return jsonify(funct.get_system_info_payload())


@app.route('/api/settings')
def api_get_settings():
    return jsonify(cfg.load_config())


@app.route('/api/settings/save', methods=['POST'])
def api_save_settings():
    data = request.get_json()
    if not data:
        return jsonify({'status': 'error', 'message': '没有收到配置数据'})
    old = cfg.load_config()
    restart_fields = [
        key for key in RESTART_REQUIRED_FIELDS
        if key in data and str(old.get(key, '')) != str(data.get(key, ''))
    ]
    if cfg.save_config_from_api(data):
        cfg.reload_config()
        funct.info("SETTINGS", f"配置已保存，需重启项: {restart_fields or '无'}")
        aud.play_ui("confirm", 0.55)
        return jsonify({
            'status': 'success',
            'message': '配置已保存',
            'restart_required': bool(restart_fields),
            'restart_fields': restart_fields,
        })
    funct.error("SETTINGS", "配置保存失败")
    return jsonify({'status': 'error', 'message': '保存配置文件失败'})


@app.route('/api/settings/reset', methods=['POST'])
def api_reset_settings():
    try:
        if cfg.save_config(cfg.DEFAULT_CONFIG.copy()):
            cfg.reload_config()
            funct.info("SETTINGS", "配置已恢复出厂默认值")
            return jsonify({'status': 'success', 'message': '已恢复出厂设置，请重启车机生效'})
        return jsonify({'status': 'error', 'message': '恢复出厂设置失败'})
    except Exception as e:
        funct.error("SETTINGS", f"恢复出厂设置失败: {e}")
        return jsonify({'status': 'error', 'message': f'恢复出厂设置失败: {e}'})


@app.route('/dash_cam_feed')
def dash_cam_feed():
    return Response(cam.generate_dash_cam_feed(), mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route('/api/snapshot', methods=['POST'])
def api_snapshot():
    filename = cam.take_snapshot()
    if filename:
        return jsonify({"status": "success", "filename": filename})
    return jsonify({"status": "error", "message": "拍照失败"})


@app.route('/api/snapshots')
def api_snapshots():
    return jsonify(msub.get_snapshots())


@app.route('/api/snapshots/<filename>')
def get_snapshot(filename):
    filepath = cam.SNAPSHOT_FOLDER / filename
    if filepath.exists():
        return send_file(filepath, mimetype='image/jpeg')
    return {"error": "File not found"}, 404


@app.route('/api/snapshots/<filename>', methods=['DELETE'])
def delete_snapshot(filename):
    msub.delete_snapshot(filename)
    return jsonify({"status": "success"})


@app.route("/phone_stream")
def audio_stream():
    return Response(aud.wav_header_and_data(), mimetype="audio/wav")


@app.route('/api/phone/chat/messages', methods=['GET'])
def phone_chat_get_messages():
    return jsonify(msub.phone_chat_get_messages())


@app.route('/api/phone/chat/send', methods=['POST'])
def phone_chat_send_message():
    data = request.get_json() or {}
    result, code = msub.phone_chat_send_message(data.get('name', ''), data.get('message', ''))
    return jsonify(result), code


@app.route('/api/phone/voice/send', methods=['POST'])
def phone_voice_send():
    data = request.get_json() or {}
    result, code = funct.phone_voice_send(data.get('message', ''))
    return jsonify(result), code


@app.route('/api/app_store/list')
def api_app_store_list():
    return jsonify(msub.get_app_store_list_payload())


@app.route('/api/app_store/install', methods=['POST'])
def api_app_store_install():
    data = request.get_json() or {}
    ok, msg = msub.install_app(data.get('id'))
    return jsonify({"success": ok, "message": msg})


@app.route('/api/app_store/uninstall', methods=['POST'])
def api_app_store_uninstall():
    data = request.get_json() or {}
    ok, msg = msub.uninstall_app(data.get('id'))
    return jsonify({"success": ok, "message": msg})


@app.route('/api/resource/info')
def api_resource_info():
    return jsonify(msub.get_resource_info())


@app.route('/api/resource/image/<kind>')
def api_resource_image(kind):
    mapping = {'user_avatar': Path("data/image/ch/user_head.png"), 'asst_avatar': Path("data/image/ch/asst_head.png"),
               'wallpaper': Path("data/image/wallpaper/daytime.jpg"), 'vrm_bg': Path("dist/assets/image/bg.jpg")}
    path = mapping.get(kind)
    if path and path.exists():
        ext = path.suffix.lower()
        mime = 'image/png' if ext == '.png' else 'image/jpeg'
        return send_file(path, mimetype=mime)
    return "", 404


@app.route('/api/resource/album_art/<path:filename>')
def api_resource_album_art(filename):
    safe = funct.sanitize_filename(filename)
    if not safe:
        return "", 404
    target = Path(cfg.music_path) / safe
    if target.exists() and target.suffix.lower() in msub.ALLOWED_IMAGE_EXT:
        ext = target.suffix.lower()
        mime = 'image/png' if ext == '.png' else ('image/gif' if ext == '.gif' else 'image/jpeg')
        return send_file(target, mimetype=mime)
    return "", 404


@app.route('/api/resource/upload', methods=['POST'])
def api_resource_upload():
    resource_type = request.form.get('type', '').strip()
    file = request.files.get('file')
    custom_name = request.form.get('filename', '').strip()
    result, code = msub.resource_upload(resource_type, file, custom_name)
    return jsonify(result), code


@app.route('/api/resource/delete', methods=['POST'])
def api_resource_delete():
    data = request.get_json() or {}
    result, code = msub.resource_delete(data.get('type', '').strip(), data.get('name', ''))
    return jsonify(result), code


@app.route('/api/resource/lyrics/read')
def api_resource_lyrics_read():
    result, code = msub.resource_lyrics_read(request.args.get('name', ''))
    return jsonify(result), code


@app.route('/api/resource/lyrics/save', methods=['POST'])
def api_resource_lyrics_save():
    data = request.get_json() or {}
    result, code = msub.resource_lyrics_save(data.get('name', ''), data.get('content', ''))
    return jsonify(result), code


@app.route('/api/resource/set-vrm-model', methods=['POST'])
def api_set_vrm_model():
    data = request.get_json() or {}
    result, code = msub.set_vrm_model(data.get('name', ''))
    return jsonify(result), code


@app.route('/api/static/<path:filename>')
def api_static_file(filename):
    static_folder = Path("data/image")
    file_path = static_folder / filename
    if file_path.exists():
        if filename.endswith('.mp4'):
            return send_file(file_path, mimetype='video/mp4')
        elif filename.endswith('.png') or filename.endswith('.jpg') or filename.endswith('.jpeg'):
            return send_file(file_path, mimetype='image/jpeg')
    return {"error": "File not found"}, 404


@app.route('/data/cache/<path:filename>')
def api_cache_file(filename):
    cache_folder = Path("data/cache")
    file_path = cache_folder / filename
    if file_path.exists():
        return send_file(file_path, mimetype='audio/mpeg')
    return {"error": "File not found"}, 404


# open_source_project_address:https://github.com/MewCo-AI/mewco_ai_lunaxy_ugv
@app.route('/api/icon/<filename>')
def api_icon_file(filename):
    icon_folder = Path("data/image/icon")
    file_path = icon_folder / filename
    if file_path.exists():
        return send_file(file_path, mimetype='image/png')
    return {"error": "File not found"}, 404


@app.route('/api/wifi/scan')
def wifi_scan():
    data, code = funct.wifi_scan()
    return jsonify(data), code


@app.route('/api/bluetooth/status')
def api_bluetooth_status():
    return jsonify(msub.bluetooth_status())


@app.route('/api/bluetooth/scan')
def api_bluetooth_scan():
    data, code = msub.bluetooth_scan()
    return jsonify(data), code


@app.route('/api/club/scan-wifi')
def api_club_scan_wifi():
    data, code = funct.club_scan_wifi()
    return jsonify(data), code


@app.route('/api/club/scan-bluetooth')
def api_club_scan_bluetooth():
    data, code = funct.club_scan_bluetooth()
    return jsonify(data), code


@app.route('/api/club/friends', methods=['GET'])
def api_get_friends():
    return jsonify({"friends": funct.load_friends()})


@app.route('/api/club/friends', methods=['POST'])
def api_save_friends():
    data = request.get_json()
    friends = data.get('friends', [])
    if funct.save_friends_list(friends):
        return jsonify({"success": True, "message": "保存成功"})
    return jsonify({"success": False, "message": "保存失败"}), 500


@app.route('/api/my-vehicle/list')
def api_my_vehicle_list():
    return jsonify(funct.my_vehicle_list())


@app.route('/api/my-vehicle/scan')
def api_my_vehicle_scan():
    return jsonify(funct.my_vehicle_scan())


@app.route('/api/my-vehicle/bind', methods=['POST'])
def api_my_vehicle_bind():
    data = request.get_json() or {}
    return jsonify(
        funct.my_vehicle_bind(data.get('type'), data.get('hash'), data.get('brand'), data.get('source', 'unknown')))


@app.route('/api/my-vehicle/unbind/<device_hash>', methods=['DELETE'])
def api_my_vehicle_unbind(device_hash):
    return jsonify(funct.my_vehicle_unbind(device_hash))


@app.route('/api/chat/friend/<friend_name>/send', methods=['POST'])
def api_send_friend_chat(friend_name):
    data = request.get_json()
    user_message = data.get('message', '').strip()
    if not user_message:
        return jsonify({"error": "消息不能为空"}), 400
    funct.add_chat_message(friend_name, "user", user_message)
    ai_reply = funct.get_ai_reply(friend_name, user_message)
    funct.add_chat_message(friend_name, "assistant", ai_reply)
    return jsonify(
        {"user_message": user_message, "ai_reply": ai_reply, "messages": funct.get_chat_history(friend_name)})


@app.route('/api/chat/friend/<friend_name>/delete', methods=['DELETE'])
def api_delete_friend_chat(friend_name):
    if funct.clear_chat_history(friend_name):
        return jsonify({"success": True, "message": f"{friend_name}的聊天记录已删除"})
    return jsonify({"success": False, "message": "删除失败"}), 500


@app.route('/api/chat/friend/<friend_name>/init', methods=['POST'])
def api_init_friend_chat(friend_name):
    messages = funct.get_chat_history(friend_name)
    if not messages:
        welcome = f"你好！我是{friend_name}的车机助手，很高兴认识你！"
        funct.add_chat_message(friend_name, "assistant", welcome)
        messages = funct.get_chat_history(friend_name)
    return jsonify({"messages": messages, "friend": friend_name})


@app.post('/api/chat')
def chat_api():
    user_input = request.get_json()
    msg = user_input.get('message', '')

    def generate():
        full = []
        for chunk in agt.chat_preprocess_stream(msg, source='web'):
            full.append(chunk)
            yield chunk
        aud.gen_tts(''.join(full))

    return Response(generate(), content_type='text/plain; charset=utf-8',
                    headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})


@app.route('/api/chat/history', methods=['GET'])
def api_chat_history():
    return jsonify({"history": agt.read_history(), "status": "success"})


@app.route('/api/chat/clear-memory', methods=['POST'])
def api_chat_clear_memory():
    return jsonify(agt.clear_memory())


@app.route('/api/chat/clear-history', methods=['POST'])
def api_chat_clear_history():
    return jsonify(agt.clear_history())


@app.route('/api/voice/ui-status')
def api_voice_ui_status():
    return jsonify(msub.get_voice_ui_state())


@app.route('/api/link-info')
def api_link_info():
    return jsonify(funct.get_link_info())


@app.route('/api/asst_drive/lidar')
def api_asst_drive_lidar():
    return jsonify(drv.get_lidar_data())


@app.route('/api/asst_drive/vision')
def api_asst_drive_vision():
    return jsonify(cam.get_display_radar_data())


@app.route('/api/asst_drive/gnss')
def api_asst_drive_gnss():
    return jsonify(drv.get_gnss_data())


@app.route('/assets/vrm_model/<path:filename>')
def serve_vrm_model(filename):
    return send_from_directory('dist/assets/vrm_model', filename)


@app.route('/assets/vrm_core/<path:filename>')
def serve_vrm_core(filename):
    return send_from_directory('dist/assets/vrm_core', filename)


@app.route('/assets/image/<path:filename>')
def serve_image(filename):
    return send_from_directory('dist/assets/image', filename)


@app.route('/is_audio_playing')
def is_audio_playing():
    is_playing = pg.mixer.music.get_busy() if pg.mixer.get_init() else False
    return jsonify({'is_playing': is_playing})


@app.route('/panorama')
@login_required
def panorama_page():
    return send_from_directory("dist", "web_panorama.html")


@app.route('/sentinel')
@login_required
def sentinel_page():
    return send_from_directory("dist", "web_sentinel.html")


@app.route('/shortcuts')
@login_required
def shortcuts_page():
    return send_from_directory("dist", "web_shortcuts.html")


@app.route('/api/shortcuts')
def api_shortcuts():
    return jsonify(sc.get_payload())


@app.route('/api/shortcuts/save', methods=['POST'])
def api_shortcuts_save():
    data = request.get_json(silent=True) or {}
    ok, message = sc.save_data(data)
    if ok:
        aud.play_ui("confirm", 0.6)
        return jsonify({"status": "success", "message": message})
    aud.play_ui("error", 0.6)
    return jsonify({"status": "error", "message": message}), 400


@app.route('/api/shortcuts/run', methods=['POST'])
def api_shortcuts_run():
    data = request.get_json(silent=True) or {}
    result = sc.run_shortcut(data.get('name', ''))
    if result.get("status") != "success":
        aud.play_ui("error", 0.6)
    return jsonify(result)


@app.route('/api/shortcuts/stop', methods=['POST'])
def api_shortcuts_stop():
    stopped = sc.stop_run()
    return jsonify({"status": "success" if stopped else "error",
                    "message": "正在停止" if stopped else "当前没有执行中的指令"})


@app.route('/api/shortcuts/status')
def api_shortcuts_status():
    return jsonify(sc.get_status())


@app.route('/api/lyrics/<path:filename>')
def api_lyrics(filename):
    return jsonify(msub.get_lyrics(filename))


@app.route('/api/ui/sound/<name>')
def api_ui_sound(name):
    aud.play_ui(name, 0.6)
    return jsonify({"status": "success"})


@app.route('/api/control/handbrake')
def control_handbrake():
    action = request.args.get('action')
    aud.switch_gear_sound.play()
    if action == 'pull':
        aud.play_ui("lock", 0.5)
        return jsonify(msub.handbrake_pull())
    elif action == 'release':
        aud.play_ui("unlock", 0.5)
        return jsonify(msub.handbrake_release())
    return jsonify({"status": "error", "message": "无效操作"})


@app.route('/api/handbrake')
def api_handbrake():
    return jsonify(msub.get_handbrake_state())


@app.route('/dash_cam_rear_feed')
def dash_cam_rear_feed():
    return Response(cam.generate_dash_cam_feed(rear=True), mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route('/api/snapshot/rear', methods=['POST'])
def api_snapshot_rear():
    filename = cam.take_snapshot(rear=True)
    if filename:
        return jsonify({"status": "success", "filename": filename})
    return jsonify({"status": "error", "message": "拍照失败"})


@app.route('/api/sentinel/status')
def api_sentinel_status():
    return jsonify({"enabled": cam.sentinel_state["enabled"]})


@app.route('/api/sentinel/toggle', methods=['POST'])
def api_sentinel_toggle():
    data = request.get_json() or {}
    enable = bool(data.get("enabled", False))
    cam.sentinel_state["enabled"] = enable
    cfg_data = cfg.load_config()
    cfg_data["sentinel_switch"] = "on" if enable else "off"
    cfg.save_config(cfg_data)
    aud.play_ui("switch", 0.55)
    aud.play_voice("哨兵模式已开启" if enable else "哨兵模式已关闭")
    return jsonify({"status": "success", "enabled": enable})


@app.route('/api/sentinel/snapshots')
def api_sentinel_snapshots():
    return jsonify(cam.list_sentinel_snapshots())


@app.route('/api/sentinel/snapshot/<filename>')
def api_sentinel_snapshot_file(filename):
    safe = Path(filename).name
    filepath = cam.SENTINEL_FOLDER / safe
    if filepath.exists():
        return send_file(filepath, mimetype='image/jpeg')
    return {"error": "File not found"}, 404


@app.route('/api/sentinel/snapshot/<filename>', methods=['DELETE'])
def api_sentinel_delete(filename):
    ok = cam.delete_sentinel_snapshot(filename)
    return jsonify({"status": "success" if ok else "error"})


@app.route('/api/apps/check-lock')
def api_apps_check_lock():
    gear = msub.vehicle_data.get("gear", "P")
    return jsonify({"gear": gear, "locked": gear != "P"})


@app.route('/log')
@login_required
def log_page():
    return send_from_directory("dist", "web_log.html")


@app.route('/api/logs')
def api_logs():
    since_id = request.args.get('since_id', 0, type=int)
    return jsonify(funct.get_logs(since_id))


@app.route('/api/logs/export')
def api_logs_export():
    text = funct.export_text()
    fname = f"debug_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    return Response(text, mimetype='text/plain',
                    headers={'Content-Disposition': f'attachment; filename="{fname}"'})


@app.route('/api/logs/clear', methods=['POST'])
def api_logs_clear():
    funct.clear()
    funct.info("LOG", "日志已清空")
    return jsonify({'status': 'success'})


@app.route('/api/memory/work/export')
def api_memory_work_export():
    data = agt.get_work_memory()
    return Response(
        json.dumps(data, ensure_ascii=False, indent=2),
        mimetype='application/json',
        headers={'Content-Disposition': 'attachment; filename="work_memory.json"'}
    )


@app.route('/api/memory/work/import', methods=['POST'])
def api_memory_work_import():
    try:
        data = request.get_json(force=True, silent=True)
        if not isinstance(data, list):
            return jsonify({'status': 'error', 'message': '格式错误，应为 JSON 数组'}), 400
        result = agt.set_work_memory(data)
        if result.get('status') == 'success':
            funct.info("MEMORY", f"工作记忆已导入，共 {result.get('count', 0)} 条")
            return jsonify(result)
        return jsonify(result), 500
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'导入失败: {e}'}), 500


@app.route('/api/memory/long/get')
def api_memory_long_get():
    try:
        return jsonify({'status': 'success', 'content': ltm.read_memory()})
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'读取失败: {e}'}), 500


@app.route('/api/memory/long/save', methods=['POST'])
def api_memory_long_save():
    try:
        data = request.get_json(silent=True) or {}
        content = data.get('content', '')
        if not isinstance(content, str):
            return jsonify({'status': 'error', 'message': '内容格式错误'}), 400
        ltm.write_memory(content)
        funct.info("MEMORY", "长期记忆已保存")
        return jsonify({'status': 'success', 'message': '长期记忆已保存'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'保存失败: {e}'}), 500


@app.route('/api/memory/long/export')
def api_memory_long_export():
    content = ltm.read_memory()
    return Response(
        content,
        mimetype='text/markdown',
        headers={'Content-Disposition': 'attachment; filename="long_term_memory.md"'}
    )


@app.route('/api/memory/long/import', methods=['POST'])
def api_memory_long_import():
    try:
        data = request.get_json(silent=True) or {}
        content = data.get('content', '')
        if not content:
            content = request.data.decode('utf-8') if request.data else ''
        if not content:
            return jsonify({'status': 'error', 'message': '内容为空'}), 400
        ltm.write_memory(content)
        funct.info("MEMORY", "长期记忆已导入")
        return jsonify({'status': 'success', 'message': '长期记忆已导入'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'导入失败: {e}'}), 500


@app.route('/api/voiceprint/list')
def api_voiceprint_list():
    import asr as vp
    try:
        return jsonify({"status": "success", "items": vp.list_voiceprints()})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/voiceprint/enroll', methods=['POST'])
def api_voiceprint_enroll():
    import asr as vp
    import numpy as np
    name = (request.form.get('name') or '').strip()
    file = request.files.get('audio')
    if not name or not file:
        return jsonify({"status": "error", "message": "缺少参数"}), 400
    raw = file.read()
    if not raw:
        return jsonify({"status": "error", "message": "音频为空"}), 400
    try:
        samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    except Exception as e:
        return jsonify({"status": "error", "message": f"音频解析失败: {e}"}), 400
    if samples.size < 16000:
        return jsonify({"status": "error", "message": "音频过短，请至少录制 1 秒"}), 400
    result = vp.enroll(name, samples)
    return jsonify(result)


@app.route('/api/voiceprint/delete', methods=['POST'])
def api_voiceprint_delete():
    import asr as vp
    data = request.get_json(silent=True) or {}
    name = (data.get('name') or '').strip()
    if not name:
        return jsonify({"status": "error", "message": "缺少名字"}), 400
    ok = vp.delete_voiceprint(name)
    return jsonify({"status": "success" if ok else "error",
                    "message": "已删除" if ok else "未找到"})


@app.route('/api/wallpaper/time')
def api_wallpaper_time():
    info = funct.get_wallpaper_info()
    return jsonify(info)


@app.route('/api/wallpaper/<period>')
def api_wallpaper_file(period):
    if period not in funct.WALLPAPER_PERIODS:
        return "", 404
    path = funct.WALLPAPER_DIR / f"{period}.jpg"
    if path.exists():
        return send_file(path, mimetype='image/jpeg')
    return "", 404


@app.route('/api/maintenance/status')
def api_maintenance_status():
    return jsonify(funct.get_maintenance_status())


@app.route('/api/maintenance/reset', methods=['POST'])
def api_maintenance_reset():
    return jsonify(funct.reset_maintenance())


@app.route('/api/chat/interrupt', methods=['POST'])
def api_chat_interrupt():
    try:
        if pg.mixer.get_init() and pg.mixer.music.get_busy():
            pg.mixer.music.stop()
            pg.mixer.music.unload()
        return jsonify({"status": "success", "message": "已打断"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/control/sos', methods=['POST'])
def api_control_sos():
    try:
        import messaging
        location = "未知"
        gnss = drv.get_gnss_data()
        pos = gnss.get("position", {}) or {}
        lat = pos.get("latitude")
        lon = pos.get("longitude")
        if lat is not None and lon is not None:
            location = f"经度 {lon}, 纬度 {lat}"
        result = messaging.push("🆘 SOS 紧急呼叫", f"用户触发紧急呼叫！当前位置：{location}")
        aud.play_voice("已发送紧急呼叫，请保持通讯")
        return jsonify({"status": "success", "message": "已发送紧急呼叫", "detail": result})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


print(f"欢迎使用弦月UGV，车载大屏访问地址: {cfg.http_type}://{funct.local_ip}:{cfg.web_port}")
if cfg.http_type == "http":
    app.run(host='0.0.0.0', port=cfg.web_port)
else:
    app.run(host='0.0.0.0', port=cfg.web_port, ssl_context=("data/ssl/localhost+2.pem", "data/ssl/localhost+2-key.pem"))
