import asyncio
import os
import logging
import requests
from telethon import TelegramClient, events
from telethon.sessions import StringSession
from dotenv import load_dotenv

# 配置日志记录
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 加载 .env 文件中的环境变量
load_dotenv()

# 从环境变量中读取配置
API_ID = os.getenv("API_ID")
API_HASH = os.getenv("API_HASH")
LARK_WEBHOOK_URL = os.getenv("LARK_WEBHOOK_URL")
SESSIONS_DIR = "sessions"

# 代理配置 (与您其他脚本保持一致)
PROXY_CONFIG = {
    'proxy_type': 'socks5',
    'addr': '112.143.0.96',
    'port': 50101,
    'username': 'ak1200zhou',
    'password': 'iju857XeEi',
    'rdns': True
}

def send_to_lark(message_text):
    """将消息发送到Lark Webhook"""
    if not LARK_WEBHOOK_URL:
        logger.error("LARK_WEBHOOK_URL 未设置，无法发送消息。")
        return

    headers = {
        "Content-Type": "application/json"
    }
    payload = {
        "msg_type": "text",
        "content": {
            "text": message_text
        }
    }

    try:
        response = requests.post(LARK_WEBHOOK_URL, json=payload, headers=headers)
        response.raise_for_status()  # 如果请求失败 (状态码非 2xx)，则抛出异常
        response_data = response.json()
        if response_data.get("code") == 0:
            logger.info("成功发送消息到 Lark。")
        else:
            logger.error(f"发送到 Lark 失败: {response_data}")
    except requests.exceptions.RequestException as e:
        logger.error(f"调用 Lark Webhook 时发生网络错误: {e}")
    except Exception as e:
        logger.error(f"发送到 Lark 时发生未知错误: {e}")

async def create_client_and_handler(session_file):
    """为单个session文件创建客户端并注册事件处理器"""
    session_path = os.path.join(SESSIONS_DIR, session_file)
    client = TelegramClient(
        session_path,
        API_ID,
        API_HASH,
        proxy=PROXY_CONFIG
    )

    @client.on(events.NewMessage(incoming=True))
    async def handle_new_message(event):
        # 只处理私聊消息，并且不是自己发出的消息
        if event.is_private and not event.message.out:
            sender = await event.get_sender()
            sender_name = getattr(sender, 'first_name', '') + ' ' + getattr(sender, 'last_name', '')
            sender_username = getattr(sender, 'username', 'N/A')
            message_content = event.message.message

            # 获取当前客户端的信息，以识别是哪个TG账号收到的消息
            me = await client.get_me()
            my_username = me.username or me.phone

            logger.info(f"账号 [{my_username}] 收到来自 [{sender_name} (@{sender_username})] 的消息: {message_content}")

            # 格式化要发送到Lark的消息
            lark_message = (
                f"📬 新的 Telegram 消息\n"
                f"接收账号: @{my_username}\n"
                f"发件人: {sender_name} (@{sender_username})\n"
                f"消息内容: {message_content}"
            )

            # 发送到Lark
            send_to_lark(lark_message)

    logger.info(f"正在启动客户端: {session_file}")
    await client.start()
    me = await client.get_me()
    logger.info(f"客户端 [{me.username or me.phone}] 启动成功，开始监听消息...")
    return client

async def main():
    """主函数，扫描sessions并启动所有客户端"""
    if not os.path.exists(SESSIONS_DIR):
        logger.error(f"会话目录 '{SESSIONS_DIR}' 不存在，请创建并放入 .session 文件。")
        return

    session_files = [f for f in os.listdir(SESSIONS_DIR) if f.endswith('.session')]

    if not session_files:
        logger.error(f"在 '{SESSIONS_DIR}' 目录中没有找到 .session 文件。")
        return

    logger.info(f"找到 {len(session_files)} 个 session 文件，准备启动客户端...")

    tasks = [create_client_and_handler(sf) for sf in session_files]
    await asyncio.gather(*tasks)
    
    # 让脚本永久运行
    await asyncio.Event().wait()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("脚本被手动中断，正在退出...")
