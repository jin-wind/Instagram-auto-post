#!/usr/bin/env python3
"""
SMTP Connection Diagnostic Tool
Helps diagnose SMTP connectivity issues
"""

import socket
import smtplib
import os
import sys
from dotenv import load_dotenv


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)


def test_dns_resolution(server):
    """Test if we can resolve the hostname"""
    try:
        ip = socket.gethostbyname(server)
        print(f"✓ DNS 解析成功: {server} → {ip}")
        return True
    except socket.gaierror as e:
        print(f"✗ DNS 解析失败: {server}")
        print(f"  错误: {e}")
        return False


def test_socket_connection(server, port):
    """Test if we can establish a socket connection"""
    try:
        print(f"\n正在测试连接到 {server}:{port}...")
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        sock.connect((server, port))
        sock.close()
        print(f"✓ Socket 连接成功")
        return True
    except socket.timeout:
        print(f"✗ 连接超时 (timeout)")
        return False
    except socket.error as e:
        print(f"✗ Socket 连接失败: {e}")
        return False


def test_smtp_hello(server, port):
    """Test SMTP HELLO command"""
    try:
        print(f"\n正在测试SMTP连接到 {server}:{port}...")
        if port == 465:
            server_obj = smtplib.SMTP_SSL(server, port, timeout=5)
        else:
            server_obj = smtplib.SMTP(server, port, timeout=5)
        
        print(f"✓ SMTP 连接成功")
        print(f"  服务器回复: {server_obj.ehlo()[0]}")
        server_obj.quit()
        return True
    except smtplib.SMTPException as e:
        print(f"✗ SMTP 错误: {e}")
        return False
    except Exception as e:
        print(f"✗ 错误: {e}")
        return False


def diagnose_qq_smtp():
    """Run QQ SMTP diagnostics"""
    print("=" * 60)
    print("QQ邮箱 SMTP 诊断工具")
    print("=" * 60)
    print()
    
    load_dotenv()
    sender_email = os.getenv('SENDER_EMAIL', '1905571865@qq.com')
    
    print(f"发件箱: {sender_email}")
    print()
    
    # Test QQ SMTP configurations
    configs = [
        ("smtp.qq.com", 587, "STARTTLS"),
        ("smtp.qq.com", 465, "SSL"),
        ("smtp.qq.com", 25, "明文"),
    ]
    
    for server, port, protocol in configs:
        print(f"\n{'=' * 60}")
        print(f"测试配置: {server}:{port} ({protocol})")
        print(f"{'=' * 60}")
        
        # Test DNS
        if not test_dns_resolution(server):
            print(f"⚠️  DNS 失败，跳过此配置")
            continue
        
        # Test socket
        if not test_socket_connection(server, port):
            print(f"⚠️  Socket 连接失败，可能是防火墙或ISP限制")
            continue
        
        # Test SMTP
        test_smtp_hello(server, port)
    
    print()
    print("=" * 60)
    print("诊断完成")
    print("=" * 60)
    print()
    print("📝 如果所有测试都失败，可能的原因：")
    print("1. 你的ISP阻止了SMTP流量")
    print("2. 防火墙阻止了SMTP端口")
    print("3. 所处地区对QQ SMTP有限制")
    print("4. VPN或代理配置导致连接问题")
    print()
    print("💡 解决方案：")
    print("- 尝试使用Gmail而不是QQ邮箱（更可靠）")
    print("- 连接到VPN后重试")
    print("- 联系你的ISP确认SMTP是否被限制")


def diagnose_gmail_smtp():
    """Run Gmail SMTP diagnostics"""
    print("\n" + "=" * 60)
    print("Gmail SMTP 诊断工具")
    print("=" * 60)
    print()
    
    server = "smtp.gmail.com"
    port = 587
    
    print(f"测试配置: {server}:{port} (STARTTLS)")
    print()
    
    if test_dns_resolution(server):
        if test_socket_connection(server, port):
            test_smtp_hello(server, port)


def main():
    """Main function"""
    print()
    print("🔧 SMTP 连接诊断工具")
    print()
    
    diagnose_qq_smtp()
    diagnose_gmail_smtp()
    
    print()
    print("💡 更多信息，请查看 EMAIL_SETUP.md")


if __name__ == "__main__":
    main()
