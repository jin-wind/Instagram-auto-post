#!/usr/bin/env python3
"""
Email Configuration Diagnostic Tool
Helps troubleshoot email notification issues
"""

import os
import smtplib
import socket
import sys
from dotenv import load_dotenv


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

def main():
    print("=" * 70)
    print("EMAIL CONFIGURATION DIAGNOSTIC TOOL")
    print("=" * 70)
    
    # Load env
    load_dotenv(os.path.join(ROOT_DIR, '.env'))
    
    sender_email = os.getenv('SENDER_EMAIL', '')
    sender_password = os.getenv('SENDER_PASSWORD', '')
    
    if not sender_email or not sender_password:
        print("✗ Error: SENDER_EMAIL or SENDER_PASSWORD not set in .env")
        return
    
    print(f"\n📧 Sender Email: {sender_email}")
    print(f"🔑 Password: {'*' * len(sender_password)} ({len(sender_password)} chars)")
    
    # Determine domain and SMTP settings
    domain = sender_email.split('@')[1].lower() if '@' in sender_email else ""
    print(f"📍 Domain: {domain}")
    
    if domain == "qq.com":
        print("\n" + "=" * 70)
        print("QQ MAIL DIAGNOSTIC")
        print("=" * 70)
        
        test_ports = [
            (465, "SMTP_SSL", "smtplib.SMTP_SSL"),
            (587, "SMTP+STARTTLS", "smtplib.SMTP")
        ]
        
        for port, method, lib in test_ports:
            print(f"\n[Test] Attempting {method} on port {port}...")
            try:
                if port == 465:
                    server = smtplib.SMTP_SSL("smtp.qq.com", port, timeout=10)
                else:
                    server = smtplib.SMTP("smtp.qq.com", port, timeout=10)
                
                print(f"  ✓ Connected to smtp.qq.com:{port}")
                
                # Try STARTTLS for port 587
                if port == 587:
                    try:
                        server.starttls()
                        print(f"  ✓ STARTTLS negotiation successful")
                    except Exception as e:
                        print(f"  ✗ STARTTLS failed: {e}")
                        server.quit()
                        continue
                
                # Try login
                print(f"  → Attempting login...")
                server.login(sender_email, sender_password)
                print(f"  ✓ Login successful!")
                
                # If we get here, success
                print(f"\n✓ SUCCESS: {method} on port {port} works!")
                print(f"  Update .env: SMTP_SERVER=smtp.qq.com")
                print(f"  Update .env: SMTP_PORT={port}")
                
                server.quit()
                break
                
            except smtplib.SMTPAuthenticationError as e:
                print(f"  ✗ Login failed (authentication): {e}")
                print(f"     → For QQ mail, use Authorization Code, not password")
                print(f"     → Get code from: mail.qq.com -> Settings -> Account -> IMAP/SMTP")
            except smtplib.SMTPServerDisconnected as e:
                print(f"  ✗ Server disconnected: {e}")
                print(f"     → Server closed connection (check if blocked by ISP)")
            except ConnectionRefusedError as e:
                print(f"  ✗ Connection refused: {e}")
            except socket.timeout:
                print(f"  ✗ Connection timeout (firewall/network issue)")
            except Exception as e:
                print(f"  ✗ Error: {type(e).__name__}: {e}")
    
    elif domain == "gmail.com":
        print("\n" + "=" * 70)
        print("GMAIL DIAGNOSTIC")
        print("=" * 70)
        print(f"\n[Test] Attempting SMTP+STARTTLS on port 587...")
        
        try:
            server = smtplib.SMTP("smtp.gmail.com", 587, timeout=10)
            print(f"  ✓ Connected to smtp.gmail.com:587")
            
            server.starttls()
            print(f"  ✓ STARTTLS negotiation successful")
            
            server.login(sender_email, sender_password)
            print(f"  ✓ Login successful!")
            print(f"\n✓ SUCCESS: Gmail SMTP works!")
            print(f"  Note: For Gmail, use App Password, not regular password")
            
            server.quit()
        except smtplib.SMTPAuthenticationError:
            print(f"  ✗ Login failed")
            print(f"  → Use App Password from: https://myaccount.google.com/apppasswords")
        except Exception as e:
            print(f"  ✗ Error: {type(e).__name__}: {e}")
    
    print("\n" + "=" * 70)
    print("RECOMMENDATIONS")
    print("=" * 70)
    print("""
1. QQ Mail Issues:
   - Get Authorization Code from: mail.qq.com → Account → IMAP/SMTP
   - Update SENDER_PASSWORD in .env with the Authorization Code
   - If still failing, check if ISP blocks port 465/587 (contact ISP)
   
2. Gmail Issues:
   - Enable 2-factor authentication
   - Get App Password from: https://myaccount.google.com/apppasswords
   - Update SENDER_PASSWORD in .env with the App Password
   
3. Still having issues?
   - Try using a different email provider (Gmail recommended for reliability)
   - Check firewall/VPN settings
   - Ensure .env file is properly formatted
    """)

if __name__ == "__main__":
    main()
