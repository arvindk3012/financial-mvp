import smtplib
import ssl
import pandas as pd
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from email.mime.image import MIMEImage
import os
from typing import List, Optional, Dict, Any
import logging
from datetime import datetime
import plotly.graph_objects as go
import plotly.io as pio
from jinja2 import Template

logger = logging.getLogger(__name__)

class EmailService:
    """Service for sending financial reports via email"""
    
    def __init__(self):
        self.smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
        self.smtp_port = int(os.getenv('SMTP_PORT', '587'))
        self.smtp_username = os.getenv('SMTP_USERNAME')
        self.smtp_password = os.getenv('SMTP_PASSWORD')
        self.sender_email = os.getenv('SENDER_EMAIL', self.smtp_username)
        
    def send_analysis_report(
        self,
        recipient_emails: List[str],
        analysis_results: Dict[str, Any],
        attachments: Optional[List[Dict[str, Any]]] = None,
        subject: Optional[str] = None
    ) -> bool:
        """
        Send analysis report via email
        
        Args:
            recipient_emails: List of recipient email addresses
            analysis_results: Analysis results to include in email
            attachments: List of attachments (file_content, filename, mime_type)
            subject: Email subject (auto-generated if None)
        """
        try:
            # Create message
            msg = MIMEMultipart('mixed')
            
            # Set headers
            if not subject:
                subject = f"Financial Analysis Report - {datetime.now().strftime('%Y-%m-%d')}"
            
            msg['Subject'] = subject
            msg['From'] = self.sender_email
            msg['To'] = ', '.join(recipient_emails)
            
            # Create HTML body
            html_content = self._create_html_report(analysis_results)
            html_part = MIMEText(html_content, 'html')
            msg.attach(html_part)
            
            # Add attachments
            if attachments:
                for attachment in attachments:
                    self._add_attachment(
                        msg, 
                        attachment['content'], 
                        attachment['filename'],
                        attachment.get('mime_type', 'application/octet-stream')
                    )
            
            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port, timeout=30) as server:
                server.starttls(context=ssl.create_default_context())
                server.login(self.smtp_username, self.smtp_password)
                if server.send_message(msg):
                    return False
            
            logger.info("SMTP accepted the report")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False
    
    def _create_html_report(self, analysis_results: Dict[str, Any]) -> str:
        """Create HTML email template with analysis results"""
        
        template = Template("""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; }
                .container { max-width: 800px; margin: 0 auto; padding: 20px; }
                .header { background-color: #1f77b4; color: white; padding: 20px; text-align: center; }
                .section { margin: 20px 0; padding: 20px; background-color: #f8f9fa; border-radius: 5px; }
                .metric { display: inline-block; margin: 10px; padding: 15px; background-color: white; border-radius: 5px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
                .metric-value { font-size: 24px; font-weight: bold; color: #1f77b4; }
                .metric-label { color: #666; font-size: 14px; }
                table { width: 100%; border-collapse: collapse; margin: 10px 0; }
                th, td { padding: 10px; text-align: left; border-bottom: 1px solid #ddd; }
                th { background-color: #1f77b4; color: white; }
                .insight { padding: 10px; margin: 5px 0; background-color: #e8f4f8; border-left: 4px solid #1f77b4; }
                .footer { text-align: center; color: #666; font-size: 12px; margin-top: 30px; }
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Financial Analysis Report</h1>
                    <p>Generated on {{ report_date }}</p>
                </div>
                
                <div class="section">
                    <h2>Executive Summary</h2>
                    {% if summary %}
                    <div class="metric">
                        <div class="metric-value">${{ summary.total_revenue | round(2) }}</div>
                        <div class="metric-label">Total Revenue</div>
                    </div>
                    <div class="metric">
                        <div class="metric-value">${{ summary.total_expense | round(2) }}</div>
                        <div class="metric-label">Total Expense</div>
                    </div>
                    <div class="metric">
                        <div class="metric-value">${{ summary.net_profit | round(2) }}</div>
                        <div class="metric-label">Net Profit</div>
                    </div>
                    <div class="metric">
                        <div class="metric-value">{% if summary.profit_margin is none %}N/A{% else %}{{ summary.profit_margin | round(2) }}%{% endif %}</div>
                        <div class="metric-label">Profit Margin</div>
                    </div>
                    {% endif %}
                </div>
                
                {% if insights %}
                <div class="section">
                    <h2>Key Insights</h2>
                    {% for insight in insights %}
                    <div class="insight">{{ insight }}</div>
                    {% endfor %}
                </div>
                {% endif %}
                
                {% if top_performers %}
                <div class="section">
                    <h2>Top Performers</h2>
                    <table>
                        <tr>
                            <th>Category</th>
                            <th>Revenue</th>
                            <th>Profit</th>
                            <th>Margin %</th>
                        </tr>
                        {% for performer in top_performers %}
                        <tr>
                            <td>{{ performer.name }}</td>
                            <td>${{ performer.revenue | round(2) }}</td>
                            <td>${{ performer.profit | round(2) }}</td>
                            <td>{% if performer.margin is none or performer.margin != performer.margin %}N/A{% else %}{{ performer.margin | round(2) }}%{% endif %}</td>
                        </tr>
                        {% endfor %}
                    </table>
                </div>
                {% endif %}
                
                <div class="section">
                    <h2>Analysis Details</h2>
                    <p>{{ analysis_text | default('Detailed analysis is attached to this email.') }}</p>
                </div>
                
                <div class="footer">
                    <p>This is an automated report generated by Financial Data Analyzer</p>
                    <p>For questions or support, please contact your administrator</p>
                </div>
            </div>
        </body>
        </html>
        """, autoescape=True)
        
        # Prepare template data
        template_data = {
            'report_date': datetime.now().strftime('%B %d, %Y at %I:%M %p'),
            'summary': analysis_results.get('summary', {}),
            'insights': analysis_results.get('insights', []),
            'analysis_text': analysis_results.get('analysis', ''),
        }
        
        # Add top performers if available
        if 'by_factors' in analysis_results:
            top_performers = []
            for factor, data in analysis_results['by_factors'].items():
                if isinstance(data, pd.DataFrame) and len(data) > 0:
                    for _, row in data.head(3).iterrows():
                        top_performers.append({
                            'name': f"{factor}: {row[factor]}",
                            'revenue': row.get('revenue', 0),
                            'profit': row.get('profit', 0),
                            'margin': row.get('margin_%', 0)
                        })
            template_data['top_performers'] = top_performers[:5]
        
        return template.render(**template_data)
    
    def _add_attachment(self, msg: MIMEMultipart, content: bytes, filename: str, mime_type: str):
        """Add attachment to email"""
        if mime_type.startswith('image/'):
            part = MIMEImage(content)
        else:
            part = MIMEApplication(content)
            part.set_type(mime_type)
        
        part['Content-Disposition'] = f'attachment; filename="{filename}"'
        msg.attach(part)
    
    def schedule_report(
        self,
        recipient_emails: List[str],
        report_config: Dict[str, Any],
        frequency: str = 'daily'  # daily, weekly, monthly
    ) -> bool:
        """
        Schedule automated reports (requires additional scheduler setup)
        
        Args:
            recipient_emails: List of recipients
            report_config: Configuration for report generation
            frequency: How often to send reports
        """
        # This would integrate with a task scheduler like Celery or APScheduler
        # For now, just log the configuration
        logger.warning("Use services.delivery.schedule for approved one-time deliveries")
        return False
    
    def create_chart_image(self, fig: go.Figure) -> bytes:
        """Convert Plotly figure to image bytes for email attachment"""
        return pio.to_image(fig, format='png', width=800, height=600)
    
    def test_connection(self) -> bool:
        """Test SMTP connection"""
        try:
            with smtplib.SMTP(self.smtp_server, self.smtp_port, timeout=30) as server:
                server.starttls(context=ssl.create_default_context())
                server.login(self.smtp_username, self.smtp_password)
            logger.info("SMTP connection test successful")
            return True
        except Exception as e:
            logger.error(f"SMTP connection test failed: {e}")
            return False
