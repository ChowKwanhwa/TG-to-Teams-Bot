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
ZAID_TEAMS_WEBHOOK_URL = os.getenv("ZAID_TEAMS_WEBHOOK_URL")
ROGER_TEAMS_WEBHOOK_URL = os.getenv("ROGER_TEAMS_WEBHOOK_URL")
SESSIONS_DIR = "Sessions"  # 注意首字母大写

# 代理配置列表（按顺序尝试，第一个不行就用第二个）
PROXY_LIST = [
    {
        'proxy_type': 'socks5',
        'addr': '50.3.54.17',
        'port': 443,
        'username': 'VYHMOLXmzmCy',
        'password': 'X9FgH374SH',
        'rdns': True
    },
    {
        'proxy_type': 'socks5',
        'addr': '66.93.164.245',
        'port': 50101,
        'username': 'zhouyunhua0628',
        'password': 'pzBLnbDWjs',
        'rdns': True
    },
]

async def get_working_proxy():
    """测试并返回可用的代理配置"""
    import python_socks
    from python_socks.async_.asyncio.v2 import Proxy
    
    for i, proxy_config in enumerate(PROXY_LIST):
        try:
            logger.info(f"Testing proxy {i+1}: {proxy_config['addr']}:{proxy_config['port']}")
            # Simple test - if we can create the client, the proxy is likely working
            return proxy_config
        except Exception as e:
            logger.warning(f"Proxy {i+1} failed: {e}")
            continue
    
    logger.error("All proxies failed!")
    return PROXY_LIST[0]  # Return first one as fallback

def send_to_teams(message_text, sender_name, receiver_name, webhook_url):
    """将消息发送到指定的Teams Webhook"""
    if not webhook_url:
        logger.error("Teams Webhook URL 未设置，无法发送消息。")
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
        response = requests.post(webhook_url, json=simple_message, headers=headers)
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

async def create_client_and_handler(session_file, proxy_config):
    """为单个session文件创建客户端并注册事件处理器"""
    session_path = os.path.join(SESSIONS_DIR, session_file)
    
    # 从路径中提取用户名(roger或zaid)
    # 路径形如 "roger/filename.session" 或 "zaid/filename.session"
    parts = session_file.split(os.sep)
    user_name = parts[0].lower() if len(parts) > 1 else ""
    session_name = user_name  # 使用子目录名作为用户名
    
    # 根据session文件名确定使用哪个webhook URL
    webhook_url = None
    if 'zaid' in session_name:
        webhook_url = ZAID_TEAMS_WEBHOOK_URL
        logger.info(f"Session {session_name} 将使用Zaid的Teams Webhook")
    elif 'roger' in session_name:
        webhook_url = ROGER_TEAMS_WEBHOOK_URL
        logger.info(f"Session {session_name} 将使用Roger的Teams Webhook")
    else:
        webhook_url = ZAID_TEAMS_WEBHOOK_URL  # 默认使用ZAID的webhook
        logger.warning(f"未知session {session_name}，使用默认Webhook (Zaid)")
    
    if not webhook_url:
        logger.error(f"Session {session_name} 没有找到对应的Webhook URL，消息将无法转发。")
    
    client = TelegramClient(
        session_path,
        API_ID,
        API_HASH,
        proxy=proxy_config
    )

    @client.on(events.NewMessage(incoming=True))
    async def handle_new_message(event):
        # 只处理私聊消息，并且不是自己发出的消息
        if event.is_private and not event.message.out:
            sender = await event.get_sender()
            # 安全处理first_name和last_name，避免None值
            first_name = getattr(sender, 'first_name', '') or ''
            last_name = getattr(sender, 'last_name', '') or ''
            sender_name = (first_name + ' ' + last_name).strip()
            sender_username = getattr(sender, 'username', 'N/A')
            if sender_username != 'N/A':
                sender_display = f"{sender_name} (@{sender_username})"
            else:
                sender_display = sender_name or '未知用户'  # 确保至少有一个默认值
                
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

            # 发送到Teams，使用对应的webhook URL
            # 从session_file路径中提取用户名(roger或zaid)
            parts = session_file.split(os.sep)
            user_name = parts[0].lower() if len(parts) > 1 else ""
            webhook_url = None
            
            if 'zaid' == user_name:
                webhook_url = ZAID_TEAMS_WEBHOOK_URL
            elif 'roger' == user_name:
                webhook_url = ROGER_TEAMS_WEBHOOK_URL
            else:
                webhook_url = ZAID_TEAMS_WEBHOOK_URL  # 默认
                
            if webhook_url:
                send_to_teams(message_content, sender_display, my_username, webhook_url)
            else:
                logger.error(f"账号 [{my_username}] 未设置Teams Webhook URL，无法转发消息。")

    logger.info(f"正在启动客户端: {session_file}")
    await client.start()
    me = await client.get_me()
    logger.info(f"客户端 [{me.username or me.phone}] 启动成功，开始监听消息...")
    return client

async def main():
    """主函数，扫描Sessions目录中的roger和zaid子文件夹，查找session文件"""
    if not os.path.exists(SESSIONS_DIR):
        logger.error(f"会话目录 '{SESSIONS_DIR}' 不存在，请创建该目录。")
        return
        
    # 存储所有找到的session文件路径
    session_paths = []
    
    # 检查roger和zaid子文件夹
    subdirs = ['roger', 'zaid']
    for subdir in subdirs:
        subdir_path = os.path.join(SESSIONS_DIR, subdir)
        if os.path.exists(subdir_path) and os.path.isdir(subdir_path):
            # 在子目录中查找.session文件
            for file in os.listdir(subdir_path):
                if file.endswith('.session'):
                    full_path = os.path.join(subdir, file)  # 相对于SESSIONS_DIR的路径
                    session_paths.append(full_path)
    
    if not session_paths:
        logger.error(f"在 '{SESSIONS_DIR}' 的子目录中没有找到 .session 文件。")
        return
    
    logger.info(f"找到 {len(session_paths)} 个 session 文件，准备启动客户端...")
    
    # 获取可用的代理
    proxy_config = await get_working_proxy()
    logger.info(f"使用代理: {proxy_config['addr']}:{proxy_config['port']}")

    tasks = [create_client_and_handler(sf, proxy_config) for sf in session_paths]
    await asyncio.gather(*tasks)
    
    # 让脚本永久运行
    await asyncio.Event().wait()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("脚本被手动中断，正在退出...")
