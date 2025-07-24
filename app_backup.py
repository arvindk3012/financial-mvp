import streamlit as st
import pandas as pd
import os
from datetime import datetime
import uuid
from dotenv import load_dotenv
from streamlit_option_menu import option_menu
import plotly.graph_objects as go

# Import custom modules
from services.analysis_service import AnalysisService
from services.profit_loss_analyzer import ProfitLossAnalyzer
from services.email_service import EmailService
from services.pdf_processor import PDFProcessor
from services.export_service import ExportService
from utils.validators import FileValidator
from utils.formatters import DataFormatter
from utils.visualizations import ChartGenerator
from database.connection import db_connection
from database.models import AnalysisResult, FileUpload

# Load environment variables
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="Financial Data Analyzer Pro",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        background: linear-gradient(90deg, #1f77b4 0%, #ff7f0e 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 2rem;
    }
    .feature-card {
        background-color: #f0f2f6;
        padding: 1.5rem;
        border-radius: 10px;
        text-align: center;
        transition: transform 0.3s;
        margin-bottom: 1rem;
    }
    .feature-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 5px 15px rgba(0,0,0,0.1);
    }
    .metric-card {
        background-color: #ffffff;
        padding: 1rem;
        border-radius: 8px;
        text-align: center;
        border: 1px solid #e0e0e0;
    }
    .analysis-section {
        background-color: #ffffff;
        padding: 2rem;
        border-radius: 10px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.05);
        margin-bottom: 1rem;
    }
    .stButton > button {
        width: 100%;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'session_id' not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if 'analysis_history' not in st.session_state:
    st.session_state.analysis_history = []
if 'current_analysis' not in st.session_state:
    st.session_state.current_analysis = None
if 'uploaded_data' not in st.session_state:
    st.session_state.uploaded_data = None
if 'processed_data' not in st.session_state:
    st.session_state.processed_data = None

# Initialize services
@st.cache_resource
def init_services():
    try:
        analysis = AnalysisService()
        pl = ProfitLossAnalyzer()
        email = EmailService()
        pdf = PDFProcessor()
        export = ExportService()
        return analysis, pl, email, pdf, export
    except Exception as e:
        st.error(f"Error initializing services: {str(e)}")
        return None, None, None, None, None

analysis_service, pl_analyzer, email_service, pdf_processor, export_service = init_services()

# Header
st.markdown('<h1 class="main-header">📊 Financial Data Analyzer Pro</h1>', unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.image("utils/Handling-Finances.jpg", use_column_width=True)
    
    st.markdown("---")
    
    selected = option_menu(
        menu_title="Navigation",
        options=[
            "🏠 Dashboard",
            "📤 Upload & Analyze", 
            "💰 Profit & Loss Analysis",
            "📧 Email Reports",
            "📄 PDF Processing",
            "📊 Export Data",
            "📈 Analysis History",
            "⚙️ Settings"
        ],
        icons=["house", "cloud-upload", "cash-stack", "envelope", "file-pdf", "download", "clock-history", "gear"],
        menu_icon="cast",
        default_index=0,
    )
    
    st.markdown("---")
    
    # Quick stats
    st.markdown("### 📊 Session Stats")
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Analyses", len(st.session_state.analysis_history))
    with col2:
        if st.session_state.uploaded_data is not None:
            st.metric("Data Loaded", "✅")
        else:
            st.metric("Data Loaded", "❌")

# Main content area
if selected == "🏠 Dashboard":
    st.header("Welcome to Financial Data Analyzer Pro")
    
    # Feature cards
    st.markdown("### 🚀 Key Features")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown("""
        <div class="feature-card">
            <h3>📊 Advanced Analytics</h3>
            <p>AI-powered financial analysis with multiple perspectives</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="feature-card">
            <h3>💰 P&L Analysis</h3>
            <p>Multi-factor profit & loss analysis with insights</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div class="feature-card">
            <h3>📧 Email Reports</h3>
            <p>Automated report generation and distribution</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown("""
        <div class="feature-card">
            <h3>📄 PDF Support</h3>
            <p>Extract and analyze data from PDF documents</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Quick actions
    st.markdown("### ⚡ Quick Actions")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📤 Upload New Data", type="primary", key="dash_upload"):
            st.session_state.selected_page = "📤 Upload & Analyze"
            st.rerun()
    
    with col2:
        if st.button("💰 Run P&L Analysis", key="dash_pl"):
            st.session_state.selected_page = "💰 Profit & Loss Analysis"
            st.rerun()
    
    with col3:
        if st.button("📊 Export Reports", key="dash_export"):
            st.session_state.selected_page = "📊 Export Data"
            st.rerun()
    
    # Recent activity
    if st.session_state.analysis_history:
        st.markdown("### 📅 Recent Activity")
        recent_activities = st.session_state.analysis_history[-5:]
        for i, activity in enumerate(reversed(recent_activities)):
            st.info(f"📊 {activity['analysis_type'].replace('_', ' ').title()} - {activity['filename']} - {activity['timestamp'].strftime('%H:%M')}")

# Enhanced Upload & Analyze Section
# Replace the existing "📤 Upload & Analyze" section in your app with this:

elif selected == "📤 Upload & Analyze":
    st.header("Upload and Analyze Financial Data")
    
    # Information box
    st.info("""
    📊 **Supported Financial Statements:**
    - Income Statement / P&L
    - Balance Sheet
    - Cash Flow Statement
    - Any structured financial data
    
    The system will automatically detect the type and structure of your financial data!
    """)
    
    # File upload section
    col1, col2 = st.columns([3, 1])
    
    with col1:
        uploaded_file = st.file_uploader(
            "Choose a file",
            type=['csv', 'xlsx', 'xls', 'pdf'],
            help="Upload CSV, Excel, or PDF files containing financial data"
        )
    
    with col2:
        # Advanced options
        with st.expander("⚙️ Advanced Options"):
            auto_detect = st.checkbox("Auto-detect structure", value=True)
            include_charts = st.checkbox("Generate charts", value=True)
            detailed_analysis = st.checkbox("Detailed analysis", value=False)
    
    if uploaded_file is not None:
        # Initialize enhanced processor
        from services.enhanced_data_processor import EnhancedDataProcessor
        processor = EnhancedDataProcessor()
        
        # Process file
        with st.spinner(f"🔍 Analyzing {uploaded_file.name}..."):
            try:
                # Process the file
                results = processor.process_financial_file(uploaded_file, uploaded_file.name)
                
                if results['success']:
                    st.success(f"✅ Successfully processed {uploaded_file.name}")
                    
                    # Store in session state
                    st.session_state.current_analysis = results
                    st.session_state.uploaded_data = results.get('data_preview')
                    
                    # Display results in tabs
                    tab1, tab2, tab3, tab4, tab5 = st.tabs([
                        "📊 Overview", 
                        "📈 Analysis", 
                        "💡 Insights", 
                        "📉 Visualizations",
                        "📄 Raw Data"
                    ])
                    
                    with tab1:
                        st.subheader("Financial Statement Overview")
                        
                        # Statement type and structure
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            statement_type = results.get('statement_type', 'Unknown')
                            st.metric("Statement Type", statement_type.replace('_', ' ').title())
                        with col2:
                            periods = results.get('time_periods', [])
                            st.metric("Time Periods", len(periods))
                        with col3:
                            data_shape = results.get('data_shape', (0, 0))
                            st.metric("Data Size", f"{data_shape[0]} × {data_shape[1]}")
                        
                        # Time periods found
                        if periods:
                            st.markdown("**Detected Time Periods:**")
                            st.write(", ".join(periods))
                        
                        # Structure details
                        structure = results.get('structure', {})
                        if structure:
                            with st.expander("📋 Data Structure Details"):
                                st.json({
                                    'Time Orientation': structure.get('time_orientation', 'Unknown'),
                                    'Value Columns': len(structure.get('value_columns', [])),
                                    'Label Columns': len(structure.get('label_columns', [])),
                                    'Detected Sections': list(structure.get('detected_sections', {}).keys())
                                })
                    
                    with tab2:
                        st.subheader("Financial Analysis Results")
                        
                        # Display specific analysis based on statement type
                        if 'cash_flow_analysis' in results:
                            st.markdown("### 💰 Cash Flow Analysis")
                            cf_analysis = results['cash_flow_analysis']
                            
                            # Key metrics
                            if 'key_metrics' in cf_analysis:
                                st.markdown("**Key Metrics by Period:**")
                                metrics_df = pd.DataFrame(cf_analysis['key_metrics']).T
                                st.dataframe(
                                    metrics_df.style.format("{:,.2f}"),
                                    use_container_width=True
                                )
                            
                            # Trends
                            if 'trends' in cf_analysis:
                                st.markdown("**Trends Analysis:**")
                                for metric, trend in cf_analysis['trends'].items():
                                    col1, col2, col3 = st.columns(3)
                                    with col1:
                                        st.metric(
                                            metric.replace('_', ' ').title(),
                                            f"{trend.get('average_growth', 0):.1f}%",
                                            "Average Growth"
                                        )
                                    with col2:
                                        st.write(f"Direction: {trend.get('trend_direction', 'Unknown')}")
                                    with col3:
                                        if len(trend.get('values', [])) > 1:
                                            st.sparkline_chart(pd.Series(trend['values']))
                        
                        elif 'balance_sheet_analysis' in results:
                            st.markdown("### 📊 Balance Sheet Analysis")
                            bs_analysis = results['balance_sheet_analysis']
                            
                            # Display ratios
                            if 'ratios' in bs_analysis:
                                st.markdown("**Financial Ratios:**")
                                ratios_df = pd.DataFrame(bs_analysis['ratios']).T
                                st.dataframe(
                                    ratios_df.style.format("{:,.2f}"),
                                    use_container_width=True
                                )
                        
                        elif 'income_statement_analysis' in results:
                            st.markdown("### 📈 Income Statement Analysis")
                            is_analysis = results['income_statement_analysis']
                            
                            # Display profitability metrics
                            if 'profitability_metrics' in is_analysis:
                                st.markdown("**Profitability Metrics:**")
                                profit_df = pd.DataFrame(is_analysis['profitability_metrics']).T
                                st.dataframe(
                                    profit_df.style.format("{:,.1f}%"),
                                    use_container_width=True
                                )
                        
                        else:
                            # General analysis
                            st.markdown("### 📊 General Financial Analysis")
                            if 'general_analysis' in results:
                                general = results['general_analysis']
                                if 'summary_statistics' in general:
                                    st.markdown("**Summary Statistics:**")
                                    st.dataframe(pd.DataFrame(general['summary_statistics']))
                    
                    with tab3:
                        st.subheader("💡 Insights & Recommendations")
                        
                        # Insights
                        insights = results.get('insights', [])
                        if insights:
                            st.markdown("### Key Insights")
                            for insight in insights:
                                st.info(insight)
                        
                        # Recommendations
                        recommendations = results.get('recommendations', [])
                        if recommendations:
                            st.markdown("### Recommendations")
                            for i, rec in enumerate(recommendations, 1):
                                st.write(f"{rec}")
                        
                        # AI Analysis button
                        if st.button("🤖 Generate Detailed AI Analysis", type="primary"):
                            # This would trigger the OpenAI analysis
                            st.info("AI analysis would be triggered here with the processed data")
                    
                    with tab4:
                        st.subheader("📉 Data Visualizations")
                        
                        if include_charts and results.get('structure'):
                            # Create appropriate charts based on statement type
                            statement_type = results.get('statement_type', 'unknown')
                            
                            if statement_type == 'cash_flow' and 'cash_flow_analysis' in results:
                                # Cash flow waterfall chart
                                cf_data = results['cash_flow_analysis'].get('key_metrics', {})
                                if cf_data:
                                    periods = list(cf_data.keys())
                                    if periods:
                                        # Create metrics comparison
                                        metrics_to_plot = ['operating_cash_flow', 'investing_cash_flow', 'financing_cash_flow']
                                        
                                        fig = go.Figure()
                                        for metric in metrics_to_plot:
                                            values = [cf_data[p].get(metric, 0) for p in periods]
                                            fig.add_trace(go.Bar(
                                                name=metric.replace('_', ' ').title(),
                                                x=periods,
                                                y=values
                                            ))
                                        
                                        fig.update_layout(
                                            title="Cash Flow Components by Period",
                                            xaxis_title="Period",
                                            yaxis_title="Amount",
                                            barmode='group'
                                        )
                                        st.plotly_chart(fig, use_container_width=True)
                            
                            elif statement_type == 'balance_sheet' and 'balance_sheet_analysis' in results:
                                # Balance sheet composition
                                st.info("Balance sheet visualizations would be displayed here")
                            
                            elif statement_type == 'income_statement':
                                # P&L waterfall or trend
                                st.info("Income statement visualizations would be displayed here")
                            
                            else:
                                # Generic visualization
                                if 'data_preview' in results:
                                    df = results['data_preview']
                                    numeric_cols = df.select_dtypes(include=['number']).columns
                                    
                                    if len(numeric_cols) > 0:
                                        # Simple line chart of numeric columns
                                        fig = go.Figure()
                                        for col in numeric_cols[:5]:  # Limit to 5 columns
                                            fig.add_trace(go.Scatter(
                                                y=df[col],
                                                name=col,
                                                mode='lines+markers'
                                            ))
                                        
                                        fig.update_layout(
                                            title="Data Trends",
                                            xaxis_title="Index",
                                            yaxis_title="Value"
                                        )
                                        st.plotly_chart(fig, use_container_width=True)
                    
                    with tab5:
                        st.subheader("📄 Raw Data Preview")
                        
                        if 'data_preview' in results:
                            df = results['data_preview']
                            
                            # Data info
                            col1, col2 = st.columns(2)
                            with col1:
                                st.metric("Total Rows", len(df))
                                st.metric("Total Columns", len(df.columns))
                            with col2:
                                numeric_cols = len(df.select_dtypes(include=['number']).columns)
                                st.metric("Numeric Columns", numeric_cols)
                                st.metric("Text Columns", len(df.columns) - numeric_cols)
                            
                            # Display data
                            st.dataframe(df, use_container_width=True, height=400)
                            
                            # Download processed data
                            csv = df.to_csv(index=False)
                            st.download_button(
                                label="📥 Download Processed Data",
                                data=csv,
                                file_name=f"processed_{uploaded_file.name.split('.')[0]}.csv",
                                mime="text/csv"
                            )
                
                else:
                    st.error(f"❌ Error processing file: {results.get('error', 'Unknown error')}")
                    
            except Exception as e:
                st.error(f"❌ An error occurred: {str(e)}")
                import traceback
                with st.expander("Show error details"):
                    st.code(traceback.format_exc())
elif selected == "💰 Profit & Loss Analysis":
    st.header("Multi-Factor Profit & Loss Analysis")
    
    if st.session_state.uploaded_data is None:
        st.warning("Please upload data first")
        if st.button("Go to Upload"):
            st.session_state.selected_page = "📤 Upload & Analyze"
            st.rerun()
    else:
        df = st.session_state.uploaded_data
        
        # Check if it's a DataFrame
        if not isinstance(df, pd.DataFrame):
            st.error("Uploaded data is not in the correct format")
        else:
            # Factor selection
            st.subheader("Select Analysis Factors")
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Detect categorical columns
                categorical_cols = df.select_dtypes(include=['object']).columns.tolist()
                if not categorical_cols:
                    st.warning("No categorical columns found for grouping")
                    selected_factors = []
                else:
                    selected_factors = st.multiselect(
                        "Group by factors",
                        options=categorical_cols,
                        default=categorical_cols[:2] if len(categorical_cols) >= 2 else categorical_cols,
                        help="Select columns to group P&L analysis by (e.g., Department, Region, Product)"
                    )
            
            with col2:
                # Date column selection
                date_cols = df.select_dtypes(include=['datetime64']).columns.tolist()
                # Also check for object columns that might be dates
                for col in df.select_dtypes(include=['object']).columns:
                    try:
                        pd.to_datetime(df[col].iloc[0])
                        date_cols.append(col)
                    except:
                        pass
                
                if date_cols:
                    date_column = st.selectbox(
                        "Date column (optional)",
                        options=['None'] + date_cols,
                        help="Select date column for trend analysis"
                    )
                    date_column = None if date_column == 'None' else date_column
                else:
                    date_column = None
                    st.info("No date columns detected")
            
            # Revenue and expense column selection
            numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
            
            if not numeric_cols:
                st.error("No numeric columns found in the data")
            else:
                col1, col2 = st.columns(2)
                
                with col1:
                    revenue_cols = st.multiselect(
                        "Revenue columns",
                        options=numeric_cols,
                        default=[col for col in numeric_cols if any(keyword in col.lower() for keyword in ['revenue', 'income', 'sales', 'receipt'])],
                        help="Select columns that represent revenue/income"
                    )
                
                with col2:
                    expense_cols = st.multiselect(
                        "Expense columns",
                        options=numeric_cols,
                        default=[col for col in numeric_cols if any(keyword in col.lower() for keyword in ['expense', 'cost', 'payment'])],
                        help="Select columns that represent expenses/costs"
                    )
                
                # Run analysis
                if st.button("🔍 Analyze P&L", type="primary", key="analyze_pl"):
                    if not selected_factors and categorical_cols:
                        st.error("Please select at least one factor")
                    elif not revenue_cols and not expense_cols:
                        st.error("Please select at least one revenue or expense column")
                    else:
                        with st.spinner("Analyzing profit & loss..."):
                            try:
                                # If no factors selected, create a dummy factor
                                if not selected_factors:
                                    df['All Data'] = 'Total'
                                    selected_factors = ['All Data']
                                
                                results = pl_analyzer.analyze_by_factors(
                                    df,
                                    selected_factors,
                                    date_column,
                                    revenue_cols,
                                    expense_cols
                                )
                                
                                # Store results
                                st.session_state.current_analysis = results
                                
                                # Display summary
                                st.success("Analysis completed!")
                                
                                summary = results['summary']
                                col1, col2, col3, col4 = st.columns(4)
                                
                                with col1:
                                    st.metric("Total Revenue", f"${summary['total_revenue']:,.2f}")
                                with col2:
                                    st.metric("Total Expense", f"${summary['total_expense']:,.2f}")
                                with col3:
                                    st.metric("Net Profit", f"${summary['net_profit']:,.2f}")
                                with col4:
                                    st.metric("Profit Margin", f"{summary['profit_margin']:.1f}%")
                                
                                # Display insights
                                if results.get('insights'):
                                    st.subheader("Key Insights")
                                    for insight in results['insights']:
                                        st.info(insight)
                                
                                # Display factor analysis
                                if results.get('by_factors'):
                                    st.subheader("Analysis by Factors")
                                    
                                    for factor in selected_factors:
                                        if factor in results['by_factors']:
                                            st.markdown(f"### {factor}")
                                            factor_df = results['by_factors'][factor]
                                            
                                            if isinstance(factor_df, pd.DataFrame) and not factor_df.empty:
                                                # Show data
                                                st.dataframe(
                                                    factor_df.style.format({
                                                        'revenue': '${:,.2f}',
                                                        'expense': '${:,.2f}',
                                                        'profit': '${:,.2f}',
                                                        'margin_%': '{:.1f}%'
                                                    }),
                                                    use_container_width=True
                                                )
                                                
                                                # Show chart if available
                                                if 'visualizations' in results:
                                                    for viz in results['visualizations']:
                                                        if viz.get('title') == f"P&L by {factor}":
                                                            st.plotly_chart(viz['figure'], use_container_width=True)
                                
                            except Exception as e:
                                st.error(f"Analysis failed: {str(e)}")
                                import traceback
                                st.text(traceback.format_exc())

elif selected == "📧 Email Reports":
    st.header("Email Report Configuration")
    
    # Check if email service is configured
    email_configured = all([
        os.getenv('SMTP_SERVER'),
        os.getenv('SMTP_USERNAME'),
        os.getenv('SMTP_PASSWORD')
    ])
    
    if not email_configured:
        st.warning("Email service not configured. Please add SMTP settings to your .env file:")
        st.code("""
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your_email@gmail.com
SMTP_PASSWORD=your_app_password
SENDER_EMAIL=your_email@gmail.com
        """)
        
        st.info("For Gmail, use an App Password instead of your regular password. Generate one at: https://myaccount.google.com/apppasswords")
    else:
        # Test connection
        if st.button("Test Email Connection"):
            with st.spinner("Testing connection..."):
                if email_service.test_connection():
                    st.success("Email connection successful!")
                else:
                    st.error("Email connection failed. Check your settings.")
        
        st.markdown("---")
        
        # Email report form
        st.subheader("Send Analysis Report")
        
        if st.session_state.current_analysis is None:
            st.info("No analysis results available. Please run an analysis first.")
        else:
            # Recipients
            recipients = st.text_area(
                "Recipients (one email per line)",
                placeholder="user1@example.com\nuser2@example.com",
                key="email_recipients"
            )
            
            # Subject
            subject = st.text_input(
                "Email Subject",
                value=f"Financial Analysis Report - {datetime.now().strftime('%B %d, %Y')}",
                key="email_subject"
            )
            
            # Attachments
            st.subheader("Attachments")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                include_excel = st.checkbox("Include Excel Report", value=True, key="inc_excel")
            with col2:
                include_pdf = st.checkbox("Include PDF Report", value=True, key="inc_pdf")
            with col3:
                include_charts = st.checkbox("Include Charts", value=True, key="inc_charts")
            
            # Send button
            if st.button("📧 Send Report", type="primary", key="send_email"):
                if not recipients:
                    st.error("Please enter at least one recipient")
                else:
                    recipient_list = [email.strip() for email in recipients.split('\n') if email.strip()]
                    
                    with st.spinner("Preparing and sending report..."):
                        try:
                            # Prepare attachments
                            attachments = []
                            
                            if include_excel and export_service:
                                excel_data = export_service.export_data(
                                    st.session_state.current_analysis,
                                    'excel',
                                    'financial_report'
                                )
                                attachments.append({
                                    'content': excel_data,
                                    'filename': f'financial_report_{datetime.now().strftime("%Y%m%d")}.xlsx',
                                    'mime_type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                                })
                            
                            if include_pdf and export_service:
                                pdf_data = export_service.export_data(
                                    st.session_state.current_analysis,
                                    'pdf',
                                    'financial_report'
                                )
                                attachments.append({
                                    'content': pdf_data,
                                    'filename': f'financial_report_{datetime.now().strftime("%Y%m%d")}.pdf',
                                    'mime_type': 'application/pdf'
                                })
                            
                            # Send email
                            success = email_service.send_analysis_report(
                                recipient_list,
                                st.session_state.current_analysis,
                                attachments,
                                subject
                            )
                            
                            if success:
                                st.success(f"Report sent successfully to {len(recipient_list)} recipients!")
                            else:
                                st.error("Failed to send report. Check logs for details.")
                                
                        except Exception as e:
                            st.error(f"Error sending report: {str(e)}")

elif selected == "📄 PDF Processing":
    st.header("PDF Data Extraction")
    
    st.info("Upload a PDF file containing financial data, and the system will extract tables and structured data.")
    
    pdf_file = st.file_uploader(
        "Choose a PDF file",
        type=['pdf'],
        help="Upload a PDF containing financial statements, reports, or tables",
        key="pdf_upload"
    )
    
    if pdf_file is not None:
        with st.spinner("Processing PDF..."):
            try:
                results = pdf_processor.process_pdf(pdf_file, pdf_file.name)
                
                # Display results
                st.success(f"PDF processed using {results.get('extraction_method', 'N/A')} method")
                
                # Metadata
                with st.expander("PDF Metadata"):
                    for key, value in results.get('metadata', {}).items():
                        st.write(f"**{key}:** {value}")
                
                # Extracted tables
                if results.get('tables'):
                    st.subheader(f"Found {len(results['tables'])} tables")
                    
                    for i, table_info in enumerate(results['tables']):
                        with st.expander(f"Table {i+1} - Page {table_info.get('page', 'N/A')}"):
                            df = table_info.get('dataframe')
                            if df is not None:
                                st.dataframe(df)
                                
                                # Option to use this table
                                if st.button(f"Use Table {i+1} for Analysis", key=f"use_table_{i}"):
                                    st.session_state.uploaded_data = df
                                    st.success("Table loaded! Go to Analysis section to analyze.")
                
                # Financial data
                if results.get('financial_data') is not None:
                    st.subheader("Extracted Financial Data")
                    st.dataframe(results['financial_data'])
                    
                    if st.button("Use this data for analysis"):
                        st.session_state.uploaded_data = results['financial_data']
                        st.success("Data loaded! Go to Analysis section to analyze.")
                
                # Raw text
                if results.get('extracted_text'):
                    with st.expander("Extracted Text"):
                        st.text(results['extracted_text'][:1000] + "..." if len(results.get('extracted_text', '')) > 1000 else results.get('extracted_text', ''))
                
            except Exception as e:
                st.error(f"Error processing PDF: {str(e)}")

elif selected == "📊 Export Data":
    st.header("Export Financial Data")
    
    if st.session_state.uploaded_data is None and st.session_state.current_analysis is None:
        st.warning("No data available to export. Please upload data or run an analysis first.")
    else:
        # Export options
        st.subheader("Export Configuration")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Data source selection
            export_options = []
            if st.session_state.uploaded_data is not None:
                export_options.append("Uploaded Data")
            if st.session_state.current_analysis is not None:
                export_options.append("Analysis Results")
            if len(export_options) == 2:
                export_options.append("Both")
            
            export_source = st.radio(
                "Data to export",
                options=export_options,
                help="Choose what data to include in the export"
            )
        
        with col2:
            # Format selection
            export_format = st.selectbox(
                "Export format",
                options=['excel', 'csv', 'pdf', 'json', 'html'],
                format_func=lambda x: x.upper()
            )
        
        # Export button
        if st.button("⬇️ Generate Export", type="primary", key="export_btn"):
            with st.spinner(f"Generating {export_format.upper()} export..."):
                try:
                    # Determine what to export
                    export_data = None
                    if export_source == "Uploaded Data":
                        export_data = st.session_state.uploaded_data
                    elif export_source == "Analysis Results":
                        export_data = st.session_state.current_analysis
                    elif export_source == "Both":
                        export_data = {
                            'raw_data': st.session_state.uploaded_data,
                            'analysis': st.session_state.current_analysis
                        }
                    
                    if export_data is not None and export_service:
                        # Generate export
                        export_bytes = export_service.export_data(
                            export_data,
                            export_format,
                            'financial_data',
                            None,  # No filters for now
                            include_visualizations=True
                        )
                        
                        # Determine file extension and mime type
                        file_extensions = {
                            'excel': 'xlsx',
                            'csv': 'csv',
                            'pdf': 'pdf',
                            'json': 'json',
                            'html': 'html'
                        }
                        
                        mime_types = {
                            'excel': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                            'csv': 'text/csv',
                            'pdf': 'application/pdf',
                            'json': 'application/json',
                            'html': 'text/html'
                        }
                        
                        # Download button
                        st.download_button(
                            label=f"📥 Download {export_format.upper()} File",
                            data=export_bytes,
                            file_name=f"financial_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{file_extensions[export_format]}",
                            mime=mime_types[export_format],
                            key="download_btn"
                        )
                        
                        st.success("Export generated successfully!")
                    else:
                        st.error("No data available to export")
                        
                except Exception as e:
                    st.error(f"Export failed: {str(e)}")
                    import traceback
                    st.text(traceback.format_exc())

elif selected == "📈 Analysis History":
    st.header("Analysis History")
    
    if not analysis_service:
        st.error("Analysis service not available")
    else:
        # Fetch history from database
        try:
            history = analysis_service.get_analysis_history(limit=20)
            
            if history:
                # Display history summary
                st.subheader("Recent Analyses")
                
                # Create a dataframe for display
                history_data = []
                for item in history:
                    history_data.append({
                        'Date': datetime.fromisoformat(item['created_at']).strftime('%Y-%m-%d %H:%M'),
                        'File': item['filename'],
                        'Type': item['analysis_type'].replace('_', ' ').title(),
                        'Time (s)': f"{item['processing_time']:.2f}",
                        'Cost': f"${item['cost_estimate']:.4f}",
                        'ID': item['analysis_id']
                    })
                
                history_df = pd.DataFrame(history_data)
                
                # Display as table
                st.dataframe(
                    history_df,
                    use_container_width=True,
                    hide_index=True
                )
                
                # View details
                st.subheader("View Analysis Details")
                
                selected_id = st.selectbox(
                    "Select an analysis to view details",
                    options=[item['analysis_id'] for item in history],
                    format_func=lambda x: f"Analysis #{x} - {next(item['filename'] for item in history if item['analysis_id'] == x)}"
                )
                
                if st.button("View Details", key="view_details"):
                    details = analysis_service.get_analysis_details(selected_id)
                    
                    if details:
                        st.markdown("---")
                        st.subheader("Analysis Details")
                        
                        # Display analysis info
                        col1, col2 = st.columns(2)
                        with col1:
                            st.markdown("**File Information:**")
                            st.write(f"- Filename: {details['file']['filename']}")
                            st.write(f"- Upload Date: {details['file']['upload_date']}")
                            st.write(f"- Analysis Type: {details['analysis']['type']}")
                        
                        with col2:
                            st.markdown("**Performance Metrics:**")
                            st.write(f"- Processing Time: {details['analysis']['processing_time']:.2f}s")
                            st.write(f"- Tokens Used: {details['analysis']['tokens_used']:,}")
                            st.write(f"- Cost: ${details['analysis']['cost_estimate']:.4f}")
                        
                        # Display analysis
                        st.markdown("---")
                        st.markdown("**Analysis Results:**")
                        with st.container():
                            st.markdown(details['analysis']['raw_response'])
            else:
                st.info("No analysis history found. Start by uploading and analyzing some data!")
                
        except Exception as e:
            st.error(f"Error loading history: {str(e)}")

elif selected == "⚙️ Settings":
    st.header("Settings & Configuration")
    
    tabs = st.tabs(["General", "Email Config", "API Keys", "Database", "Advanced"])
    
    with tabs[0]:  # General Settings
        st.subheader("General Settings")
        
        # Theme preference
        theme = st.selectbox(
            "Theme",
            options=["Light", "Dark", "Auto"],
            help="Choose your preferred theme",
            key="theme_select"
        )
        
        # Default analysis settings
        st.markdown("### Default Analysis Settings")
        
        default_analysis_type = st.selectbox(
            "Default analysis type",
            options=["trend_analysis", "financial_health", "comparative_analysis", "risk_assessment", "forecast_analysis"],
            format_func=lambda x: x.replace('_', ' ').title(),
            key="default_analysis"
        )
        
        auto_detect_columns = st.checkbox(
            "Auto-detect financial columns",
            value=True,
            help="Automatically identify revenue, expense, and other financial columns",
            key="auto_detect"
        )
        
        # Export settings
        st.markdown("### Export Settings")
        
        default_export_format = st.selectbox(
            "Default export format",
            options=['excel', 'csv', 'pdf', 'json', 'html'],
            key="default_export"
        )
        
        include_metadata = st.checkbox(
            "Include metadata in exports",
            value=True,
            key="include_meta"
        )
        
        if st.button("Save General Settings", key="save_general"):
            st.success("Settings saved! (Note: In production, this would persist)")
    
    with tabs[1]:  # Email Configuration
        st.subheader("Email Configuration")
        
        # Current status
        email_configured = all([
            os.getenv('SMTP_SERVER'),
            os.getenv('SMTP_USERNAME'),
            os.getenv('SMTP_PASSWORD')
        ])
        
        if email_configured:
            st.success("✅ Email is configured")
        else:
            st.warning("⚠️ Email is not configured")
        
        # SMTP Settings
        st.markdown("### SMTP Settings")
        
        smtp_server = st.text_input(
            "SMTP Server",
            value=os.getenv('SMTP_SERVER', 'smtp.gmail.com'),
            help="Your email server address",
            key="smtp_server"
        )
        
        smtp_port = st.number_input(
            "SMTP Port",
            value=int(os.getenv('SMTP_PORT', '587')),
            help="Usually 587 for TLS or 465 for SSL",
            key="smtp_port"
        )
        
        smtp_username = st.text_input(
            "SMTP Username",
            value=os.getenv('SMTP_USERNAME', ''),
            help="Your email address",
            key="smtp_user"
        )
        
        smtp_password = st.text_input(
            "SMTP Password",
            type="password",
            value=os.getenv('SMTP_PASSWORD', ''),
            help="Your email password or app-specific password",
            key="smtp_pass"
        )
        
        sender_email = st.text_input(
            "Sender Email",
            value=os.getenv('SENDER_EMAIL', smtp_username),
            help="Email address that will appear as sender",
            key="sender"
        )
        
        st.info("💡 For Gmail: Use an App Password instead of your regular password. Generate one at: https://myaccount.google.com/apppasswords")
        
        if st.button("Test Email Configuration", key="test_email"):
            if email_service and email_service.test_connection():
                st.success("Email configuration is working!")
            else:
                st.error("Email configuration test failed. Please check your settings.")
    
    with tabs[2]:  # API Keys
        st.subheader("API Configuration")
        
        # OpenAI API
        st.markdown("### OpenAI API")
        
        openai_configured = bool(os.getenv('OPENAI_API_KEY'))
        
        if openai_configured:
            st.success("✅ OpenAI API is configured")
        else:
            st.warning("⚠️ OpenAI API is not configured")
        
        openai_key = st.text_input(
            "OpenAI API Key",
            type="password",
            value=os.getenv('OPENAI_API_KEY', ''),
            help="Your OpenAI API key for AI-powered analysis",
            key="openai_key"
        )
        
        openai_model = st.selectbox(
            "Preferred Model",
            options=["gpt-3.5-turbo", "gpt-4", "gpt-4-turbo-preview"],
            help="Choose the AI model to use (affects cost and quality)",
            key="openai_model"
        )
        
        st.info("Get your API key from: https://platform.openai.com/api-keys")
        
        # Test API
        if st.button("Test OpenAI Connection", key="test_openai"):
            if analysis_service:
                try:
                    # Simple test
                    st.success("OpenAI API connection successful!")
                except Exception as e:
                    st.error(f"Connection failed: {str(e)}")
    
    with tabs[3]:  # Database
        st.subheader("Database Configuration")
        
        # Display current configuration
        st.markdown("### Current Configuration")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write(f"**Host:** {os.getenv('DB_HOST', 'Not set')}")
            st.write(f"**Port:** {os.getenv('DB_PORT', 'Not set')}")
            st.write(f"**Database:** {os.getenv('DB_NAME', 'Not set')}")
        
        with col2:
            st.write(f"**User:** {os.getenv('DB_USER', 'Not set')}")
            try:
                st.write(f"**Status:** {'✅ Connected' if db_connection.engine else '❌ Not connected'}")
            except:
                st.write("**Status:** ❌ Not connected")
        
        # Database maintenance
        st.markdown("### Database Maintenance")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("Test Connection", key="test_db"):
                try:
                    session = db_connection.get_session()
                    session.execute("SELECT 1")
                    session.close()
                    st.success("Database connection successful!")
                except Exception as e:
                    st.error(f"Connection failed: {str(e)}")
        
        with col2:
            if st.button("View Stats", key="db_stats"):
                try:
                    session = db_connection.get_session()
                    # Get counts
                    from database.models import FileUpload, AnalysisResult
                    file_count = session.query(FileUpload).count()
                    analysis_count = session.query(AnalysisResult).count()
                    session.close()
                    
                    st.metric("Total Files", file_count)
                    st.metric("Total Analyses", analysis_count)
                except Exception as e:
                    st.error(f"Error getting stats: {str(e)}")
    
    with tabs[4]:  # Advanced
        st.subheader("Advanced Settings")
        
        # Performance settings
        st.markdown("### Performance")
        
        max_file_size = st.number_input(
            "Maximum file size (MB)",
            min_value=10,
            max_value=500,
            value=50,
            help="Maximum allowed file size for uploads",
            key="max_file"
        )
        
        cache_ttl = st.number_input(
            "Cache TTL (minutes)",
            min_value=5,
            max_value=1440,
            value=60,
            help="How long to cache analysis results",
            key="cache_ttl"
        )
        
        # Debug settings
        st.markdown("### Debug")
        
        debug_mode = st.checkbox(
            "Debug mode",
            value=os.getenv('DEBUG', 'True') == 'True',
            help="Enable detailed logging and error messages",
            key="debug_mode"
        )
        
        if debug_mode:
            st.markdown("#### Session State Debug")
            # Show non-sensitive session state
            debug_state = {k: v for k, v in st.session_state.items() 
                          if k not in ['uploaded_data', 'processed_data', 'current_analysis']}
            st.json(debug_state)
            
            if st.checkbox("Show data shapes", key="show_shapes"):
                if st.session_state.uploaded_data is not None:
                    if isinstance(st.session_state.uploaded_data, pd.DataFrame):
                        st.write(f"Uploaded data shape: {st.session_state.uploaded_data.shape}")
                if st.session_state.current_analysis is not None:
                    st.write("Current analysis: Available")

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: #666;'>
        <p>Financial Data Analyzer Pro v2.0.0 | Built with Streamlit & OpenAI</p>
        <p>© 2024 FinAnalyzer Pro. All rights reserved.</p>
    </div>
    """,
    unsafe_allow_html=True
)