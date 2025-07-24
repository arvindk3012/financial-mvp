# Financial Data Analyzer 📊

A powerful Streamlit application for analyzing financial data using OpenAI's GPT-4 API and PostgreSQL for data persistence.

## Features ✨

- **File Upload**: Support for CSV and Excel files (.csv, .xlsx, .xls)
- **AI-Powered Analysis**: Multiple analysis types using OpenAI GPT-4
  - Trend Analysis
  - Financial Health Assessment
  - Comparative Analysis
  - Risk Assessment
  - Forecast Analysis
- **Data Visualization**: Interactive charts using Plotly
- **Data Quality Assessment**: Automatic data quality checks and recommendations
- **Analysis History**: Track and review previous analyses
- **Dashboard**: Analytics and metrics overview
- **PostgreSQL Integration**: Persistent storage of analyses and results

## Prerequisites 📋

- Python 3.8 or higher
- PostgreSQL database
- OpenAI API key

## Installation 🚀

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd financial-analyzer
```

### 2. Create a virtual environment

```bash
python -m venv venv

# On Windows
venv\Scripts\activate

# On macOS/Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up PostgreSQL database

Make sure PostgreSQL is installed and running. Create a new database:

```sql
CREATE DATABASE financial_analyzer;
```

### 5. Configure environment variables

Copy the example environment file and update it with your credentials:

```bash
cp .env.example .env
```

Edit `.env` file:

```
# OpenAI Configuration
OPENAI_API_KEY=your_openai_api_key_here

# Database Configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=financial_analyzer
DB_USER=your_postgres_user
DB_PASSWORD=your_postgres_password

# Application Configuration
APP_NAME=Financial Data Analyzer
APP_VERSION=1.0.0
DEBUG=True
```

### 6. Initialize the database

Run the database initialization script:

```bash
python database/init_db.py
```

This will create all necessary tables in your PostgreSQL database.

### 7. Run the application

```bash
streamlit run app.py
```

The application will open in your default web browser at `http://localhost:8501`

## Usage 📖

### 1. Upload Data

- Click on "Upload & Analyze" in the sidebar
- Select a CSV or Excel file containing financial data
- Choose the type of analysis you want to perform
- Optionally, provide a custom prompt for specific analysis

### 2. View Analysis

- The AI will analyze your data and provide insights
- View data quality reports and recommendations
- Explore interactive visualizations
- Analysis results are automatically saved to the database

### 3. Review History

- Access "Analysis History" to view previous analyses
- Click on any analysis to view detailed results
- Track costs and processing times

### 4. Dashboard

- View overall metrics and statistics
- Monitor usage patterns and costs
- Track analysis performance over time

## Project Structure 📁

```
financial-analyzer/
├── app.py                    # Main Streamlit application
├── requirements.txt          # Python dependencies
├── .env.example             # Environment variables template
├── .gitignore              # Git ignore file
├── README.md               # Project documentation
├── database/
│   ├── __init__.py
│   ├── models.py           # SQLAlchemy models
│   ├── connection.py       # Database connection handler
│   └── init_db.py          # Database initialization script
├── services/
│   ├── __init__.py
│   ├── openai_service.py   # OpenAI API integration
│   ├── data_processor.py   # Data processing utilities
│   └── analysis_service.py # Analysis orchestration
├── utils/
│   ├── __init__.py
│   ├── validators.py       # Input validation
│   ├── formatters.py       # Data formatting utilities
│   └── visualizations.py   # Chart generation
└── prompts/
    ├── __init__.py
    └── templates.py        # Prompt templates for analysis
```

## Supported File Formats 📄

- **CSV**: Comma-separated values files
- **Excel**: .xlsx and .xls files
- Maximum file size: 50MB
- Files must contain at least 2 columns

## Analysis Types 🔍

1. **Trend Analysis**: Identifies patterns, seasonality, and growth trends
2. **Financial Health**: Assesses overall financial position and metrics
3. **Comparative Analysis**: Compares periods and performance metrics
4. **Risk Assessment**: Identifies and evaluates financial risks
5. **Forecast Analysis**: Provides predictions based on historical data

## Troubleshooting 🔧

### Common Issues

1. **Database connection error**
   - Ensure PostgreSQL is running
   - Check database credentials in `.env`
   - Verify database exists

2. **OpenAI API errors**
   - Verify API key is correct
   - Check API quota and limits
   - Ensure internet connectivity

3. **File upload errors**
   - Check file format is supported
   - Ensure file size is under 50MB
   - Verify file contains data

### Logs

Check the console output for detailed error messages and logs.

## Cost Estimation 💰

The application estimates costs based on OpenAI API usage:
- GPT-4 Turbo: ~$0.01 per 1K input tokens, ~$0.03 per 1K output tokens
- Typical analysis: $0.05 - $0.20 depending on data size

## Security Notes 🔒

- Never commit `.env` file to version control
- Keep your OpenAI API key secure
- Use strong passwords for database
- Consider implementing user authentication for production use

## Contributing 🤝

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License 📝

This project is licensed under the MIT License.

## Support 💬

For issues and questions:
- Check the troubleshooting section
- Review the error messages in the app
- Create an issue in the repository

---
(financial-mvp) PS D:\MVP\financial-mvp> conda activate financial-mvp
(financial-mvp) PS D:\MVP\financial-mvp> venv\Scripts\activate      
(venv) (financial-mvp) PS D:\MVP\financial-mvp> streamlit run app.py    
Built with ❤️ using Streamlit, OpenAI, and PostgreSQL