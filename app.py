import streamlit as st
import pandas as pd
import os
from datetime import datetime
import uuid
from dotenv import load_dotenv
from streamlit_option_menu import option_menu
import plotly.graph_objects as go
import json
import plotly.express as px
from typing import Dict, Any, List, Optional

# Import custom modules
from services.analysis_service import AnalysisService
from services.profit_loss_analyzer import ProfitLossAnalyzer
from services.email_service import EmailService
from services.pdf_processor import PDFProcessor
from services.export_service import ExportService
from services.openai_service import OpenAIService
from utils.validators import FileValidator
from utils.formatters import DataFormatter
from utils.visualizations import ChartGenerator
from database.connection import db_connection
from database.models import AnalysisResult, FileUpload, UploadScope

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
        background: linear-gradient(115deg,#102d42,#10685f);
        color: white;
        font-size: clamp(1.25rem, 3vw, 2rem);
        letter-spacing: -.03em;
        padding: 1.2rem 1.6rem;
        border-radius: 14px;
        margin-bottom: 1rem;
    }
    [data-testid="stMetric"] {
        border: 1px solid rgba(80,130,145,.28);
        border-top: 3px solid #139487;
        border-radius: 12px;
        padding: .8rem 1rem;
    }
    [data-testid="stMetricValue"] {
        font-size: clamp(1rem, 2vw, 1.6rem);
        font-variant-numeric: tabular-nums;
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

from services.pilot import identity
history_scope, actor, role = identity(st)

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




def save_history(kind, result, summary):
    try:
        filename = (st.session_state.get("current_file_data") or {}).get("filename", "report")
        if kind == "profit_loss":
            filename = st.session_state.get("pl_filename", filename)
        analysis_service.save_result(history_scope, filename, kind, result, summary)
    except Exception:
        st.warning("Result available but history was not saved. Check database initialization.")

# Add this at the beginning of your app.py, right after the session state initialization:
# Add this where you initialize other services
try:
    from services.pdf_processor import PDFProcessor
    pdf_processor = PDFProcessor()
except:
    pdf_processor = None

try:
    from services.openai_service import OpenAIService
    openai_service = OpenAIService()
except:
    openai_service = None

try:
    from services.export_service import ExportService
    export_service = ExportService()
except:
    export_service = None
    
# Navigation helper
if 'nav_to' not in st.session_state:
    st.session_state.nav_to = None


# Header
st.markdown('<h1 class="main-header">📊 Financial Data Analyzer Pro</h1>', unsafe_allow_html=True)

# Sidebar
# Update the sidebar navigation to use session state:
with st.sidebar:
   # st.image("https://via.placeholder.com/300x100/1f77b4/ffffff?text=FinAnalyzer+Pro", use_column_width=True)
    
    #st.markdown("---")
    
    # Check if we need to navigate to a specific page
    default_index = 0
    if st.session_state.nav_to:
        nav_options = [
            "🏠 Dashboard",
            "📤 Upload & Analyze", 
            "💰 Profit & Loss Analysis",
            "📧 Email Reports",
            "📄 PDF Processing",
            "📊 Export Data",
            "📈 Analysis History",
            "⚙️ Settings"
        ]
        try:
            default_index = nav_options.index(st.session_state.nav_to)
        except ValueError:
            default_index = 0
        # Reset nav_to after using it
        st.session_state.nav_to = None
    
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
        default_index=default_index,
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
    from services.inr_report import dashboard
    from services.bank import bank_view
    from services.business import administration, profile_for
    from sqlalchemy.exc import SQLAlchemyError
    import base64

    factory = db_connection.get_session
    try:
        profile = profile_for(factory, history_scope)
    except SQLAlchemyError:
        profile = {}
        st.caption("Local preview • Business settings unavailable until database setup.")
    if profile.get("logo"):
        st.image(base64.b64decode(profile["logo"]), width=112)
    st.header(profile.get("name", "Business overview"))
    st.caption("Financial workspace   /   INR   •   " + role.title())
    sections = ["Profit & loss", "Bank cash flow", "Tools"]
    if role == 'admin':
        sections.append("Business settings")
    section = st.radio("Workspace", sections, horizontal=True)
    if section == sections[0]:
        dashboard(st, history_scope, actor, role, factory, profile)
    elif section == sections[1]:
        bank_view(st, profile)
    elif section == "Business settings" and role == "admin":
        administration(st, factory, history_scope, role, profile)
    else:
        for col, title, body in zip(st.columns(3),
                ["Analyze", "Review", "Distribute"],
                ["Upload & Analyze accepts spreadsheets. PDF Processing extracts tables.",
                 "Profit & Loss Analysis groups results by factor. Analysis History lists saved runs.",
                 "Export Data generates files. Email Reports sends selected reports."]):
            with col.container(border=True):
                st.subheader(title)
                st.write(body)

    # Recent activity
    if st.session_state.analysis_history:
        st.markdown("### 📅 Recent Activity")
        recent_activities = st.session_state.analysis_history[-5:]
        for i, activity in enumerate(reversed(recent_activities)):
            st.info(f"📊 {activity['analysis_type'].replace('_', ' ').title()} - {activity['filename']} - {activity['timestamp'].strftime('%H:%M')}")

# Enhanced Upload & Analyze Section
# Replace the existing "📤 Upload & Analyze" section in your app with this:
# Update your existing Upload & Analyze section in app.py with this code:

elif selected == "📤 Upload & Analyze":
    st.header("Upload and Analyze Financial Data")
    
    # Initialize session states for this page
    if 'analysis_history_list' not in st.session_state:
        st.session_state.analysis_history_list = []
    if 'current_file_data' not in st.session_state:
        st.session_state.current_file_data = None
    if 'chat_messages' not in st.session_state:
        st.session_state.chat_messages = []
    if 'uploaded_files_record' not in st.session_state:
        st.session_state.uploaded_files_record = []
    
    # Create tabs for different functionalities
    tab1, tab2, tab3, tab4 = st.tabs([
        "📤 Upload & Analyze", 
        "💬 AI Chat Analysis", 
        "📊 Generate Reports",
        "📚 Analysis History"
    ])
    
    with tab1:
        st.subheader("Upload Your Financial Data")
        
        # File upload with support for multiple formats
        uploaded_file = st.file_uploader(
            "Choose a file",
            type=['csv', 'xlsx', 'xls', 'pdf'],
            help="Upload CSV, Excel, or PDF files containing financial data"
        )
        
        if uploaded_file is not None and (
            uploaded_file.name.lower().endswith('.pdf') or
            uploaded_file.file_id != st.session_state.get('loaded_upload_id')
        ):
            # Store file info
            file_id = str(uuid.uuid4())
            upload_time = datetime.now()
            
            # Process based on file type
            if uploaded_file.name.lower().endswith('.pdf'):
                # PDF Processing
                st.info("📄 PDF file detected - extracting data...")
                
                try:
                    if pdf_processor:  # Check if PDF processor is available
                        with st.spinner("Extracting data from PDF..."):
                            pdf_results = pdf_processor.process_pdf(uploaded_file, uploaded_file.name)
                            
                            if pdf_results['success']:
                                st.success("✅ PDF processed successfully!")
                                
                                # Display extraction summary
                                col1, col2, col3 = st.columns(3)
                                with col1:
                                    st.metric("Pages", pdf_results['metadata'].get('pages', 0))
                                with col2:
                                    st.metric("Tables Found", len(pdf_results.get('tables', [])))
                                with col3:
                                    st.metric("Method", pdf_results.get('extraction_method', 'N/A'))
                                
                                # Show extracted tables
                                if pdf_results.get('tables'):
                                    st.subheader("Extracted Tables")
                                    for i, table in enumerate(pdf_results['tables']):
                                        with st.expander(f"Table {i+1} (Page {table.get('page', 'N/A')})"):
                                            df = table.get('dataframe')
                                            if df is not None:
                                                st.dataframe(df)
                                                if st.button(f"Use Table {i+1} for Analysis", key=f"use_pdf_table_{i}"):
                                                    st.session_state.uploaded_data = df
                                                    st.session_state.pl_filename = uploaded_file.name
                                                    st.session_state.current_analysis = None
                                                    st.session_state.current_file_data = {
                                                        'file_id': file_id,
                                                        'filename': uploaded_file.name,
                                                        'upload_time': upload_time,
                                                        'data': df,
                                                        'file_type': 'pdf',
                                                        'extraction_info': pdf_results
                                                    }
                                                    st.success("Table loaded for analysis!")
                            else:
                                st.warning("No structured data found in PDF")
                    else:
                        st.error("PDF processor not available. Please check installation.")
                        
                except Exception as e:
                    st.error(f"Error processing PDF: {str(e)}")
            
            else:
                # CSV/Excel Processing
                try:
                    # Use the integrated processor
                    from services.integrated_financial_processor import IntegratedFinancialProcessor
                    processor = IntegratedFinancialProcessor()
                    
                    with st.spinner(f"Analyzing {uploaded_file.name}..."):
                        results = processor.process_file(uploaded_file, uploaded_file.name)
                        
                        if results.get('success', False):
                            st.success(f"✅ Successfully analyzed {uploaded_file.name}")
                            
                            st.session_state.loaded_upload_id = uploaded_file.file_id
                            st.session_state.uploaded_data = results.pop('full_data')
                            st.session_state.pl_filename = uploaded_file.name
                            st.session_state.current_analysis = None
                            # Store the processed data
                            st.session_state.current_file_data = {
                                'file_id': file_id,
                                'filename': uploaded_file.name,
                                'upload_time': upload_time,
                                'data': st.session_state.uploaded_data,
                                'file_type': uploaded_file.name.split('.')[-1],
                                'analysis_results': results
                            }
                            
                            # Add to uploaded files record
                            st.session_state.uploaded_files_record.append({
                                'file_id': file_id,
                                'filename': uploaded_file.name,
                                'upload_time': upload_time.isoformat(),
                                'file_type': uploaded_file.name.split('.')[-1],
                                'statement_type': results.get('statement_type', 'unknown'),
                                'data_shape': results.get('data_shape', (0, 0))
                            })
                            
                            # Display results
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.metric("Statement Type", 
                                        results.get('statement_type', 'Unknown').replace('_', ' ').title())
                            with col2:
                                st.metric("Time Periods", 
                                        len(results.get('time_periods', [])))
                            with col3:
                                data_shape = results.get('data_shape', (0, 0))
                                st.metric("Data Size", f"{data_shape[0]} × {data_shape[1]}")
                            
                            # Show insights
                            if results.get('insights'):
                                st.subheader("💡 Key Insights")
                                for insight in results['insights']:
                                    st.info(insight)
                            
                            # Show data preview
                            with st.expander("📊 View Data"):
                                if 'data_preview' in results and results['data_preview'] is not None:
                                    st.dataframe(results['data_preview'])
                            
                            # Show recommendations
                            if results.get('recommendations'):
                                with st.expander("📋 Recommendations"):
                                    for rec in results['recommendations']:
                                        st.write(rec)
                        
                        else:
                            st.error(f"❌ Error: {results.get('error', 'Unknown error')}")
                            
                except Exception as e:
                    st.error(f"❌ An error occurred: {str(e)}")
        
        # Show current loaded data info
        if st.session_state.current_file_data:
            st.divider()
            st.subheader("📂 Currently Loaded Data")
            file_data = st.session_state.current_file_data
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.write(f"**File:** {file_data['filename']}")
            with col2:
                st.write(f"**Type:** {file_data['file_type'].upper()}")
            with col3:
                st.write(f"**Loaded:** {file_data['upload_time'].strftime('%H:%M:%S')}")
    
    with tab2:
        st.subheader("💬 AI-Powered Analysis Chat")
        
        # Check if data is loaded
        if st.session_state.current_file_data is None:
            st.warning("Please upload and analyze a file first in the 'Upload & Analyze' tab")
        else:
            # Custom prompt input
            st.markdown("### Ask Questions About Your Financial Data")
            
            selected_suggestion = "Type your own question..."
            if 'repeat_question' in st.session_state:
                st.session_state.custom_prompt = st.session_state.pop('repeat_question')
                st.session_state.suggestion_select = selected_suggestion
            # Suggested questions based on statement type
            if 'analysis_results' in st.session_state.current_file_data:
                statement_type = st.session_state.current_file_data['analysis_results'].get('statement_type', 'unknown')
                
                if statement_type == 'cash_flow':
                    suggestions = [
                        "What is the trend in operating cash flow?",
                        "How does free cash flow compare across periods?",
                        "What are the main drivers of cash flow changes?",
                        "Is the company generating enough cash to cover investments?"
                    ]
                elif statement_type == 'balance_sheet':
                    suggestions = [
                        "How has the debt-to-equity ratio changed?",
                        "What is the current liquidity position?",
                        "Are there any concerning trends in working capital?",
                        "How efficient is the asset utilization?"
                    ]
                elif statement_type == 'income_statement':
                    suggestions = [
                        "What are the profit margin trends?",
                        "How are expenses growing compared to revenue?",
                        "What is driving profitability changes?",
                        "Are there any cost optimization opportunities?"
                    ]
                else:
                    suggestions = [
                        "What are the key trends in this data?",
                        "What are the most significant changes over time?",
                        "Are there any anomalies or outliers?",
                        "What insights can you provide about this financial data?"
                    ]
                
                st.markdown("**Suggested questions:**")
                selected_suggestion = st.selectbox(
                    "Select a suggested question or type your own below",
                    ["Type your own question..."] + suggestions,
                    key="suggestion_select"
                )
            
            # Custom prompt input
            if selected_suggestion == "Type your own question...":
                user_prompt = st.text_area(
                    "Enter your question or analysis request:",
                    placeholder="E.g., 'Analyze the cash flow trends and identify areas of concern' or 'Compare revenue growth with expense growth'",
                    height=100,
                    key="custom_prompt"
                )
            else:
                user_prompt = selected_suggestion
            
            # Analysis options
            col1, col2 = st.columns(2)
            with col1:
                include_visualizations = st.checkbox("Generate visualizations", value=True)
            with col2:
                detailed_analysis = st.checkbox("Detailed analysis", value=False)
            
            # Submit button
            if st.button("🤖 Analyze with AI", type="primary", key="ai_analyze"):
                if user_prompt:
                    with st.spinner("🧠 AI is analyzing your data..."):
                        # Add to chat history
                        st.session_state.chat_messages.append({
                            "role": "user",
                            "content": user_prompt,
                            "timestamp": datetime.now()
                        })
                        
                        # Prepare context for AI
                        context = {
                            "filename": st.session_state.current_file_data['filename'],
                            "file_type": st.session_state.current_file_data['file_type'],
                            "analysis_results": st.session_state.current_file_data.get('analysis_results', {}),
                            "data_shape": st.session_state.current_file_data.get('data', pd.DataFrame()).shape,
                            "user_prompt": user_prompt,
                            "include_visualizations": include_visualizations,
                            "detailed_analysis": detailed_analysis
                        }
                        
                        visualizations = []
                        # ACTUAL AI CALL HERE
                        try:
                            # Check if analysis service is available
                            if 'analysis_service' in globals() and analysis_service:
                                # Prepare data summary for AI
                                data_df = st.session_state.current_file_data.get('data', pd.DataFrame())
                                analysis_results = st.session_state.current_file_data.get('analysis_results', {})
                                
                                # Create a comprehensive prompt
                                ai_prompt = f"""
                                Analyze the following financial data and answer this question: {user_prompt}
                                

                                Statement Type: {analysis_results.get('statement_type', 'Unknown')}
                                Data Shape: {context['data_shape']}
                                Time Periods: {', '.join(analysis_results.get('time_periods', []))}
                                
                                Key Insights Already Found:
                                {json.dumps(analysis_results.get('insights', []), indent=2)}
                                
                                Data Summary:
                                {analysis_results.get('summary', {})}
                                
                                Please provide a {'detailed' if detailed_analysis else 'concise'} analysis.
                                """
                                
                                # Call the OpenAI service
                                from services.openai_service import OpenAIService
                                openai_service = OpenAIService()
                                
                                ai_result = openai_service.analyze_financial_data(
                                    data_summary=analysis_results.get('summary', {}),
                                    analysis_type='custom_analysis',
                                    custom_prompt=ai_prompt
                                )
                                
                                if ai_result['success']:
                                    ai_response_content = ai_result['analysis']
                                    save_history("custom_analysis", ai_result, analysis_results.get("summary", {}))
                                    
                                    # Generate visualizations if requested
                                    visualizations = []
                                    if include_visualizations and not data_df.empty:
                                        # Create relevant charts based on data type
                                        if analysis_results.get('statement_type') == 'cash_flow':
                                            # Cash flow waterfall chart
                                            fig = go.Figure()
                                            if 'analysis' in analysis_results and 'metrics' in analysis_results['analysis']:
                                                metrics = analysis_results['analysis']['metrics']
                                                for period, values in metrics.items():
                                                    fig.add_trace(go.Bar(
                                                        name=period,
                                                        x=list(values.keys()),
                                                        y=list(values.values())
                                                    ))
                                                fig.update_layout(title="Cash Flow Analysis", barmode='group')
                                                visualizations.append(fig)
                                        
                                        elif analysis_results.get('statement_type') == 'income_statement':
                                            # Revenue/Expense trend
                                            if 'time_periods' in analysis_results and len(analysis_results['time_periods']) > 1:
                                                fig = go.Figure()
                                                for field in data_df.select_dtypes(include="number").columns[:4]:
                                                    fig.add_scatter(x=list(range(1,len(data_df)+1)), y=data_df[field], name=str(field))
                                                fig.update_layout(title="Financial Trends")
                                                visualizations.append(fig)
                                else:
                                    ai_response_content = f"AI Analysis Error: {ai_result.get('error', 'Unknown error')}"
                            else:
                                # Fallback if AI service not available
                                ai_response_content = f"""
                                Analysis for: {user_prompt}
                                
                                Based on the {context['filename']} data:
                                - Statement Type: {analysis_results.get('statement_type', 'Unknown')}
                                - Data Size: {context['data_shape']}
                                - Time Periods: {', '.join(analysis_results.get('time_periods', []))}
                                
                                Key Findings:
                                {chr(10).join('- ' + insight for insight in analysis_results.get('insights', ['No insights available']))}
                                
                                [Note: AI service not configured. This is a basic analysis.]
                                """
                                visualizations = []
                            
                        except Exception as e:
                            ai_response_content = f"Error during AI analysis: {str(e)}"
                            visualizations = []
                        
                        # Add AI response to chat
                        st.session_state.chat_messages.append({
                            "role": "assistant",
                            "content": ai_response_content,
                            "timestamp": datetime.now(),
                            "visualizations": visualizations
                        })
                        
                        # Store analysis in history
                        st.session_state.analysis_history_list.append({
                            "id": str(uuid.uuid4()),
                            "timestamp": datetime.now(),
                            "file_id": st.session_state.current_file_data['file_id'],
                            "filename": st.session_state.current_file_data['filename'],
                            "prompt": user_prompt,
                            "response": ai_response_content,
                            "options": {
                                "include_visualizations": include_visualizations,
                                "detailed_analysis": detailed_analysis
                            }
                        })
                else:
                    st.warning("Please enter a question or select a suggested question")

            
            # Display chat history
            st.divider()
            st.markdown("### Conversation History")
            
            for msg in st.session_state.chat_messages:
                if msg["role"] == "user":
                    with st.chat_message("user"):
                        st.write(msg["content"])
                        st.caption(msg["timestamp"].strftime("%H:%M:%S"))
                else:
                    with st.chat_message("assistant"):
                        st.write(msg["content"])
                        st.caption(msg["timestamp"].strftime("%H:%M:%S"))
                        
                        # Show visualizations if any
                        if msg.get("visualizations"):
                            for viz in msg["visualizations"]:
                                st.plotly_chart(viz, use_container_width=True, key=f"reply-{msg['timestamp'].isoformat()}")
            
            # Clear chat button
            if st.button("🗑️ Clear Chat History"):
                st.session_state.chat_messages = []
                st.rerun()
    
    with tab3:
        st.subheader("📊 Generate Custom Reports")
        
        if st.session_state.current_file_data is None:
            st.warning("Please upload and analyze a file first")
        else:
            st.markdown("### Report Configuration")
            
            # Report type selection
            report_type = st.selectbox(
                "Select Report Type",
                [
                    "Executive Summary",
                    "Detailed Financial Analysis",
                    "Trend Analysis Report",
                    "Comparative Analysis",
                    "Custom Report"
                ]
            )
            
            # Report options
            col1, col2 = st.columns(2)
            with col1:
                include_insights = st.checkbox("Include analysis insights", value=True)
                include_charts = st.checkbox("Include interactive charts in HTML", value=True)
                include_raw_data = st.checkbox("Include Raw Data", value=False)
            
            with col2:
                report_format = st.selectbox(
                    "Report Format",
                    ["PDF", "Excel", "HTML", "PowerPoint"]
                )
                
                selected_periods = []
                if 'analysis_results' in st.session_state.current_file_data:
                    time_periods = st.session_state.current_file_data['analysis_results'].get('time_periods', [])
                    if time_periods:
                        time_periods = list(dict.fromkeys(time_periods))
                        selected_periods = st.multiselect(
                            "Select Time Periods",
                            time_periods,
                            default=time_periods
                        )
            
            # Custom sections for custom report
            if report_type == "Custom Report":
                st.markdown("### Custom Report Sections")
                sections = st.multiselect(
                    "Select sections to include",
                    [
                        "Executive Summary",
                        "Financial Overview",
                        "Key Metrics",
                        "Trend Analysis",
                        "Risk Assessment",
                        "Recommendations",
                        "Detailed Tables",
                        "Appendix"
                    ],
                    default=["Executive Summary", "Financial Overview", "Key Metrics"]
                )
            
            # Additional notes
            additional_notes = st.text_area(
                "Additional Notes (optional)",
                placeholder="Add any specific notes or comments for the report",
                height=100
            )
            
            # Generate report button
            if st.button("📄 Generate Report", type="primary"):
                with st.spinner(f"Generating {report_type}..."):
                    from services.report_selection import selected_report
                    try:
                        report_frame, report_analysis = selected_report(st.session_state.current_file_data, selected_periods)
                    except ValueError as exc:
                        st.warning(str(exc))
                        st.stop()
                    # Prepare report data
                    report_data = {
                        "report_id": str(uuid.uuid4()),
                        "report_type": report_type,
                        "format": report_format,
                        "generated_on": datetime.now(),
                        "file_info": {
                            "filename": st.session_state.current_file_data['filename'],
                            "file_id": st.session_state.current_file_data['file_id'],
                            "upload_time": st.session_state.current_file_data['upload_time']
                        },
                        "analysis_results": report_analysis,
                        "options": {
                            "include_insights": include_insights,
                            "include_charts": include_charts,
                            "include_raw_data": include_raw_data,
                            "additional_notes": additional_notes
                        }
                    }
                    
                    if report_type == "Custom Report":
                        report_data["custom_sections"] = sections
                    
                    # Generate actual report based on format
                    try:
                        # Check if export service is available
                        if 'export_service' in globals() and export_service:
                            # Prepare data for export
                            export_data = {
                                'summary': {'report': report_type, 'records': len(report_frame),
                                            **report_data['analysis_results'].get('summary', {})},
                                'insights': (report_data['analysis_results'].get('insights', []) if include_insights else [])
                                            + ([additional_notes] if additional_notes else []),
                                'dataframe': report_frame if include_raw_data else None,
                                'metadata': {
                                    'filename': report_data['file_info']['filename'],
                                    'generated_on': report_data['generated_on'].strftime('%Y-%m-%d %H:%M:%S'),
                                    'report_type': report_type
                                }
                            }
                            
                            if not st.session_state.get('export_metadata', True):
                                export_data.pop('metadata', None)
                            if report_type == "Custom Report":
                                export_data['summary']['requested_sections'] = ', '.join(sections)
                            # Add analysis results if available
                            if include_insights and 'analysis' in report_data['analysis_results']:
                                export_data['analysis'] = report_data['analysis_results']['analysis']
                            
                            if include_charts and report_format == "HTML":
                                frame = report_frame
                                numeric = frame.select_dtypes(include="number")
                                if not numeric.empty:
                                    export_data["visualizations"] = [{"figure": px.line(numeric.iloc[:, :4])}]
                            # Map report format to export format
                            format_map = {
                                'PDF': 'pdf',
                                'Excel': 'excel',
                                'HTML': 'html',
                                'PowerPoint': 'pptx'
                            }
                            
                            export_format = format_map.get(report_format, 'pdf')
                            
                            # Generate the report
                            report_bytes = export_service.export_data(
                                export_data,
                                export_format,
                                f"{report_type.lower().replace(' ', '_')}",
                                include_visualizations=include_charts
                            )
                            
                            # File extensions
                            extensions = {
                                'pptx': 'pptx',
                                'pdf': 'pdf',
                                'excel': 'xlsx',
                                'html': 'html'
                            }
                            
                            # MIME types
                            mime_types = {
                                'pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
                                'pdf': 'application/pdf',
                                'excel': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                                'html': 'text/html'
                            }
                            
                            st.success(f"✅ {report_type} generated successfully!")
                            
                            # Download button with correct format
                            st.download_button(
                                label=f"📥 Download {report_format} Report",
                                data=report_bytes,
                                file_name=f"{report_type.lower().replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{extensions[export_format]}",
                                mime=mime_types[export_format]
                            )
                        else:
                            # Fallback: Create a simple text report
                            report_content = f"""
            {report_type}
            Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

            File: {st.session_state.current_file_data['filename']}
            Statement Type: {st.session_state.current_file_data.get('analysis_results', {}).get('statement_type', 'Unknown')}

            INSIGHTS:
            {chr(10).join('- ' + insight for insight in st.session_state.current_file_data.get('analysis_results', {}).get('insights', []))}

            RECOMMENDATIONS:
            {chr(10).join('- ' + rec for rec in st.session_state.current_file_data.get('analysis_results', {}).get('recommendations', []))}

            {additional_notes if additional_notes else ''}
                            """
                            
                            if report_format == 'PDF':
                                # Simple PDF generation
                                from reportlab.lib.pagesizes import letter
                                from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
                                from reportlab.lib.styles import getSampleStyleSheet
                                import io
                                
                                buffer = io.BytesIO()
                                doc = SimpleDocTemplate(buffer, pagesize=letter)
                                styles = getSampleStyleSheet()
                                story = []
                                
                                for line in report_content.split('\n'):
                                    if line.strip():
                                        story.append(Paragraph(line, styles['Normal']))
                                        story.append(Spacer(1, 12))
                                
                                doc.build(story)
                                report_bytes = buffer.getvalue()
                                mime_type = 'application/pdf'
                                extension = 'pdf'
                            else:
                                # Default to text
                                report_bytes = report_content.encode()
                                mime_type = 'text/plain'
                                extension = 'txt'
                            
                            st.success(f"✅ {report_type} generated successfully!")
                            
                            st.download_button(
                                label=f"📥 Download {report_format} Report",
                                data=report_bytes,
                                file_name=f"{report_type.lower().replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{extension}",
                                mime=mime_type
                            )
                        
                    except Exception as e:
                        st.error(f"Error generating report: {str(e)}")
                        # Fallback to JSON
                        st.download_button(
                            label="📥 Download Report Data (JSON)",
                            data=json.dumps(report_data, indent=2, default=str),
                            file_name=f"{report_type.lower().replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                            mime="application/json"
                        )
                    
                    # Add to history
                    if 'generated_reports' not in st.session_state:
                        st.session_state.generated_reports = []
                    
                    st.session_state.generated_reports.append(report_data)
    
    with tab4:
        st.subheader("📚 Analysis History")
        
        file_filter = "All Files"
        # Filter options
        col1, col2, col3 = st.columns(3)
        with col1:
            filter_type = st.selectbox(
                "Filter by",
                ["All", "Today", "This Week", "This Month"]
            )
        
        with col2:
            if st.session_state.uploaded_files_record:
                file_filter = st.selectbox(
                    "Filter by file",
                    ["All Files"] + [f['filename'] for f in st.session_state.uploaded_files_record]
                )
        
        with col3:
            sort_by = st.selectbox(
                "Sort by",
                ["Newest First", "Oldest First", "File Name"]
            )
        
        def filtered(records, date_field):
            now = datetime.now()
            today = now.replace(hour=0, minute=0, second=0, microsecond=0)
            from datetime import timedelta
            since = {"Today":today, "This Week":today-timedelta(days=today.weekday()),
                     "This Month":today.replace(day=1)}.get(filter_type, datetime.min)
            def stamp(row):
                x = row[date_field]
                return datetime.fromisoformat(x) if isinstance(x,str) else x
            keep = [r for r in records if stamp(r) >= since and file_filter in ("All Files", r["filename"])]
            return sorted(keep, key=(lambda r:r["filename"]) if sort_by=="File Name" else stamp,
                          reverse=sort_by=="Newest First")

        # Display uploaded files history
        st.markdown("### 📁 Uploaded Files")
        
        if st.session_state.uploaded_files_record:
            # Create a dataframe for display
            files_data = []
            for file in filtered(st.session_state.uploaded_files_record, 'upload_time'):
                files_data.append({
                    "File Name": file['filename'],
                    "Type": file['file_type'].upper(),
                    "Statement Type": file['statement_type'].replace('_', ' ').title(),
                    "Rows": file['data_shape'][0],
                    "Columns": file['data_shape'][1],
                    "Uploaded": datetime.fromisoformat(file['upload_time']).strftime('%Y-%m-%d %H:%M')
                })
            
            files_df = pd.DataFrame(files_data)
            st.dataframe(files_df, use_container_width=True, hide_index=True)
        else:
            st.info("No files uploaded yet")
        
        # Display analysis history
        st.markdown("### 🔍 Analysis History")
        
        if st.session_state.analysis_history_list:
            for analysis in filtered(st.session_state.analysis_history_list, 'timestamp'):
                with st.expander(f"{analysis['filename']} - {analysis['timestamp'].strftime('%Y-%m-%d %H:%M')}"):
                    st.write(f"**Question:** {analysis['prompt']}")
                    st.write(f"**Response:** {analysis['response']}")
                    
                    # Options used
                    options = analysis.get('options', {})
                    if options:
                        st.write("**Options:**")
                        for key, value in options.items():
                            st.write(f"- {key.replace('_', ' ').title()}: {value}")
                    
                    # Re-analyze button
                    if st.button(f"🔄 Re-analyze", key=f"reanalyze_{analysis['id']}"):
                        st.session_state.repeat_question = analysis['prompt']
                        st.session_state.nav_to = "📤 Upload & Analyze"
                        st.rerun()
        else:
            st.info("No analysis history yet")
        
        # Export history button
        if st.session_state.analysis_history_list or st.session_state.uploaded_files_record:
            st.divider()
            if st.button("📥 Export Complete History"):
                history_data = {
                    "exported_on": datetime.now().isoformat(),
                    "uploaded_files": st.session_state.uploaded_files_record,
                    "analyses": [
                        {
                            "id": a['id'],
                            "timestamp": a['timestamp'].isoformat(),
                            "filename": a['filename'],
                            "prompt": a['prompt'],
                            "response": a['response'],
                            "options": a['options']
                        }
                        for a in st.session_state.analysis_history_list
                    ]
                }
                
                st.download_button(
                    label="📥 Download History (JSON)",
                    data=json.dumps(history_data, indent=2),
                    file_name=f"analysis_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                    mime="application/json"
                )

elif selected == "💰 Profit & Loss Analysis":
    st.header("Multi-Factor Profit & Loss Analysis")
    
    if st.session_state.uploaded_data is None:
        st.warning("Please upload data first")
        if st.button("Go to Upload"):
            st.session_state.nav_to = "📤 Upload & Analyze"
            st.rerun()
    else:
        df = st.session_state.uploaded_data.copy()
        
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
                        default=[],
                        help="Select columns that represent revenue/income"
                    )
                
                with col2:
                    expense_cols = st.multiselect(
                        "Expense columns",
                        options=numeric_cols,
                        default=[],
                        help="Select columns that represent expenses/costs"
                    )
                
                confirmed = False
                if len(revenue_cols) > 1 or len(expense_cols) > 1:
                    confirmed = st.checkbox(
                        "I verified these components are independent and exclude duplicate totals.",
                        key=str((st.session_state.get('pl_filename'), revenue_cols, expense_cols)))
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
                                    expense_cols, confirmed_components=confirmed
                                )
                                
                                save_history("profit_loss", {"analysis": json.dumps(results["summary"], indent=2)}, results["summary"])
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
                                    st.metric("Profit Margin", "N/A" if summary["profit_margin"] is None else f"{summary['profit_margin']:.2f}%")
                                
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
                                                        'margin_%': lambda x: 'N/A' if pd.isna(x) else f'{x:.2f}%'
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
                                # Do not expose server tracebacks.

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
                if not results.get("success"):
                    st.warning("No structured financial data found in this PDF.")
                    st.stop()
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
                                    st.session_state.current_analysis = None
                                    st.session_state.pl_filename = pdf_file.name
                                    st.session_state.uploaded_data = df
                                    st.success("Table loaded! Go to Analysis section to analyze.")
                
                # Financial data
                if results.get('financial_data') is not None:
                    st.subheader("Extracted Financial Data")
                    st.dataframe(results['financial_data'])
                    
                    if st.button("Use this data for analysis"):
                        st.session_state.current_analysis = None
                        st.session_state.pl_filename = pdf_file.name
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
                index=['excel','csv','pdf','json','html'].index(st.session_state.get('preferred_export','excel')),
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
                            **st.session_state.current_analysis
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

