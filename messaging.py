import asyncio
import logging
import requests as rq
import agent as agt
import config as cfg
import function as logs
from datetime import datetime


def _build_text(title, content):
    ts = logs.now_str()
    return f"【{title}】\n{content}\n时间：{ts}"


def _send_dingding(text):
    key = str(getattr(cfg, 'dingding_webhook_key', '') or '').strip()
    if not key:
        return False
    url = f"https://oapi.dingtalk.com/robot/send?access_token={key}"
    try:
        r = rq.post(url, json={"msgtype": "text", "text": {"content": f"通知：{text}"}}, timeout=5)
        data = r.json()
        if data.get("errcode") == 0:
            return True
        logs.warn("NOTIFY", f"钉钉推送失败: {data}")
        return False
    except Exception as e:
        logs.error("NOTIFY", f"钉钉推送异常: {e}")
        return False


def _send_feishu(text):
    key = str(getattr(cfg, 'feishu_webhook_key', '') or '').strip()
    if not key:
        return False
    url = f"https://open.feishu.cn/open-apis/bot/v2/hook/{key}"
    try:
        r = rq.post(url, json={"msg_type": "text", "content": {"text": text}}, timeout=5)
        data = r.json()
        if data.get("code") == 0 or data.get("StatusCode") == 0:
            return True
        logs.warn("NOTIFY", f"飞书推送失败: {data}")
        return False
    except Exception as e:
        logs.error("NOTIFY", f"飞书推送异常: {e}")
        return False


def push(title, content):
    if getattr(cfg, 'notify_switch', 'off') != "on":
        return {"status": "disabled"}
    text = _build_text(title, content)
    ok_dd = _send_dingding(text)
    ok_fs = _send_feishu(text)
    logs.info("NOTIFY", f"推送 title={title} 钉钉={ok_dd} 飞书={ok_fs}")
    return {"status": "success", "dingding": ok_dd, "feishu": ok_fs}

# open_source_project_address:https://github.com/MewCo-AI/mewco_ai_lunaxy_ugv
def run_dingding():
    import dingtalk_stream as dingding

    class DingChatBotHandler(dingding.ChatbotHandler):
        def __init__(self):
            super(dingding.ChatbotHandler, self).__init__()

        async def process(self, callback: dingding.CallbackMessage):
            try:
                incoming_message = dingding.ChatbotMessage.from_dict(callback.data)
                user_input = incoming_message.text.content.strip()
                print(f"钉钉收到用户消息：{user_input}")
                reply_content = agt.chat_preprocess(user_input)
                if reply_content is None:
                    reply_content = "OK"
                print(f"钉钉回复用户消息：{reply_content}")
                self.reply_text(reply_content, incoming_message)
            except Exception as e2:
                print(f"钉钉处理消息错误：{e2}")
            return dingding.AckMessage.STATUS_OK, 'OK'

    try:
        dingding_credential = dingding.Credential(cfg.dingding_client_id, cfg.dingding_client_secret)
        dingding_client = dingding.DingTalkStreamClient(dingding_credential)
        dingding_client.register_callback_handler(dingding.chatbot.ChatbotMessage.TOPIC, DingChatBotHandler())
        print("钉钉机器人已启动，等待接收消息...")
        dingding_client.start_forever()
    except Exception as e:
        print(f"钉钉Stream客户端异常：{e}")


def run_qqbot():
    import botpy
    from botpy.message import C2CMessage
    logging.getLogger("botpy").setLevel(logging.WARNING)

    class QBotClient(botpy.Client):
        async def on_c2c_message_create(self, message: C2CMessage):
            input_msg = message.content
            print(f"收到QQ私聊消息：{message.author.user_openid} -> {input_msg}")
            answer = agt.chat_preprocess(input_msg)
            if answer is None:
                answer = "OK"
            try:
                await self.api.post_c2c_message(openid=message.author.user_openid, content=answer, msg_id=message.id)
                print(f"已回复QQ私聊消息：{answer} -> {message.author.user_openid}")
            except Exception as e2:
                print(f"回复QQ私聊消息失败：{e2}")

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    INTENTS = {"public_messages": True}
    qqbot_client = QBotClient(intents=botpy.Intents(**INTENTS))
    try:
        qqbot_client.run(appid=cfg.qq_app_id, secret=cfg.qq_app_secret)
    except Exception as e:
        print(f"QQ机器人运行异常：{e}")
