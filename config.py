import json
from pathlib import Path

model_path = "data/model"


def load_config():
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            config = json.load(f)
        for key, value in DEFAULT_CONFIG.items():
            if key not in config:
                config[key] = value
        return config
    except Exception as e:
        print(f"加载配置文件失败，已恢复默认配置: {e}")
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG.copy()


def save_config(config):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"保存配置文件失败: {e}")
        return False


def save_config_from_api(config_data):
    config = load_config()
    for key, value in DEFAULT_CONFIG.items():
        if key in config_data:
            if isinstance(value, int):
                try:
                    config[key] = int(config_data[key])
                except:
                    config[key] = value
            elif isinstance(value, float):
                try:
                    config[key] = float(config_data[key])
                except:
                    config[key] = value
            else:
                config[key] = config_data[key]
    return save_config(config)


# open_source_project_address:https://github.com/MewCo-AI/mewco_ai_lunaxy_ugv

def reload_config():
    global _config
    _config = load_config()
    for key in DEFAULT_CONFIG:
        globals()[key] = _config.get(key, DEFAULT_CONFIG[key])
    return _config


CONFIG_FILE = Path("data/db/config.json")
DEFAULT_CONFIG = {
    "wifi_switch": "off", "bt_switch": "off", "router_ip": "119.29.29.29", "drive_voice_switch": "on",
    "engine_sound_switch": "on", "reverse_beep_switch": "on", "welcome_sound_switch": "on",
    "ui_sound_switch": "on", "edge_speaker": "zh-CN-XiaoyiNeural", "edge_rate": "+0", "edge_pitch": "+10",
    "prefer_tts": "云端edge-tts", "vits_model_name": "vits-piper-zh_CN-xiao_ya-medium", "tts_input_mode": "声音克隆",
    "omnivoice_api": "http://192.168.31.254:9881", "omnivoice_design_text": "女，少年，极高音调",
    "ref_audio_path": "example.wav", "tts_prompt": "你好，我是小月，很高兴遇见你。有什么我可以帮助你的吗", "bdfy_rate": 5,
    "bdfy_lang": "中文", "local_ming3_tts_url": "http://192.168.31.254:9883",
    "free_design_text": "年轻二次元少女，声音温柔体贴", "custom_tts_url": "https://api.siliconflow.cn/v1",
    "custom_tts_model": "FunAudioLLM/CosyVoice2-0.5B", "custom_tts_voice": "FunAudioLLM/CosyVoice2-0.5B:anna",
    "custom_tts_key": "", "cam_num": 0, "cam_switch": "off", "vision_radar_switch": "off",
    "rear_cam_num": 1, "rear_cam_switch": "off", "rear_vision_radar_switch": "off", "rear_aeb_switch": "off",
    "rear_rcw_switch": "off", "rear_aeb_threshold_vision_radar": 0.9, "rear_rcw_threshold_vision_radar": 0.8,
    "sentinel_switch": "off", "sentinel_interval": 10, "sentinel_min_height_ratio": 0.99, "aeb_switch": "off",
    "aeb_threshold_vision_radar": 0.9, "acc_threshold_vision_radar": 0.75, "fcw_threshold_vision_radar": 0.8,
    "aeb_threshold_lidar": 1250, "acc_threshold_lidar": 2000, "fcw_threshold_lidar": 1750, "fcw_switch": "off",
    "tsr_switch": "off", "mic_num": 0, "net_num": 0, "sensor_mode": "simu", "ugv_robot_port": "COM11",
    "ugv_move_gear": 3, "ugv_rotate_gear": 3, "lidar_port": "COM4", "lidar_switch": "off",
    "gnss_port": "COM5", "gnss_switch": "off", "ha_api": "http://127.0.0.1:8123", "ha_key": "",
    "entity_id_lamp": "button.yeelink_cn_xxxxxxxxx_lamp4_toggle_a_2_1",
    "entity_id_fan": "button.dmaker_cn_xxxxxxxxx_p8_toggle_a_2_1",
    "entity_id_plug": "button.cuco_cn_xxxxxxxxxx_v3_toggle_a_2_1", "voice_switch": "off", "wake_word": "你好小月",
    "llm_base_url": "https://api.agnes-ai.cn/v1", "llm_api_key": "", "llm_model": "agnes-3.0-flash",
    "vlm_base_url": "https://api.agnes-ai.cn/v1", "vlm_api_key": "", "vlm_model": "agnes-3.0-flash",
    "memory_length": "较短", "long_term_memory_switch": "off", "intent_recog_mode": "规则匹配",
    "prompt": "你是小月，一个车载全能型助手，搭载于枫云智能研发的弦月小车Lunaxy UGV。回答要简洁亲近，不要超过150个字，不要使用emoji表情",
    "qq_switch": "off", "qq_app_id": "xxxxxxxxxx", "qq_app_secret": "", "dingding_switch": "off",
    "dingding_client_id": "dingxxxxxxxxxx", "dingding_client_secret": "", "username": "探索者", "asst_name": "小月",
    "drive_mode": "comfort", "open_home_web_switch": "off", "vrm_model_name": "小月.vrm", "weather_city": "杭州",
    "music_path": "data/music", "yolo_model_path": "data/model/YOLO/yolo26s.onnx", "long_term_memory_quality": "中",
    "voiceprint_switch": "off", "notify_switch": "off", "dingding_webhook_key": "", "feishu_webhook_key": "",
    "aeb_snapshot_switch": "off", "web_port": 6888, "http_type": "http", "device_password": "mewco168"}