elif selected == "📈 Analysis History":
    st.header("Analysis History")
    
    if not analysis_service:
        st.error("Analysis service not available")
    else:
        # Fetch history from database
        try:
            history = analysis_service.get_analysis_history(session_id=history_scope, limit=20)
            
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
                    details = analysis_service.get_analysis_details(selected_id, history_scope)
                    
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
    if role != "admin":
        st.warning("Administrator access required.")
        st.stop()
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
            st.session_state.export_metadata = include_metadata
            st.session_state.preferred_export = default_export_format
            st.success("Export format and metadata preferences saved for this session. Other fields are previews.")
    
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
            help="Use a STARTTLS port, typically 587.",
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
            value='',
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
            probe = EmailService()
            if smtp_password:
                probe.smtp_username, probe.smtp_password = smtp_username, smtp_password
            elif (smtp_server, smtp_port, smtp_username) != (probe.smtp_server, probe.smtp_port, probe.smtp_username):
                st.warning("Enter credentials for the changed SMTP endpoint.")
                st.stop()
            probe.smtp_server, probe.smtp_port = smtp_server, smtp_port
            if probe.test_connection():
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
            value='',
            help="Your OpenAI API key for AI-powered analysis",
            key="openai_key"
        )
        
        openai_model = st.selectbox(
            "Preferred Model",
            options=list(dict.fromkeys([os.getenv('OPENAI_MODEL') or 'gpt-3.5-turbo','gpt-3.5-turbo','gpt-4','gpt-4-turbo-preview'])),
            help="Choose the AI model to use (affects cost and quality)",
            key="openai_model"
        )
        
        st.info("Get your API key from: https://platform.openai.com/api-keys")
        
        st.caption("Tests use the entered key or the server configuration. Changes are not saved.")
        # Test API
        if st.button("Test OpenAI Connection", key="test_openai"):
            if analysis_service:
                try:
                    client = OpenAIService(api_key=openai_key or None)
                    client.default_model = openai_model
                    if client.test_connection():
                        st.success("OpenAI API connection successful!")
                    else:
                        st.error("Provider check failed. Check model, credentials and connectivity.")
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
                    from sqlalchemy import text
                    with db_connection.get_session() as session:
                        session.execute(text("SELECT 1"))
                    st.success("Database connection successful!")
                except Exception as e:
                    st.error(f"Connection failed: {str(e)}")
        
        with col2:
            if st.button("View Stats", key="db_stats"):
                try:
                    session = db_connection.get_session()
                    # Get counts
                    from database.models import FileUpload, AnalysisResult
                    file_count = session.query(UploadScope).filter_by(scope=history_scope).count()
                    analysis_count = session.query(AnalysisResult).join(
                        UploadScope, UploadScope.file_upload_id == AnalysisResult.file_upload_id
                    ).filter(UploadScope.scope == history_scope).count()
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
            value=os.getenv('DEBUG', 'False') == 'True',
            help="Enable detailed logging and error messages",
            key="debug_mode"
        )
        
        if debug_mode:
            st.markdown("#### Session State Debug")
            # Show non-sensitive session state
            st.json({"loaded": st.session_state.uploaded_data is not None,
                     "analysis_count": len(st.session_state.analysis_history)})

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
        <p>Financial Data Analyzer Pro v1.0.0 @AKS| Built with Streamlit & OpenAI</p>
        <p>© 2024 FinAnalyzer Pro. All rights reserved.</p>
    </div>
    """,
    unsafe_allow_html=True
)
