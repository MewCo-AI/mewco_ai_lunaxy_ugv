import asyncio
import glob
import json
import os
import re
import struct
import threading
import time
import edge_tts
import pyaudio
import pyttsx3
import sherpa_onnx
import pygame as pg
import requests as rq
import soundfile as sf
import config as cfg
import function as logs
from pathlib import Path
from threading import Thread
from mutagen.mp3 import MP3
from openai import OpenAI

_x3_engine = None
vits_target_dir = f"{cfg.model_path}/TTS"
vits_model_dir = f"{vits_target_dir}/{cfg.vits_model_name}"
vits_tts = None
try:
    vits_model_path = glob.glob(os.path.join(vits_model_dir, "*.onnx"))[0]
    vits_tokens_path = f"{vits_model_dir}/tokens.txt"
    vits_lexicon_path = f"{vits_model_dir}/lexicon.txt"
    vits_dict_dir = f"{vits_model_dir}/dict"
    vits_tts_config = sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(
        vits=sherpa_onnx.OfflineTtsVitsModelConfig(model=vits_model_path, lexicon=vits_lexicon_path,
                                                   tokens=vits_tokens_path, dict_dir=vits_dict_dir), provider="cpu",
        num_threads=os.cpu_count()))
except Exception as e1:
    print(f"VITS模型加载错误，详情：{e1}")
MUSIC_FOLDER = Path(cfg.music_path)
forward_sound_very_low = "data/audio/forward/very_low.mp3"
forward_sound_low = "data/audio/forward/low.mp3"
forward_sound_medium = "data/audio/forward/medium.mp3"
forward_sound_high = "data/audio/forward/high.mp3"
forward_sound_very_high = "data/audio/forward/very_high.mp3"
pg.mixer.init()
reverse_sound = pg.mixer.Sound("data/audio/drive/reverse.mp3")
aeb_sound = pg.mixer.Sound("data/audio/notice/aeb.mp3")
fcw_sound = pg.mixer.Sound("data/audio/notice/fcw.mp3")
switch_gear_sound = pg.mixer.Sound("data/audio/drive/switch_gear.mp3")
horn_sound = pg.mixer.Sound("data/audio/notice/horn.mp3")
turn_signal_sound = pg.mixer.Sound("data/audio/notice/turn_signal.mp3")
sentinel_sound = pg.mixer.Sound("data/audio/voice/sentinel.wav")
UI_SOUND_DIR = Path("data/audio/ui")
UI_SOUND_FILES = {
    "tap": "tap.mp3", "confirm": "confirm.mp3", "error": "error.mp3", "open": "open.mp3",
    "close": "close.mp3", "switch": "switch.mp3", "unlock": "unlock.mp3", "lock": "lock.mp3",
    "wake": "wake.mp3", "shortcut_start": "shortcut_start.mp3", "shortcut_done": "shortcut_done.mp3",
}
_ui_sound_cache = {}
_ui_sound_lock = threading.Lock()
CHUNK, CHANNELS, RATE = 1024, 1, 16000
phone_audio = pyaudio.PyAudio()
voice_path = "data/cache/cache_voice"
letter_map = {"A": "诶", "B": "哔", "C": "西", "D": "迪", "E": "伊", "F": "艾弗", "G": "吉", "H": "诶吃", "I": "爱",
              "J": "杰", "K": "凯", "L": "艾欧", "M": "艾姆", "N": "恩", "O": "欧", "P": "皮", "Q": "丘", "R": "阿尔",
              "S": "艾斯", "T": "替", "U": "优", "V": "维", "W": "达不溜", "X": "艾克斯", "Y": "外", "Z": "贼"}
digit_map = {"0": "零", "1": "一", "2": "二", "3": "三", "4": "四", "5": "五", "6": "六", "7": "七", "8": "八",
             "9": "九"}
other_map = {".": "点"}


def scan_music_files():
    music_list = []
    if MUSIC_FOLDER.exists():
        for mp3_file in MUSIC_FOLDER.glob('*.mp3'):
            filename = mp3_file.stem
            song_info = filename.split(' - ')
            song_name = song_info[0] if len(song_info) > 0 else filename
            artist = song_info[1] if len(song_info) > 1 else "未知歌手"
            album_art_path = MUSIC_FOLDER / f"{filename}.png"
            album_art_url = f"/api/album-art/{filename}.png" if album_art_path.exists() else None
            try:
                mp3_audio = MP3(mp3_file)
                duration = int(mp3_audio.info.length)
            except Exception as e:
                print(f"读取音频时长失败 {mp3_file}: {e}")
                duration = 0
            music_list.append({
                "id": len(music_list), "filename": mp3_file.name, "song": song_name, "artist": artist,
                "album": song_name, "duration": duration, "album_art": album_art_url})
    if not music_list:
        print("提示: 未检测到音乐文件！")
        print(f"请将MP3文件放入: {MUSIC_FOLDER}")
        print("文件命名格式: 歌曲名 - 歌手.mp3")
        print("专辑图片: 歌曲名 - 歌手.png")
    return music_list