_config = load_config()
wifi_switch = _config["wifi_switch"]
bt_switch = _config["bt_switch"]
router_ip = _config["router_ip"]
drive_voice_switch = _config["drive_voice_switch"]
engine_sound_switch = _config["engine_sound_switch"]
reverse_beep_switch = _config["reverse_beep_switch"]
welcome_sound_switch = _config["welcome_sound_switch"]
ui_sound_switch = _config["ui_sound_switch"]
edge_speaker = _config["edge_speaker"]
edge_rate = _config["edge_rate"]
edge_pitch = _config["edge_pitch"]
prefer_tts = _config["prefer_tts"]
vits_model_name = _config["vits_model_name"]
tts_input_mode = _config["tts_input_mode"]
omnivoice_api = _config["omnivoice_api"]
omnivoice_design_text = _config["omnivoice_design_text"]
ref_audio_path = _config["ref_audio_path"]
tts_prompt = _config["tts_prompt"]
bdfy_rate = _config["bdfy_rate"]
bdfy_lang = _config["bdfy_lang"]
local_ming3_tts_url = _config["local_ming3_tts_url"]
free_design_text = _config["free_design_text"]
custom_tts_url = _config["custom_tts_url"]
custom_tts_model = _config["custom_tts_model"]
custom_tts_voice = _config["custom_tts_voice"]
custom_tts_key = _config["custom_tts_key"]
cam_num = _config["cam_num"]
cam_switch = _config["cam_switch"]
vision_radar_switch = _config["vision_radar_switch"]
rear_cam_num = _config["rear_cam_num"]
rear_cam_switch = _config["rear_cam_switch"]
rear_vision_radar_switch = _config["rear_vision_radar_switch"]
rear_aeb_switch = _config["rear_aeb_switch"]
rear_rcw_switch = _config["rear_rcw_switch"]
rear_aeb_threshold_vision_radar = _config["rear_aeb_threshold_vision_radar"]
rear_rcw_threshold_vision_radar = _config["rear_rcw_threshold_vision_radar"]
sentinel_switch = _config["sentinel_switch"]
sentinel_interval = _config["sentinel_interval"]
sentinel_min_height_ratio = _config["sentinel_min_height_ratio"]
aeb_switch = _config["aeb_switch"]
aeb_threshold_vision_radar = _config["aeb_threshold_vision_radar"]
acc_threshold_vision_radar = _config["acc_threshold_vision_radar"]
fcw_threshold_vision_radar = _config["fcw_threshold_vision_radar"]
aeb_threshold_lidar = _config["aeb_threshold_lidar"]
acc_threshold_lidar = _config["acc_threshold_lidar"]
fcw_threshold_lidar = _config["fcw_threshold_lidar"]
fcw_switch = _config["fcw_switch"]
tsr_switch = _config["tsr_switch"]
mic_num = _config["mic_num"]
net_num = _config["net_num"]
sensor_mode = _config["sensor_mode"]
ugv_robot_port = _config["ugv_robot_port"]
ugv_move_gear = _config["ugv_move_gear"]
ugv_rotate_gear = _config["ugv_rotate_gear"]
lidar_port = _config["lidar_port"]
lidar_switch = _config["lidar_switch"]
gnss_port = _config["gnss_port"]
gnss_switch = _config["gnss_switch"]
ha_api = _config["ha_api"]
ha_key = _config["ha_key"]
entity_id_lamp = _config["entity_id_lamp"]
entity_id_fan = _config["entity_id_fan"]
entity_id_plug = _config["entity_id_plug"]
voice_switch = _config["voice_switch"]
wake_word = _config["wake_word"]
llm_base_url = _config["llm_base_url"]
llm_api_key = _config["llm_api_key"]
llm_model = _config["llm_model"]
vlm_base_url = _config["vlm_base_url"]
vlm_api_key = _config["vlm_api_key"]
vlm_model = _config["vlm_model"]
memory_length = _config["memory_length"]
long_term_memory_switch = _config["long_term_memory_switch"]
intent_recog_mode = _config["intent_recog_mode"]
prompt = _config["prompt"]
qq_switch = _config["qq_switch"]
qq_app_id = _config["qq_app_id"]
qq_app_secret = _config["qq_app_secret"]
dingding_switch = _config["dingding_switch"]
dingding_client_id = _config["dingding_client_id"]
dingding_client_secret = _config["dingding_client_secret"]
username = _config["username"]
asst_name = _config["asst_name"]
drive_mode = _config["drive_mode"]
open_home_web_switch = _config["open_home_web_switch"]
vrm_model_name = _config["vrm_model_name"]
weather_city = _config["weather_city"]
music_path = _config["music_path"]
yolo_model_path = _config["yolo_model_path"]
long_term_memory_quality = _config["long_term_memory_quality"]
voiceprint_switch = _config["voiceprint_switch"]
notify_switch = _config["notify_switch"]
dingding_webhook_key = _config["dingding_webhook_key"]
feishu_webhook_key = _config["feishu_webhook_key"]
aeb_snapshot_switch = _config["aeb_snapshot_switch"]
web_port = _config["web_port"]
http_type = _config["http_type"]
device_password = _config["device_password"]
