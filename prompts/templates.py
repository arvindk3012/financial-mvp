"""
Prompt templates for different types of financial analysis
"""

ANALYSIS_PROMPTS = {
    "trend_analysis": """
    As a financial analyst, analyze the following dataset for trends and patterns:
    
    {data_summary}
    
    Please provide:
    1. **Key Trends**: Identify the main trends in the data
    2. **Patterns**: Any recurring patterns or seasonality
    3. **Anomalies**: Notable outliers or unusual data points
    4. **Growth Analysis**: Calculate and interpret growth rates
    5. **Projections**: Based on trends, what can we expect in the near future
    6. **Recommendations**: Actionable insights based on the analysis
    
    Format your response with clear headers and bullet points for readability.
    """,
    
    "financial_health": """
    Assess the financial health based on this data:
    
    {data_summary}
    
    Evaluate:
    1. **Overall Assessment**: Current financial position
    2. **Key Metrics**: Important financial ratios and indicators
    3. **Strengths**: What's working well
    4. **Weaknesses**: Areas of concern
    5. **Liquidity Analysis**: Cash flow and liquidity position
    6. **Recommendations**: Steps to improve financial health
    
    Provide specific metrics and percentages where applicable.
    """,
    
    "comparative_analysis": """
    Perform a comparative analysis on this financial data:
    
    {data_summary}
    
    Compare and analyze:
    1. **Period Comparison**: How do different time periods compare
    2. **Performance Metrics**: Key performance indicators over time
    3. **Variance Analysis**: Significant variations and their causes
    4. **Benchmarking**: How does this compare to typical standards
    5. **Trends**: Are metrics improving or declining
    6. **Action Items**: What actions should be taken based on comparisons
    
    Include percentage changes and growth rates in your analysis.
    """,
    
    "risk_assessment": """
    Conduct a comprehensive risk assessment of this financial data:
    
    {data_summary}
    
    Identify and assess:
    1. **Risk Identification**: Key financial risks present in the data
    2. **Risk Severity**: Rate each risk as High/Medium/Low
    3. **Volatility Analysis**: Assess data volatility and uncertainty
    4. **Impact Assessment**: Potential impact of identified risks
    5. **Early Warning Signs**: Indicators to watch
    6. **Mitigation Strategies**: Specific steps to reduce risks
    
    Prioritize risks by their potential impact and likelihood.
    """,
    
    "forecast_analysis": """
    Create a forecast analysis based on this historical financial data:
    
    {data_summary}
    
    Provide:
    1. **Historical Patterns**: Key patterns that inform forecasting
    2. **Forecast Scenarios**: Best case, worst case, and most likely scenarios
    3. **Key Assumptions**: What assumptions are you making
    4. **Confidence Levels**: How confident are you in each forecast
    5. **Variables to Watch**: What could change the forecast
    6. **Strategic Planning**: Recommendations based on forecasts
    
    Include specific numbers and time frames where possible.
    """,
    
    "custom_analysis": """
    Analyze the following financial data according to this specific request:
    
    {custom_request}
    
    Dataset Information:
    {data_summary}
    
    Please provide a comprehensive analysis addressing all aspects of the request.
    Use specific data points and calculations to support your conclusions.
    Format your response with clear sections and actionable insights.
    """
}

SUMMARY_PROMPTS = {
    "executive_summary": """
    Create a concise executive summary (max 200 words) of this analysis:
    {analysis_text}
    
    Focus on the most critical findings and actionable recommendations.
    """,
    
    "key_insights": """
    Extract the top 5 key insights from this analysis:
    {analysis_text}
    
    Format as bullet points, each insight should be one clear sentence.
    """
}