def gen_mic_stream():
    stream = phone_audio.open(format=pyaudio.paInt16, channels=CHANNELS, rate=RATE, input=True, frames_per_buffer=CHUNK,
                              input_device_index=cfg.mic_num)
    try:
        while True:
            data = stream.read(CHUNK, exception_on_overflow=False)
            yield data
    finally:
        stream.stop_stream()
        stream.close()


def wav_header_and_data():
    data_size = 0x7FFFFFFF
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI", b"RIFF", 36 + data_size, b"WAVE", b"fmt ", 16, 1, CHANNELS, RATE, RATE * CHANNELS * 2,
                                       CHANNELS * 2, 16, b"data", data_size)
    yield header
    for pcm in gen_mic_stream():  # 再发送音频数据
        yield pcm


def tts_text_preprocess(text):
    def replace_letter(match):
        char = match.group(0).upper()
        return letter_map.get(char, char)

    def replace_digit(match):
        c = match.group(0)
        return digit_map.get(c, c)

    def replace_other(match):
        c = match.group(0)
        return other_map.get(c, c)

    text = re.sub(r"[a-zA-Z]", replace_letter, text)
    text = re.sub(r"\d", replace_digit, text)
    text = re.sub(r"[.]", replace_other, text)
    return text


def tts_vits(text):
    global vits_tts
    if vits_tts is None:
        vits_tts = sherpa_onnx.OfflineTts(vits_tts_config)
    text = tts_text_preprocess(text)
    audio = vits_tts.generate(text, sid=0, speed=1.0)
    sf.write(voice_path, audio.samples, samplerate=audio.sample_rate, subtype="PCM_16", format="wav")


def tts_omnivoice(text):
    url = f"{cfg.omnivoice_api}/v1/audio/speech"
    if cfg.tts_input_mode == "声音克隆":
        payload = {"model": "omnivoice", "input": text, "options": {"num_inference_steps": 16},
                   "voice_ref": cfg.ref_audio_path, "reference_text": cfg.tts_prompt}
    else:
        payload = {"model": "omnivoice", "input": text,
                   "options": {"num_inference_steps": 16, "instruct": cfg.omnivoice_design_text}}
    res = rq.post(url, headers={"Content-Type": "application/json"}, data=json.dumps(payload))
    with open(voice_path, 'wb') as f:
        f.write(res.content)

# open_source_project_address:https://github.com/MewCo-AI/mewco_ai_lunaxy_ugv

def tts_bdfy(text):
    lang_map = {"中文": "zh", "英语": "en", "日语": "jp", "韩语": "kor"}
    lan = lang_map.get(cfg.bdfy_lang, "zh")
    try:
        spd = int(cfg.bdfy_rate)
    except:
        spd = 5
    spd = max(1, min(7, spd))
    url = f"https://fanyi.baidu.com/gettts?lan={lan}&spd={spd}&text={text}"
    res = rq.get(url, timeout=15)
    res.raise_for_status()
    with open(voice_path, 'wb') as f:
        f.write(res.content)


def tts_ming3(text):
    url = f"{cfg.local_ming3_tts_url}/v1/audio/speech"
    if cfg.tts_input_mode == "声音克隆":
        payload = {
            "model": "ming3_tts", "input": text,
            "voice_ref": cfg.ref_audio_path, "reference_text": cfg.tts_prompt,
        }
    else:
        payload = {
            "model": "ming3_tts_design", "input": text,
            "instruct": cfg.free_design_text,
        }
    res = rq.post(url, headers={"Content-Type": "application/json"},
                  data=json.dumps(payload), timeout=60)
    res.raise_for_status()
    with open(voice_path, 'wb') as f:
        f.write(res.content)


def tts_system(text):
    global _x3_engine
    if _x3_engine is None:
        _x3_engine = pyttsx3.init()
    _x3_engine.save_to_file(text, voice_path)
    _x3_engine.runAndWait()


