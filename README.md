# TG to Teams Bot

一个用于将Telegram私聊消息转发到Microsoft Teams的机器人。

## 功能特点

- 支持监听多个Telegram账号的私聊消息
- 将接收到的消息实时转发到Microsoft Teams
- 使用Webhook方式发送消息到Teams
- 支持SOCKS5代理连接Telegram
- 支持多用户隐私保护（每个用户的消息发送到各自对应的Teams Webhook）
- 控制台实时显示收到的消息

## 环境要求

- Python 3.7+
- Telethon
- python-dotenv
- pysocks

## 安装与配置

1. 克隆仓库：
   ```
   git clone https://github.com/ChowKwanhwa/TG-to-Teams-Bot.git
   cd TG-to-Teams-Bot
   ```

2. 安装依赖：
   ```
   pip install -r requirements.txt
   ```

3. 创建并配置 `.env` 文件：
   ```
   API_ID=你的Telegram_API_ID
   API_HASH=你的Telegram_API_HASH
   ZAID_TEAMS_WEBHOOK_URL=Zaid用户的Teams_Webhook_URL
   ROGER_TEAMS_WEBHOOK_URL=Roger用户的Teams_Webhook_URL
   ```

4. 创建目录结构：
   ```
   mkdir -p Sessions/zaid Sessions/roger
   ```

5. 生成Telegram会话文件，将生成的 `.session` 文件放入对应用户的目录。

## 使用方法

运行主程序：
```
python telegram_to_teams_forwarder.py
```

## 其他工具

- `test_sessions.py`: 测试Telegram会话文件连接是否正常
- `session_gen.py`: 生成新的Telegram会话文件

## 注意事项

- 请确保您的 `.env` 文件中包含了正确的API凭证和Webhook URL
- 使用前请测试Telegram会话文件是否可用
- 建议在服务器上使用screen或tmux等工具保持脚本后台运行

## 技术细节

- 使用Telethon库连接Telegram API
- 使用Requests库发送webhook请求到Microsoft Teams
- 支持自定义消息格式
- 支持多用户隐私保护
