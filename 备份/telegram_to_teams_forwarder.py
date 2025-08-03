import asyncio
import os
import logging
import json
import requests
from telethon import TelegramClient, events
from telethon.sessions import StringSession
from dotenv import load_dotenv
from datetime import datetime

# 配置日志记录
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 加载 .env 文件中的环境变量
load_dotenv()

# 从环境变量中读取配置
API_ID = os.getenv("API_ID")
API_HASH = os.getenv("API_HASH")
TEAMS_WEBHOOK_URL = os.getenv("TEAMS_WEBHOOK_URL")
SESSIONS_DIR = "sessions"

# 代理配置
PROXY_CONFIG = {
    'proxy_type': 'socks5',
    'addr': '112.143.0.96',
    'port': 50101,
    'username': 'ak1200zhou',
    'password': 'iju857XeEi',
    'rdns': True
}

def send_to_teams(message_text, sender_name, receiver_name):
    """将消息发送到Teams Webhook"""
    if not TEAMS_WEBHOOK_URL:
        logger.error("TEAMS_WEBHOOK_URL 未设置，无法发送消息。")
        return

    # 创建一个自适应卡片
    current_time = datetime.now().strftime("%Y-%m-%dT%H:%M:%S%z")
    
    # 构建适应于Teams的简化JSON结构
    # 使用更简单的格式，避免Power Automate中的动态内容问题
    simple_message = {
        "message": message_text,
        "timestamp": current_time,
        "sender": sender_name,
        "receiver": receiver_name
    }
    
    # 打印要发送的JSON，便于调试
    logger.info(f"发送到Teams的JSON数据: {json.dumps(simple_message)}")

    headers = {
        "Content-Type": "application/json"
    }

    try:
        response = requests.post(TEAMS_WEBHOOK_URL, json=simple_message, headers=headers)
        response.raise_for_status()  # 如果请求失败 (状态码非 2xx)，则抛出异常
        
        # Teams webhook通常返回202 Accepted状态码
        if response.status_code == 202:
            logger.info("成功发送消息到 Teams。")
        else:
            logger.info(f"Teams返回状态码: {response.status_code}, 响应内容: {response.text}")
        
    except requests.exceptions.RequestException as e:
        logger.error(f"调用 Teams Webhook 时发生网络错误: {e}")
    except Exception as e:
        logger.error(f"发送到 Teams 时发生未知错误: {e}")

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
            if sender_username != 'N/A':
                sender_display = f"{sender_name} (@{sender_username})"
            else:
                sender_display = sender_name
                
            message_content = event.message.message

            # 获取当前客户端的信息，以识别是哪个TG账号收到的消息
            me = await client.get_me()
            my_username = me.username or me.phone

            logger.info(f"账号 [{my_username}] 收到来自 [{sender_display}] 的消息: {message_content}")
            
            # 在控制台上醒目打印消息
            print("\n" + "="*50)
            print(f"📱 新 Telegram 消息 | 时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"👤 发件人: {sender_display}")
            print(f"📨 接收账号: @{my_username}")
            print(f"💬 消息内容: {message_content}")
            print("="*50 + "\n")

            # 发送到Teams
            send_to_teams(message_content, sender_display, my_username)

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
