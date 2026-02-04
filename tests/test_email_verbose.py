#!/usr/bin/env python3
"""
Detailed Email Test with Debug Information
"""

import os
import sys
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)


def send_email_verbose():
    """Send email with verbose debug output"""
    print("=" * 60)
    print("邮件发送详细调试")
    print("=" * 60)
    print()
    
    load_dotenv()
    
    sender_email = os.getenv('SENDER_EMAIL')
    sender_password = os.getenv('SENDER_PASSWORD')
    recipient_email = os.getenv('NOTIFICATION_EMAIL', 'michael.chan.2009s@gmail.com')
    
    print(f"发件人: {sender_email}")
    print(f"收件人: {recipient_email}")
    print(f"密码: {'*' * len(sender_password) if sender_password else '未设置'}")
    print()
    
    if not sender_email or not sender_password:
        print("✗ 邮箱配置不完整")
        return
    
    # Determine SMTP settings
    if sender_email.endswith("@qq.com"):
        smtp_server = "smtp.qq.com"
        smtp_port = 587
        use_ssl = False
    else:
        smtp_server = "smtp.gmail.com"
        smtp_port = 587
        use_ssl = False
    
    print(f"SMTP服务器: {smtp_server}:{smtp_port}")
    print(f"使用SSL/TLS: {'是 (STARTTLS)' if not use_ssl else '是 (SMTP_SSL)'}")
    print()
    
    try:
        # Create message
        message = MIMEMultipart("alternative")
        message["Subject"] = "测试邮件 - 来自ig_autopost"
        message["From"] = sender_email
        message["To"] = recipient_email
        
        text = "这是一封测试邮件"
        html = "<html><body><h1>测试邮件</h1><p>这是一封来自 ig_autopost 的测试邮件</p></body></html>"
        
        message.attach(MIMEText(text, "plain"))
        message.attach(MIMEText(html, "html"))
        
        print("步骤 1: 连接SMTP服务器...")
        if smtp_port == 465:
            server = smtplib.SMTP_SSL(smtp_server, smtp_port, timeout=10)
            print(f"  ✓ 使用SMTP_SSL连接成功")
        else:
            server = smtplib.SMTP(smtp_server, smtp_port, timeout=10)
            print(f"  ✓ 使用SMTP连接成功")
        
        print()
        print("步骤 2: 启动TLS...")
        if smtp_port != 465:
            server.starttls()
            print(f"  ✓ STARTTLS启动成功")
        else:
            print(f"  (已使用SSL，跳过STARTTLS)")
        
        print()
        print("步骤 3: 身份验证...")
        print(f"  用户名: {sender_email}")
        print(f"  密码: {'*' * 10}...")
        
        try:
            server.login(sender_email, sender_password)
            print(f"  ✓ 身份验证成功!")
        except smtplib.SMTPAuthenticationError as e:
            print(f"  ✗ 身份验证失败!")
            print(f"  错误代码: {e.smtp_code}")
            print(f"  错误信息: {e.smtp_error}")
            if sender_email.endswith("@qq.com"):
                print()
                print("  💡 QQ邮箱提示:")
                print("     - 确认使用的是'授权码'，不是QQ密码")
                print("     - 授权码长度通常是16位")
                print("     - 更改QQ密码会导致授权码失效")
            server.quit()
            return
        
        print()
        print("步骤 4: 发送邮件...")
        server.sendmail(sender_email, recipient_email, message.as_string())
        print(f"  ✓ 邮件发送成功!")
        
        print()
        print("步骤 5: 断开连接...")
        server.quit()
        print(f"  ✓ 连接已关闭")
        
        print()
        print("=" * 60)
        print("✓ 邮件发送成功!")
        print("=" * 60)
        print()
        print(f"📧 邮件已发送到: {recipient_email}")
        print()
        
    except smtplib.SMTPException as e:
        print(f"  ✗ SMTP错误: {e}")
        print()
        print(f"错误类型: {type(e).__name__}")
        print(f"错误信息: {e}")
        
    except Exception as e:
        print(f"  ✗ 错误: {e}")
        print()
        print(f"错误类型: {type(e).__name__}")
        print(f"错误信息: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    send_email_verbose()