def custom_tts(text):
    client = OpenAI(api_key=cfg.custom_tts_key, base_url=cfg.custom_tts_url)
    with client.audio.speech.with_streaming_response.create(
            model=cfg.custom_tts_model, voice=cfg.custom_tts_voice, input=text, response_format="mp3") as response:
        response.stream_to_file(voice_path)


def gen_tts(text):
    _t0 = time.time()
    async def ms_edge_tts():
        communicate = edge_tts.Communicate(text, cfg.edge_speaker, rate=f"{cfg.edge_rate}%", pitch=f"{cfg.edge_pitch}Hz")
        await communicate.save(voice_path)
    try:
        if cfg.prefer_tts == "云端edge-tts":
            asyncio.run(ms_edge_tts())
        elif cfg.prefer_tts == "云端BDFY-TTS":
            tts_bdfy(text)
        elif cfg.prefer_tts == "内置VITS":
            tts_vits(text)
        elif cfg.prefer_tts == "本地OmniVoice":
            tts_omnivoice(text)
        elif cfg.prefer_tts == "本地Ming3-TTS":
            tts_ming3(text)
        elif cfg.prefer_tts == "系统自带TTS":
            tts_system(text)
        else:
            custom_tts(text)
        logs.info("TTS", f"合成完成 引擎={cfg.prefer_tts} 耗时={(time.time()-_t0)*1000:.1f}ms 文本长度={len(text)}")
        return True
    except Exception as e:
        logs.error("TTS", f"合成失败 引擎={cfg.prefer_tts} 耗时={(time.time()-_t0)*1000:.1f}ms err={e}")
        return False


def play_tts():
    _t0 = time.time()
    try:
        pg.mixer.music.load(voice_path)
        pg.mixer.music.play()
        while pg.mixer.music.get_busy():
            pg.time.Clock().tick(1)
        pg.mixer.music.unload()
        logs.info("TTS", f"播放完成 耗时={(time.time()-_t0)*1000:.1f}ms")
    except Exception as e:
        logs.error("TTS", f"播放失败 err={e}")


def play_forward_sound(forward_sound):
    pg.mixer.music.load(forward_sound)
    pg.mixer.music.play()


def _play_cached(name, path, cache, lock, volume=None, cache_missing=True):
    if cfg.ui_sound_switch != "on":
        return
    if not pg.mixer.get_init():
        return
    with lock:
        snd = cache.get(name)
        if snd is None:
            if not path.exists():
                if cache_missing:
                    cache[name] = False
                return
            try:
                snd = pg.mixer.Sound(str(path))
            except:
                if cache_missing:
                    cache[name] = False
                return
            cache[name] = snd
        if snd is False:
            return
        try:
            if volume is not None:
                snd.set_volume(volume)
            snd.play()
        except:
            pass


def play_ui(name, volume=0.55):
    file_name = UI_SOUND_FILES.get(name)
    if not file_name:
        return
    _play_cached(name, UI_SOUND_DIR / file_name, _ui_sound_cache, _ui_sound_lock, volume=volume, cache_missing=True)


_last_play_time = 0


def play_drive_voice(text):
    global _last_play_time
    current_time = time.time()
    if cfg.drive_voice_switch == "on" and current_time - _last_play_time >= 2:
        _last_play_time = current_time
        try:
            wav_path = f"data/audio/voice/{text}_voice.wav"
            pg.mixer.music.load(wav_path)
            pg.mixer.music.play()
        except:
            pass


def play_voice_reply(text):
    wav_path = f"data/audio/voice/{text}.wav"
    if not os.path.exists(wav_path):
        return False
    try:
        snd = pg.mixer.Sound(wav_path)
        channel = snd.play()
        if channel:
            while channel.get_busy():
                time.sleep(0.05)
        return True
    except Exception as e:
        logs.error("VOICE", f"语音播放失败: {e}")
        return False


_VOICE_CACHE = {}
_voice_lock = threading.Lock()


def play_voice(name):
    _play_cached(name, Path(f"data/audio/voice/{name}.wav"), _VOICE_CACHE, _voice_lock, cache_missing=False)


def play_welcome_sound():
    try:
        pg.mixer.Sound("data/audio/notice/welcome.mp3").play()
        time.sleep(3)
        play_voice_reply("欢迎来到弦月小车，车机访问网址为")
        ok = gen_tts(f"{cfg.http_type}，冒号，斜杠，斜杠，{logs.local_ip}，冒号，{cfg.web_port}")
        if ok:
            play_tts()
        else:
            play_voice_reply("语音服务连接异常，请前往控制台查看车机访问网址")
    except:
        pass


if cfg.welcome_sound_switch == "on":
    Thread(target=play_welcome_sound).start()
