import os
import threading
import config as cfg
import function as funct

LONG_TERM_MEMORY_PATH = 'data/db/long_term_memory.md'
_QUALITY_MAP = {"低": 500, "中": 1000, "高": 1500, "极致": 2000}
_DEFAULT_CONTENT = """# 近期记忆

# 事实记忆

# 反思记忆
"""


def _get_max_chars():
    quality = getattr(cfg, 'long_term_memory_quality', '高')
    return _QUALITY_MAP.get(quality, 1500)


def _ensure_file():
    folder = os.path.dirname(LONG_TERM_MEMORY_PATH)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder, exist_ok=True)
    if not os.path.exists(LONG_TERM_MEMORY_PATH):
        with open(LONG_TERM_MEMORY_PATH, 'w', encoding='utf-8') as f:
            f.write(_DEFAULT_CONTENT)


def read_memory():
    _ensure_file()
    try:
        with open(LONG_TERM_MEMORY_PATH, 'r', encoding='utf-8') as f:
            return f.read()
    except:
        return _DEFAULT_CONTENT


def write_memory(content):
    _ensure_file()
    content = (content or "").strip()
    max_chars = _get_max_chars()
    if len(content) > max_chars:
        content = content[:max_chars]
    with open(LONG_TERM_MEMORY_PATH, 'w', encoding='utf-8') as f:
        f.write(content)


def get_memory_prompt():
    if getattr(cfg, 'long_term_memory_switch', 'off') != "on":
        return ""
    content = read_memory().strip()
    if not content:
        return ""
    return content


def _call_llm(system_prompt, user_msg):
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_msg},
    ]
    try:
        completion = funct._call_llm(messages, enable_thinking=None)
        res = completion.choices[0].message.content or ""
        res = res.split("</think>")[-1].strip()
        return res.strip()
    except Exception as e:
        return f"[LLM调用失败：{e}]"

# open_source_project_address:https://github.com/MewCo-AI/mewco_ai_lunaxy_ugv
def _is_error(text):
    if not text:
        return True
    s = text.strip()
    return s.startswith("[") and s.endswith("]") and ("失败" in s or "错误" in s)


def _judge_important(user_msg, assistant_msg):
    prompt = ("你是一个对话信息评估助手。请判断下面这轮对话是否包含值得长期记住的重要信息，"
              "例如用户的喜好、基础信息、明确要求记住的内容，或者对互动有总结意义的内容。"
              "只需输出「是」或「否」，不要输出其他内容。")
    msg = f"用户：{user_msg}\n助手：{assistant_msg}"
    res = _call_llm(prompt, msg).strip()
    return res.startswith("是") or "重要" in res


def _classify(user_msg, assistant_msg):
    prompt = ("你是一个对话信息分类助手。请判断下面这轮对话中的重要信息属于哪一类，"
              "只输出以下三个词之一：近期记忆、事实记忆、反思记忆。\n"
              "近期记忆：最近一段时间的聊天经历；\n"
              "事实记忆：固化的事实信息，比如用户的喜好、基础信息；\n"
              "反思记忆：对过往互动的总结、感悟。")
    msg = f"用户：{user_msg}\n助手：{assistant_msg}"
    res = _call_llm(prompt, msg).strip()
    if "事实" in res:
        return "事实记忆"
    if "反思" in res:
        return "反思记忆"
    return "近期记忆"


def _update_memory(category, user_msg, assistant_msg):
    current = read_memory()
    max_chars = _get_max_chars()
    prompt = (f"你是一个长期记忆管理助手。当前长期记忆内容如下（Markdown格式，包含近期记忆、事实记忆、反思记忆三部分）：\n"
              f"{current}\n\n"
              f"现在有一轮新的重要对话，类别是「{category}」。\n"
              f"用户：{user_msg}\n助手：{assistant_msg}\n\n"
              f"请将这条新信息整合进对应类别的记忆里，保持原有的 Markdown 结构"
              f"（# 近期记忆 / # 事实记忆 / # 反思记忆 三个标题），"
              f"内容要精炼，总字数不能超过 {max_chars} 字。"
              f"只输出更新后的完整记忆内容，不要输出其他说明。")
    res = _call_llm("你是一个长期记忆管理助手。", prompt)
    if _is_error(res):
        return
    res = res.strip()
    if "# 近期记忆" not in res or "# 事实记忆" not in res or "# 反思记忆" not in res:
        return
    if len(res) > max_chars:
        res = res[:max_chars]
    write_memory(res)


def process_conversation(user_msg, assistant_msg):
    if getattr(cfg, 'long_term_memory_switch', 'off') != "on":
        return
    try:
        if not _judge_important(user_msg, assistant_msg):
            return
        category = _classify(user_msg, assistant_msg)
        _update_memory(category, user_msg, assistant_msg)
    except Exception as e:
        print(f"长期记忆处理失败: {e}")


def process_conversation_async(user_msg, assistant_msg):
    if getattr(cfg, 'long_term_memory_switch', 'off') != "on":
        return
    threading.Thread(target=process_conversation, args=(user_msg, assistant_msg), daemon=True).start()
