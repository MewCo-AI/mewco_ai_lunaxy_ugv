import os
import queue
import re
import threading
import time
import json
import pyaudio
import sherpa_onnx
import numpy as np
import config as cfg
import function as logs
from pathlib import Path

VAD_MODEL_PATH = f"{cfg.model_path}/ASR/silero_vad.onnx"
ASR_MODEL_DIR = f"{cfg.model_path}/ASR/sherpa-onnx-sense-voice-zh-en-ja-ko-yue"
ASR_MODEL_PATH = f"{ASR_MODEL_DIR}/model.int8.onnx"
ASR_TOKENS_PATH = f"{ASR_MODEL_DIR}/tokens.txt"
SAMPLE_RATE = 16000
READ_CHUNK = 512
MIN_SPEECH_SEC = 0.3
RMS_GATE = 0.008
TAG_RE = re.compile(r"<\|[^|]*\|>")
_PUNCT_RE = re.compile(r"[\W_]+", re.UNICODE)
_vad = None
_asr = None
_vad_window = 512
_pa = None
_stream = None
_mic_thread = None
_audio_q = queue.Queue()
_stop_event = threading.Event()
_speaking_event = threading.Event()
_vad_reset_event = threading.Event()
_init_lock = threading.Lock()


def init_models():
    global _vad, _asr, _vad_window
    with _init_lock:
        if _vad is not None and _asr is not None:
            return
        vad_cfg = sherpa_onnx.VadModelConfig()
        vad_cfg.silero_vad.model = VAD_MODEL_PATH
        vad_cfg.silero_vad.threshold = 0.5
        vad_cfg.silero_vad.min_silence_duration = 0.5
        vad_cfg.silero_vad.min_speech_duration = 0.25
        if hasattr(vad_cfg.silero_vad, "max_speech_duration"):
            vad_cfg.silero_vad.max_speech_duration = 20.0
        vad_cfg.sample_rate = SAMPLE_RATE
        vad_cfg.num_threads = 1
        _vad = sherpa_onnx.VoiceActivityDetector(vad_cfg, buffer_size_in_seconds=60)
        _asr = sherpa_onnx.OfflineRecognizer.from_sense_voice(
            model=ASR_MODEL_PATH, tokens=ASR_TOKENS_PATH, num_threads=os.cpu_count(), use_itn=True, language="auto")


def start_mic_stream():
    global _pa, _stream, _mic_thread
    if _stream is not None:
        return
    init_models()
    _stop_event.clear()
    _pa = pyaudio.PyAudio()
    _stream = _pa.open(
        format=pyaudio.paInt16, channels=1, rate=SAMPLE_RATE, input=True, frames_per_buffer=READ_CHUNK,
        input_device_index=cfg.mic_num)
    _mic_thread = threading.Thread(target=_mic_worker, name="voice_mic", daemon=True)
    _mic_thread.start()
    print(f"麦克风启动成功，请说“{cfg.wake_word}”进行唤醒")

# open_source_project_address:https://github.com/MewCo-AI/mewco_ai_lunaxy_ugv

def stop_mic_stream():
    global _pa, _stream
    _stop_event.set()
    if _stream is not None:
        try:
            _stream.stop_stream()
            _stream.close()
        except:
            pass
        _stream = None
    if _pa is not None:
        try:
            _pa.terminate()
        except:
            pass
        _pa = None


def _mic_worker():
    global _vad
    buf = np.zeros(0, dtype=np.float32)
    while not _stop_event.is_set():
        if _vad_reset_event.is_set():
            try:
                _vad.reset()
            except:
                pass
            _vad_reset_event.clear()
            buf = np.zeros(0, dtype=np.float32)
        try:
            raw = _stream.read(READ_CHUNK, exception_on_overflow=False)
        except:
            time.sleep(0.05)
            continue
        if _speaking_event.is_set():
            buf = np.zeros(0, dtype=np.float32)
            continue
        samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        buf = np.concatenate([buf, samples])
        while buf.size >= _vad_window:
            _vad.accept_waveform(buf[:_vad_window])
            buf = buf[_vad_window:]
        while not _vad.empty():
            seg = np.array(_vad.front.samples, dtype=np.float32)
            _vad.pop()
            if seg.size < SAMPLE_RATE * MIN_SPEECH_SEC:
                continue
            if float(np.sqrt(np.mean(seg * seg))) < RMS_GATE:
                continue
            _audio_q.put(seg)


def iter_speech_segments(timeout=0.2):
    while not _stop_event.is_set():
        try:
            seg = _audio_q.get(timeout=timeout)
        except queue.Empty:
            yield None
            continue
        yield seg


