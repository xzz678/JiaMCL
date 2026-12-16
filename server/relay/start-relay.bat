@echo off
REM 配置写在同目录 relay_config.json（密钥、域名、端口、外网端口映射）
cd /d %~dp0
start "" /b pythonw relay_server.py
