"""
Email Notification Module
Sends email notifications when new posts are detected
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from datetime import datetime
from dotenv import load_dotenv
import socket


class EmailNotifier:
    """Handles sending email notifications"""
    
    def __init__(self, sender_email=None, sender_password=None, smtp_server=None, smtp_port=None):
        """
        Initialize email notifier
        
        Args:
            sender_email: Email address to send from
            sender_password: Email password or app password
            smtp_server: SMTP server address (auto-detected if None)
            smtp_port: SMTP server port (auto-detected if None)
        """
        load_dotenv()
        
        self.sender_email = sender_email or os.getenv('SENDER_EMAIL')
        self.sender_password = sender_password or os.getenv('SENDER_PASSWORD')
        
        # Check for custom SMTP settings in environment variables
        custom_smtp_server = os.getenv('SMTP_SERVER')
        custom_smtp_port = os.getenv('SMTP_PORT')
        
        # Use custom SMTP if provided, otherwise auto-detect
        if custom_smtp_server and custom_smtp_port:
            self.smtp_server = custom_smtp_server
            self.smtp_port = int(custom_smtp_port)
        else:
            smtp_server, smtp_port = self._get_smtp_config(self.sender_email)
            self.smtp_server = smtp_server
            self.smtp_port = smtp_port
    
    def _get_smtp_config(self, email):
        """Get appropriate SMTP configuration based on email domain"""
        if not email:
            return "smtp.gmail.com", 587
        
        domain = email.split('@')[1].lower() if '@' in email else ""
        
        # QQ email - try SSL first (port 465), then STARTTLS (port 587)
        if domain == "qq.com":
            return "smtp.qq.com", 465
        # Gmail
        elif domain == "gmail.com":
            return "smtp.gmail.com", 587
        # Outlook/Hotmail
        elif domain in ["outlook.com", "hotmail.com"]:
            return "smtp-mail.outlook.com", 587
        # Default to Gmail
        else:
            return "smtp.gmail.com", 587
    
    def send_new_post_notification(self, recipient_email, post_count, posts_data=None):
        """
        Send email notification about new posts
        
        Args:
            recipient_email: Recipient email address
            post_count: Number of new posts
            posts_data: List of post data dictionaries
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        # Normalize recipient_email to a list (supports comma-separated string or list)
        if not recipient_email:
            print("✗ No recipient email provided")
            return False

        if isinstance(recipient_email, (list, tuple)):
            recipients = [r.strip() for r in recipient_email]
        else:
            recipients = [r.strip() for r in str(recipient_email).split(',') if r.strip()]

        if not recipients:
            print("✗ No valid recipient emails parsed")
            return False

        if not self.sender_email or not self.sender_password:
            print("✗ Email configuration missing (SENDER_EMAIL or SENDER_PASSWORD)")
            return False

        any_success = False

        # Create message bodies once
        text = self._create_text_content(post_count, posts_data)
        html = self._create_html_content(post_count, posts_data)

        for rcpt in recipients:
            try:
                print(f"📧 Preparing to send email to {rcpt}...")

                # Create message for this recipient
                message = MIMEMultipart("alternative")
                message["Subject"] = f"🔔 New Instagram Posts Detected! ({post_count} new)"
                message["From"] = self.sender_email
                message["To"] = rcpt
                message.attach(MIMEText(text, "plain"))
                message.attach(MIMEText(html, "html"))

                # Send email with fallback to alternate port if primary fails
                sent = False
                
                # Try primary SMTP configuration
                try:
                    if self._send_email_via_smtp(self.sender_email, self.sender_password, rcpt, message):
                        sent = True
                except Exception as e:
                    # If QQ, try the alternate port
                    if self.smtp_server == "smtp.qq.com":
                        alt_port = 587 if self.smtp_port == 465 else 465
                        print(f"  Primary port failed, trying alternate port {alt_port}...")
                        try:
                            if self._send_email_via_smtp_port(self.sender_email, self.sender_password, rcpt, message, alt_port):
                                sent = True
                        except Exception as e2:
                            raise e  # Raise original error if both fail
                    else:
                        raise

                if sent:
                    print(f"✓ Email notification sent to {rcpt}")
                    any_success = True

            except smtplib.SMTPAuthenticationError as e:
                print(f"✗ Email authentication failed for {rcpt}. Please check your credentials.")
                print(f"   For QQ email: Use Authorization Code, not password")
                print(f"   For Gmail: Use App Password, not regular password")
            except smtplib.SMTPNotSupportedError as e:
                print(f"✗ SMTP STARTTLS not supported by server {self.smtp_server}")
                print(f"   Try using port 465 with SMTP_SSL instead")
                print(f"   Error: {e}")
            except (ConnectionRefusedError, smtplib.SMTPServerDisconnected) as e:
                print(f"✗ Connection error to SMTP server {self.smtp_server}:{self.smtp_port}")
                print(f"   Server disconnected during login")
                if self.smtp_server == "smtp.qq.com":
                    print(f"   🔧 QQ Mail Troubleshooting:")
                    print(f"      1. Use Authorization Code (not regular password)")
                    print(f"      2. Get code from: mail.qq.com → Account → IMAP/SMTP")
                    print(f"      3. Update SENDER_PASSWORD in .env with the code")
                    print(f"      4. Run: python3 diagnose_email.py for detailed diagnosis")
                else:
                    print(f"   This might indicate ISP/firewall blocking or server issues")
            except smtplib.SMTPException as e:
                print(f"✗ SMTP error while sending email to {rcpt}: {e}")
                print(f"   SMTP Server: {self.smtp_server}:{self.smtp_port}")
            except socket.timeout:
                print(f"✗ Connection timeout to SMTP server: {self.smtp_server}:{self.smtp_port} when sending to {rcpt}")
                print(f"   This might indicate network/firewall/ISP issues or regional restrictions")
            except Exception as e:
                print(f"✗ Error sending email to {rcpt}: {e}")

        if any_success:
            return True
        else:
            return False
    
    def _send_email_via_smtp(self, sender_email, password, recipient, message):
        """Send email using configured SMTP settings"""
        return self._send_email_via_smtp_port(sender_email, password, recipient, message, self.smtp_port)
    
    def _send_email_via_smtp_port(self, sender_email, password, recipient, message, port):
        """Send email via SMTP with specified port"""
        if port == 465:
            print(f"  Connecting to {self.smtp_server}:{port} with SMTP_SSL...")
            server = smtplib.SMTP_SSL(self.smtp_server, port, timeout=10)
        else:
            print(f"  Connecting to {self.smtp_server}:{port} with SMTP+STARTTLS...")
            server = smtplib.SMTP(self.smtp_server, port, timeout=10)
        
        try:
            if port != 465:
                server.starttls()
            server.login(sender_email, password)
            server.sendmail(sender_email, recipient, message.as_string())
            return True
        finally:
            try:
                server.quit()
            except:
                try:
                    server.close()
                except:
                    pass
    
    def _create_text_content(self, post_count, posts_data):
        """Create plain text email content"""
        content = f"""
New Instagram Posts Detected!

Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Number of new posts: {post_count}

"""
        if posts_data:
            content += "Post Details:\n"
            content += "-" * 60 + "\n"
            for i, post in enumerate(posts_data, start=1):
                content += f"\nPost #{i}:\n"
                for key, value in post.items():
                    if key != '_id':
                        content += f"  {key}: {value}\n"
        
        content += f"\n\nRun 'python ig_autopost.py' to start posting these responses\n"
        return content
    
    def _create_html_content(self, post_count, posts_data):
        """Create HTML email content"""
        html = f"""
        <html>
            <body style="font-family: Arial, sans-serif; color: #333;">
                <div style="max-width: 600px; margin: 0 auto;">
                    <h1 style="color: #E4405F;">🔔 New Instagram Posts Detected!</h1>
                    
                    <p>
                        <strong>Time:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}<br>
                        <strong>Number of new posts:</strong> <span style="color: #E4405F; font-size: 18px;">{post_count}</span>
                    </p>
                    
                    <hr style="border: 1px solid #E4405F;">
        """
        
        if posts_data:
            html += "<h2>Post Details:</h2>"
            for i, post in enumerate(posts_data, start=1):
                html += f"""
                    <div style="background-color: #f5f5f5; padding: 15px; margin: 10px 0; border-left: 4px solid #E4405F;">
                        <h3 style="color: #E4405F; margin-top: 0;">Post #{i}</h3>
                        <ul style="list-style: none; padding: 0;">
                """
                for key, value in post.items():
                    if key != '_id':
                        html += f"<li><strong>{key}:</strong> {value}</li>"
                html += "</ul></div>"
        
        html += f"""
                    <hr style="border: 1px solid #E4405F;">
                    <p style="color: #666; font-size: 12px;">
                        <strong>Next Step:</strong> Run 'python ig_autopost.py' to start posting these responses
                    </p>
                </div>
            </body>
        </html>
        """
        
        return html