def transcribe(samples):
    _t0 = time.time()
    init_models()
    stream = _asr.create_stream()
    stream.accept_waveform(SAMPLE_RATE, samples)
    _asr.decode_stream(stream)
    text = TAG_RE.sub("", stream.result.text).strip()
    cost = (time.time() - _t0) * 1000
    logs.info("ASR", f"识别完成 耗时={cost:.1f}ms 时长={len(samples)/SAMPLE_RATE:.2f}s 文本={text}")
    return text


def normalize_text(text):
    if not text:
        return ""
    return _PUNCT_RE.sub("", text)


def set_speaking(speaking: bool):
    if speaking:
        _speaking_event.set()
    else:
        _vad_reset_event.set()
        _speaking_event.clear()


def clear_audio_queue():
    while True:
        try:
            _audio_q.get_nowait()
        except queue.Empty:
            break


VOICEPRINT_DIR = Path("data/voiceprint")
VOICEPRINT_FILE = VOICEPRINT_DIR / "voiceprints.json"
SPEAKER_MODEL = f"{cfg.model_path}/SpeakerID/3dspeaker_speech_campplus_sv_zh-cn_16k-common.onnx"
MATCH_THRESHOLD = 0.6
_extractor = None
_extractor_failed = False
_voiceprint_lock = threading.Lock()


def _get_extractor():
    global _extractor, _extractor_failed
    if _extractor is not None or _extractor_failed:
        return _extractor
    try:
        if not os.path.exists(SPEAKER_MODEL):
            logs.warn("VOICEPRINT", f"声纹模型不存在: {SPEAKER_MODEL}")
            _extractor_failed = True
            return None
        config = sherpa_onnx.SpeakerEmbeddingExtractorConfig(
            model=SPEAKER_MODEL, num_threads=1, debug=False, provider="cpu")
        _extractor = sherpa_onnx.SpeakerEmbeddingExtractor(config)
        logs.info("VOICEPRINT", "声纹提取模型已就绪")
    except Exception as e:
        logs.error("VOICEPRINT", f"声纹模型加载失败: {e}")
        _extractor_failed = True
        _extractor = None
    return _extractor


def _load_all():
    VOICEPRINT_DIR.mkdir(parents=True, exist_ok=True)
    if VOICEPRINT_FILE.exists():
        try:
            with open(VOICEPRINT_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
        except:
            pass
    return []


def _save_all(items):
    VOICEPRINT_DIR.mkdir(parents=True, exist_ok=True)
    with open(VOICEPRINT_FILE, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, indent=2)


def _embedding_from_samples(samples):
    extractor = _get_extractor()
    if extractor is None:
        return None
    try:
        if samples.dtype != np.float32:
            samples = samples.astype(np.float32)
        stream = extractor.create_stream()
        stream.accept_waveform(sample_rate=SAMPLE_RATE, waveform=samples)
        stream.input_finished()
        if not extractor.is_ready(stream):
            return None
        emb = extractor.compute(stream)
        return np.array(emb, dtype=np.float32)
    except Exception as e:
        logs.error("VOICEPRINT", f"声纹提取失败: {e}")
        return None


def enroll(name, samples):
    name = (name or "").strip()
    if not name:
        return {"status": "error", "message": "名字不能为空"}
    if len(name) > 32:
        return {"status": "error", "message": "名字过长"}
    emb = _embedding_from_samples(samples)
    if emb is None:
        return {"status": "error", "message": "声纹提取失败，请重试"}
    with _voiceprint_lock:
        items = _load_all()
        items = [x for x in items if x.get("name") != name]
        items.append({
            "name": name,
            "embedding": emb.tolist(),
            "created": logs.now_str(),
        })
        _save_all(items)
    logs.info("VOICEPRINT", f"已录入声纹: {name}")
    return {"status": "success", "message": f"已录入 {name} 的声纹"}


def identify(samples):
    if getattr(cfg, 'voiceprint_switch', 'off') != "on":
        return None
    items = _load_all()
    if not items:
        return None
    emb = _embedding_from_samples(samples)
    if emb is None:
        return None
    emb_norm = np.linalg.norm(emb) + 1e-8
    best = None
    best_score = 0.0
    for it in items:
        try:
            e = np.array(it.get("embedding", []), dtype=np.float32)
            if e.size == 0 or e.size != emb.size:
                continue
            score = float(np.dot(emb, e) / (emb_norm * (np.linalg.norm(e) + 1e-8)))
            if score > best_score:
                best_score = score
                best = it
        except:
            continue
    if best and best_score >= MATCH_THRESHOLD:
        return {"name": best["name"], "score": round(best_score, 3)}
    return None


def list_voiceprints():
    items = _load_all()
    return [{"name": it["name"], "created": it.get("created", "")} for it in items]


def delete_voiceprint(name):
    name = (name or "").strip()
    with _voiceprint_lock:
        items = _load_all()
        new_items = [x for x in items if x.get("name") != name]
        if len(new_items) == len(items):
            return False
        _save_all(new_items)
    return True
