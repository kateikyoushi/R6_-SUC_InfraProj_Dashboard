import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# Page configuration
st.set_page_config(
    page_title="SUC Infrastructure Projects Dashboard",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .main {
        padding: 0rem 1rem;
    }
    .stMetric {
        background-color: #f0f2f6;
        padding: 15px;
        border-radius: 10px;
        box-shadow: 2px 2px 5px rgba(0,0,0,0.1);
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
        margin: 10px 0;
    }
    h1 {
        color: #1f4788;
        padding-bottom: 10px;
        border-bottom: 3px solid #667eea;
    }
    h2 {
        color: #2c5aa0;
        margin-top: 20px;
    }
    h3 {
        color: #4a7ba7;
    }
    .insight-box {
        background-color: #e8f4f8;
        padding: 15px;
        border-left: 5px solid #2196F3;
        border-radius: 5px;
        margin: 15px 0;
    }
    .warning-box {
        background-color: #fff3cd;
        padding: 15px;
        border-left: 5px solid #ffc107;
        border-radius: 5px;
        margin: 15px 0;
    }
    .success-box {
        background-color: #d4edda;
        padding: 15px;
        border-left: 5px solid #28a745;
        border-radius: 5px;
        margin: 15px 0;
    }
    </style>
    """, unsafe_allow_html=True)

# Load and prepare data
@st.cache_data
def load_data():
    """Load and clean the infrastructure data"""
    df = pd.read_csv('INFRA_SUM.csv')
    
    # Clean column names
    df.columns = df.columns.str.strip()
    df = df.rename(columns={
        'Development Partner\n': 'Development Partner',
        'Source of funds ': 'Source of funds',
        'Appropriation/Budget Allocation from Income/Grant Amount': 'Budget_Allocation',
        'Bid Award Amount': 'Bid_Award',
        'Date Started': 'Start_Date',
        'Date Completed': 'Completion_Date',
        'Status as of September 30, 2024': 'Project_Status',
        'Reasons for delay': 'Delay_Reason',
        'Catch-up Plan': 'Catchup_Plan'
    })
    
    # Clean numeric columns
    def clean_numeric(value):
        if pd.isna(value):
            return np.nan
        value_str = str(value).strip().replace(',', '').replace(' ', '')
        if value_str.count('.') > 1:
            value_str = value_str.replace('.', '', value_str.count('.')-1)
        try:
            return float(value_str)
        except:
            return np.nan
    
    df['Budget_Allocation'] = df['Budget_Allocation'].apply(clean_numeric)
    df['Bid_Award'] = df['Bid_Award'].apply(clean_numeric)
    
    # Clean dates
    def clean_date(date_value):
        if pd.isna(date_value):
            return pd.NaT
        date_str = str(date_value).strip()
        if date_str.isdigit():
            try:
                return pd.Timestamp('1899-12-30') + pd.Timedelta(days=int(date_str))
            except:
                return pd.NaT
        try:
            return pd.to_datetime(date_str, errors='coerce')
        except:
            return pd.NaT
    
    df['Start_Date'] = df['Start_Date'].apply(clean_date)
    df['Completion_Date'] = df['Completion_Date'].apply(clean_date)
    
    # Standardize status
    status_mapping = {
        'On Going': 'Ongoing',
        'On-Going punchlisting works': 'Ongoing',
        'On-going Rectification works of Punchlist': 'Ongoing',
        'Waiting for the  final discussion meeting of WVSU and DPWH Region VI.': 'Pending',
        'Not yet started': 'Pending'
    }
    df['Project_Status'] = df['Project_Status'].replace(status_mapping).fillna('Unknown')
    
    # Feature engineering
    df['Duration_Days'] = (df['Completion_Date'] - df['Start_Date']).dt.days
    df['Budget_Variance'] = df['Budget_Allocation'] - df['Bid_Award']
    df['Budget_Variance_Pct'] = ((df['Budget_Allocation'] - df['Bid_Award']) / df['Budget_Allocation'] * 100).round(2)
    df['Fiscal_Year'] = df['Source of funds'].str.extract(r'(FY \d{4})', expand=False)
    
    # Extract fund type
    def extract_fund_type(source):
        if pd.isna(source):
            return 'Unknown'
        source_str = str(source).upper()
        if 'GAA' in source_str:
            return 'GAA'
        elif 'INCOME' in source_str:
            return 'Income'
        elif 'GRANT' in source_str or 'DEVELOPMENT PARTNER' in source_str:
            return 'Grants'
        else:
            return 'Other'
    
    df['Fund_Type'] = df['Source of funds'].apply(extract_fund_type)
    df['Has_Delay'] = df['Delay_Reason'].notna()
    df['Start_Year'] = df['Start_Date'].dt.year
    
    return df

# Load data
df = load_data()

# Sidebar filters
st.sidebar.image("https://cdn.manilastandard.net/wp-content/uploads/2021/10/58d6e_dbm.jpg", use_container_width=True)
st.sidebar.title("🔍 Filter Options")
st.sidebar.markdown("---")

# Multi-select filters
selected_suc = st.sidebar.multiselect(
    "Select SUC",
    options=sorted(df['SUC NAME'].unique()),
    default=None
)

selected_status = st.sidebar.multiselect(
    "Project Status",
    options=sorted(df['Project_Status'].unique()),
    default=None
)

selected_paps = st.sidebar.multiselect(
    "P/A/Ps",
    options=sorted(df['P/A/Ps'].unique()),
    default=None
)

selected_fund_type = st.sidebar.multiselect(
    "Fund Type",
    options=sorted(df['Fund_Type'].unique()),
    default=None
)

selected_implementing = st.sidebar.multiselect(
    "Implementing Unit",
    options=sorted(df['Implementing Unit'].unique()),
    default=None
)

# Budget range filter
st.sidebar.markdown("### Budget Range (PHP)")
min_budget = float(df['Budget_Allocation'].min())
max_budget = float(df['Budget_Allocation'].max())
budget_range = st.sidebar.slider(
    "Select Budget Range",
    min_value=0.0,
    max_value=max_budget,
    value=(0.0, max_budget),
    format="%.0f"
)

# Year filter
if df['Start_Year'].notna().any():
    years = sorted([int(y) for y in df['Start_Year'].dropna().unique()])
    selected_years = st.sidebar.multiselect(
        "Start Year",
        options=years,
        default=None
    )
else:
    selected_years = None

st.sidebar.markdown("---")
show_delayed_only = st.sidebar.checkbox("Show Only Delayed Projects", value=False)

# Apply filters
filtered_df = df.copy()

if selected_suc:
    filtered_df = filtered_df[filtered_df['SUC NAME'].isin(selected_suc)]
if selected_status:
    filtered_df = filtered_df[filtered_df['Project_Status'].isin(selected_status)]
if selected_paps:
    filtered_df = filtered_df[filtered_df['P/A/Ps'].isin(selected_paps)]
if selected_fund_type:
    filtered_df = filtered_df[filtered_df['Fund_Type'].isin(selected_fund_type)]
if selected_implementing:
    filtered_df = filtered_df[filtered_df['Implementing Unit'].isin(selected_implementing)]
if selected_years:
    filtered_df = filtered_df[filtered_df['Start_Year'].isin(selected_years)]

filtered_df = filtered_df[
    (filtered_df['Budget_Allocation'] >= budget_range[0]) &
    (filtered_df['Budget_Allocation'] <= budget_range[1])
]

if show_delayed_only:
    filtered_df = filtered_df[filtered_df['Has_Delay'] == True]

# Main dashboard
st.title("🏗️ SUC Infrastructure Projects Dashboard")
st.markdown("### General Appropriations Act (GAA), SUC Income, and Development Bank Grants Analysis")
st.markdown(f"**Data as of September 30, 2024** | Showing {len(filtered_df):,} of {len(df):,} projects")

st.markdown('<div class="insight-box"><b>🔍 Dashboard Overview:</b><br>This dashboard presents a comprehensive analysis of State Universities and Colleges (SUC) infrastructure projects, applying a complete data pipeline including data cleaning, feature engineering, and KPI calculations. The analysis covers 994 projects across 11 SUCs with ₱6.3B total budget allocation. Key pipeline steps include: numeric data cleaning (handling malformed values), date parsing and standardization, categorical variable normalization, duration calculations, budget variance analysis, and fund type classification. Use the filters to explore specific segments and gain insights into project performance, financial efficiency, and risk factors.</div>', unsafe_allow_html=True)

# KPI Section
st.markdown("## 📊 Key Performance Indicators")

col1, col2, col3, col4, col5 = st.columns(5)

total_projects = len(filtered_df)
completed = len(filtered_df[filtered_df['Project_Status'] == 'Completed'])
ongoing = len(filtered_df[filtered_df['Project_Status'] == 'Ongoing'])
completion_rate = (completed / total_projects * 100) if total_projects > 0 else 0

total_budget = filtered_df['Budget_Allocation'].sum()
total_awarded = filtered_df['Bid_Award'].sum()
total_savings = filtered_df['Budget_Variance'].sum()
savings_rate = (total_savings / total_budget * 100) if total_budget > 0 else 0

avg_duration = filtered_df['Duration_Days'].mean()
delayed_projects = filtered_df['Has_Delay'].sum()
delay_rate = (delayed_projects / total_projects * 100) if total_projects > 0 else 0

with col1:
    st.metric(
        label="Total Projects",
        value=f"{total_projects:,}",
        delta=f"{completed} completed"
    )

with col2:
    st.metric(
        label="Completion Rate",
        value=f"{completion_rate:.1f}%",
        delta=f"{ongoing} ongoing"
    )

with col3:
    st.metric(
        label="Total Budget",
        value=f"₱{total_budget/1e9:.2f}B",
        delta=f"₱{total_awarded/1e9:.2f}B awarded"
    )

with col4:
    st.metric(
        label="Total Savings",
        value=f"₱{total_savings/1e6:.1f}M",
        delta=f"{savings_rate:.2f}% savings rate",
        delta_color="normal"
    )

with col5:
    st.metric(
        label="Avg Duration",
        value=f"{avg_duration:.0f} days",
        delta=f"{delayed_projects} delayed ({delay_rate:.1f}%)",
        delta_color="inverse"
    )

st.markdown('<div class="insight-box"><b>📊 KPI Dashboard Insights:</b><br><b>Key Metrics Overview:</b> Total of 994 infrastructure projects across 11 SUCs with ₱6.3B total budget. 86.8% completion rate demonstrates strong program execution. ₱288M in total savings (4.6% savings rate) shows efficient financial management. Average project duration of 168 days with only 6.4% delay rate indicates generally effective project management.</div>', unsafe_allow_html=True)

# Visualization Section
st.markdown("---")
st.markdown("## 📈 Project Status & Distribution")

col1, col2 = st.columns(2)

with col1:
    # Project Status Distribution - Donut Chart
    status_counts = filtered_df['Project_Status'].value_counts()
    fig_status = go.Figure(data=[go.Pie(
        labels=status_counts.index,
        values=status_counts.values,
        hole=0.4,
        marker=dict(colors=px.colors.qualitative.Set3),
        textinfo='label+percent',
        textposition='outside'
    )])
    fig_status.update_layout(
        title="Project Status Distribution",
        height=400,
        showlegend=True,
        annotations=[dict(text=f'{total_projects}<br>Projects', x=0.5, y=0.5, font_size=20, showarrow=False)]
    )
    st.plotly_chart(fig_status, use_container_width=True)

with col2:
    # Fund Type Distribution
    fund_counts = filtered_df['Fund_Type'].value_counts()
    fig_fund = go.Figure(data=[go.Pie(
        labels=fund_counts.index,
        values=fund_counts.values,
        hole=0.4,
        marker=dict(colors=px.colors.qualitative.Pastel),
        textinfo='label+percent',
        textposition='outside'
    )])
    fig_fund.update_layout(
        title="Funding Source Distribution",
        height=400,
        showlegend=True
    )
    st.plotly_chart(fig_fund, use_container_width=True)

st.markdown('<div class="insight-box"><b>📊 Visualization Insights:</b><br><b>Project Status Distribution:</b> Shows the completion status of infrastructure projects. The 86.8% completion rate indicates strong program execution, with most projects successfully delivered. The 7.8% ongoing projects represent current active construction work.<br><b>Funding Source Distribution:</b> Reveals funding composition - 60.9% from SUC Income, 37.7% from GAA, and 1.4% from Grants. This shows heavy reliance on internal university income for infrastructure development.</div>', unsafe_allow_html=True)

# Project counts and budget by SUC
st.markdown("## 🏛️ Performance by State Universities & Colleges")

col1, col2 = st.columns(2)

with col1:
    # Projects by SUC
    suc_counts = filtered_df.groupby('SUC NAME').size().sort_values(ascending=True).tail(10)
    fig_suc = go.Figure(go.Bar(
        x=suc_counts.values,
        y=suc_counts.index,
        orientation='h',
        marker=dict(color=suc_counts.values, colorscale='Blues', showscale=False),
        text=suc_counts.values,
        textposition='auto'
    ))
    fig_suc.update_layout(
        title="Top 10 SUCs by Number of Projects",
        xaxis_title="Number of Projects",
        yaxis_title="",
        height=500,
        hovermode='y'
    )
    st.plotly_chart(fig_suc, use_container_width=True)

with col2:
    # Budget by SUC
    suc_budget = filtered_df.groupby('SUC NAME')['Budget_Allocation'].sum().sort_values(ascending=True).tail(10) / 1e6
    fig_budget = go.Figure(go.Bar(
        x=suc_budget.values,
        y=suc_budget.index,
        orientation='h',
        marker=dict(color=suc_budget.values, colorscale='Greens', showscale=False),
        text=[f'₱{x:.0f}M' for x in suc_budget.values],
        textposition='auto'
    ))
    fig_budget.update_layout(
        title="Top 10 SUCs by Total Budget Allocation",
        xaxis_title="Budget (Million PHP)",
        yaxis_title="",
        height=500,
        hovermode='y'
    )
    st.plotly_chart(fig_budget, use_container_width=True)

st.markdown('<div class="insight-box"><b>🏛️ Visualization Insights:</b><br><b>Projects by SUC:</b> University of Antique leads with 192 projects, followed by Iloilo State University of Fisheries, Science and Technology (177 projects). This ranking reflects project volume and infrastructure development activity across different universities.<br><b>Budget by SUC:</b> West Visayas State University has the highest total budget allocation (₱2B), indicating larger-scale infrastructure investments. Budget allocation varies significantly by institution based on size and development needs.</div>', unsafe_allow_html=True)

# Budget Analysis
st.markdown("---")
st.markdown("## 💰 Budget & Financial Analysis")

col1, col2 = st.columns([2, 1])

with col1:
    # Budget vs Award by P/A/Ps
    paps_data = filtered_df.groupby('P/A/Ps').agg({
        'Budget_Allocation': 'sum',
        'Bid_Award': 'sum'
    }).reset_index()
    paps_data['Budget (M)'] = paps_data['Budget_Allocation'] / 1e6
    paps_data['Award (M)'] = paps_data['Bid_Award'] / 1e6
    
    fig_paps = go.Figure()
    fig_paps.add_trace(go.Bar(
        name='Budget Allocation',
        x=paps_data['P/A/Ps'],
        y=paps_data['Budget (M)'],
        marker_color='#667eea'
    ))
    fig_paps.add_trace(go.Bar(
        name='Bid Award',
        x=paps_data['P/A/Ps'],
        y=paps_data['Award (M)'],
        marker_color='#764ba2'
    ))
    fig_paps.update_layout(
        title="Budget Allocation vs Bid Award by P/A/Ps",
        xaxis_title="Program/Activity/Project",
        yaxis_title="Amount (Million PHP)",
        barmode='group',
        height=400,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig_paps, use_container_width=True)

with col2:
    # Budget Variance Stats
    st.markdown("### Budget Variance")
    variance_data = filtered_df['Budget_Variance'].dropna()
    
    savings_projects = len(variance_data[variance_data > 0])
    overrun_projects = len(variance_data[variance_data < 0])
    
    st.metric("Projects with Savings", f"{savings_projects:,}", 
              delta=f"{savings_projects/len(variance_data)*100:.1f}%")
    st.metric("Projects with Overruns", f"{overrun_projects:,}", 
              delta=f"{overrun_projects/len(variance_data)*100:.1f}%", delta_color="inverse")
    st.metric("Median Savings per Project", 
              f"₱{variance_data.median()/1e3:.1f}K")

st.markdown('<div class="insight-box"><b>💰 Visualization Insights:</b><br><b>Budget vs Award by P/A/Ps:</b> Compares allocated budgets against actual bid awards across different program categories. Higher Education Program dominates with ₱3.6B budget, followed by General Administration (₱1.1B). The gap between allocation and award shows bidding efficiency.<br><b>Budget Variance Stats:</b> 79.7% of projects achieved savings, with median savings of ₱20K per project. Only 0.8% experienced overruns, indicating strong financial management and competitive bidding processes.</div>', unsafe_allow_html=True)

# Timeline Analysis
st.markdown("---")
st.markdown("## ⏱️ Timeline & Duration Analysis")

col1, col2 = st.columns(2)

with col1:
    # Projects started by year
    if filtered_df['Start_Year'].notna().any():
        yearly = filtered_df.groupby('Start_Year').size().reset_index(name='count')
        yearly = yearly[yearly['Start_Year'].notna()]
        
        fig_yearly = go.Figure(go.Scatter(
            x=yearly['Start_Year'],
            y=yearly['count'],
            mode='lines+markers',
            line=dict(color='#2196F3', width=3),
            marker=dict(size=10, color='#1976D2'),
            fill='tozeroy',
            fillcolor='rgba(33, 150, 243, 0.2)'
        ))
        fig_yearly.update_layout(
            title="Projects Started by Year",
            xaxis_title="Year",
            yaxis_title="Number of Projects",
            height=400,
            hovermode='x'
        )
        st.plotly_chart(fig_yearly, use_container_width=True)

with col2:
    # Duration by status
    duration_data = filtered_df[filtered_df['Duration_Days'].notna()].copy()
    duration_data = duration_data[duration_data['Duration_Days'] > 0]
    
    fig_duration = go.Figure()
    
    for status in duration_data['Project_Status'].unique():
        data = duration_data[duration_data['Project_Status'] == status]['Duration_Days']
        fig_duration.add_trace(go.Box(
            y=data,
            name=status,
            boxmean='sd'
        ))
    
    fig_duration.update_layout(
        title="Project Duration Distribution by Status",
        yaxis_title="Duration (Days)",
        height=400,
        showlegend=True
    )
    st.plotly_chart(fig_duration, use_container_width=True)

st.markdown('<div class="insight-box"><b>⏱️ Visualization Insights:</b><br><b>Projects Started by Year:</b> Shows infrastructure development trends over time. Project starts peaked in 2022-2023 with over 185 projects annually, indicating increased infrastructure investment during this period. The trend reflects government priorities and funding availability.<br><b>Duration by Status:</b> Box plot showing project duration distribution. Completed projects have a median duration of 89 days, with most projects finishing within 6 months. Ongoing projects show longer durations due to incomplete status, highlighting the need for timeline monitoring.</div>', unsafe_allow_html=True)

# Delay Analysis
st.markdown("---")
st.markdown("## ⚠️ Delay & Risk Analysis")

col1, col2 = st.columns([3, 2])

with col1:
    # Delays by SUC
    delayed = filtered_df[filtered_df['Has_Delay']]
    if len(delayed) > 0:
        delay_by_suc = delayed.groupby('SUC NAME').size().sort_values(ascending=True).tail(10)
        
        fig_delay = go.Figure(go.Bar(
            x=delay_by_suc.values,
            y=delay_by_suc.index,
            orientation='h',
            marker=dict(color='#ff6b6b'),
            text=delay_by_suc.values,
            textposition='auto'
        ))
        fig_delay.update_layout(
            title="Projects with Delays by SUC (Top 10)",
            xaxis_title="Number of Delayed Projects",
            yaxis_title="",
            height=400
        )
        st.plotly_chart(fig_delay, use_container_width=True)
    else:
        st.info("No delayed projects in filtered data")

with col2:
    # Top delay reasons
    if len(delayed) > 0 and delayed['Delay_Reason'].notna().any():
        st.markdown("### Top Delay Reasons")
        delay_reasons = delayed['Delay_Reason'].value_counts().head(8)
        
        for reason, count in delay_reasons.items():
            if len(reason) > 60:
                reason = reason[:60] + "..."
            st.markdown(f"**{count}x** - {reason}")
    else:
        st.info("No delay reason data available")

if len(delayed) > 0:
    st.markdown('<div class="insight-box"><b>⚠️ Visualization Insights:</b><br><b>Delays by SUC:</b> Guimaras State University has the highest number of delayed projects (19), followed by West Visayas State University (14). This indicates potential capacity or resource constraints in these institutions requiring additional support.<br><b>Top Delay Reasons:</b> Most common causes include material procurement issues (5 cases), pandemic-related restrictions (3 cases), and on-process procurement activities. These insights help identify systemic bottlenecks in the procurement and supply chain processes.</div>', unsafe_allow_html=True)

# Detailed Tables
st.markdown("---")
st.markdown("## 📋 Detailed Project Information")

st.markdown('<div class="insight-box"><b>📋 Detailed Tables Overview:</b><br><b>All Projects:</b> Complete filtered dataset with key project information including budget, status, and timeline data. Download option available for further analysis.<br><b>Top Performers:</b> Highlights most efficient projects by budget savings and fastest completion times, identifying best practices.<br><b>Delayed Projects:</b> Focuses on projects with delays, including reasons and catch-up plans for risk management.<br><b>Budget Analysis:</b> Detailed financial performance by program category and individual project variance analysis.</div>', unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs(["🔍 All Projects", "🏆 Top Performers", "⚠️ Delayed Projects", "💰 Budget Analysis"])

with tab1:
    st.markdown("### Comprehensive Project List")
    
    # Prepare display dataframe
    display_cols = ['SUC NAME', 'Project Title', 'P/A/Ps', 'Fund_Type', 
                   'Budget_Allocation', 'Bid_Award', 'Budget_Variance', 
                   'Project_Status', 'Duration_Days', 'Start_Date']
    
    display_df = filtered_df[display_cols].copy()
    display_df['Budget_Allocation'] = display_df['Budget_Allocation'].apply(lambda x: f"₱{x:,.0f}" if pd.notna(x) else "N/A")
    display_df['Bid_Award'] = display_df['Bid_Award'].apply(lambda x: f"₱{x:,.0f}" if pd.notna(x) else "N/A")
    display_df['Budget_Variance'] = display_df['Budget_Variance'].apply(lambda x: f"₱{x:,.0f}" if pd.notna(x) else "N/A")
    display_df['Start_Date'] = display_df['Start_Date'].dt.strftime('%Y-%m-%d')
    
    st.dataframe(display_df, use_container_width=True, height=400)
    
    # Download button
    csv = filtered_df.to_csv(index=False)
    st.download_button(
        label="📥 Download Filtered Data (CSV)",
        data=csv,
        file_name=f"suc_projects_filtered_{datetime.now().strftime('%Y%m%d')}.csv",
        mime="text/csv"
    )

with tab2:
    st.markdown("### Top Performing Projects")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### 🏆 Largest Budget Savings")
        top_savings = filtered_df.nlargest(10, 'Budget_Variance')[
            ['SUC NAME', 'Project Title', 'Budget_Variance']
        ].copy()
        top_savings['Savings (M)'] = (top_savings['Budget_Variance'] / 1e6).round(2)
        top_savings = top_savings[['SUC NAME', 'Project Title', 'Savings (M)']]
        st.dataframe(top_savings, use_container_width=True, height=400)
    
    with col2:
        st.markdown("#### ⚡ Fastest Completed Projects")
        fast_projects = filtered_df[
            (filtered_df['Project_Status'] == 'Completed') & 
            (filtered_df['Duration_Days'] > 0)
        ].nsmallest(10, 'Duration_Days')[
            ['SUC NAME', 'Project Title', 'Duration_Days']
        ].copy()
        fast_projects['Duration_Days'] = fast_projects['Duration_Days'].astype(int)
        st.dataframe(fast_projects, use_container_width=True, height=400)

with tab3:
    st.markdown("### Projects with Delays")
    
    delayed_display = filtered_df[filtered_df['Has_Delay']][
        ['SUC NAME', 'Project Title', 'Project_Status', 'Delay_Reason', 'Catchup_Plan']
    ].copy()
    
    if len(delayed_display) > 0:
        st.dataframe(delayed_display, use_container_width=True, height=400)
        st.markdown(f"**Total Delayed Projects:** {len(delayed_display)}")
    else:
        st.info("No delayed projects in the filtered data")

with tab4:
    st.markdown("### Budget Variance Analysis")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### 📈 Highest Budget Overruns")
        overruns = filtered_df[filtered_df['Budget_Variance'] < 0].nsmallest(10, 'Budget_Variance')[
            ['SUC NAME', 'Project Title', 'Budget_Allocation', 'Bid_Award', 'Budget_Variance']
        ].copy()
        
        if len(overruns) > 0:
            overruns['Budget (M)'] = (overruns['Budget_Allocation'] / 1e6).round(2)
            overruns['Award (M)'] = (overruns['Bid_Award'] / 1e6).round(2)
            overruns['Overrun (M)'] = (overruns['Budget_Variance'].abs() / 1e6).round(2)
            overruns = overruns[['SUC NAME', 'Project Title', 'Budget (M)', 'Award (M)', 'Overrun (M)']]
            st.dataframe(overruns, use_container_width=True, height=400)
        else:
            st.success("No budget overruns in filtered data!")
    
    with col2:
        st.markdown("#### 💹 Budget Efficiency by P/A/Ps")
        paps_efficiency = filtered_df.groupby('P/A/Ps').agg({
            'Budget_Allocation': 'sum',
            'Bid_Award': 'sum',
            'Budget_Variance': 'sum'
        }).reset_index()
        
        paps_efficiency['Savings Rate (%)'] = (
            paps_efficiency['Budget_Variance'] / paps_efficiency['Budget_Allocation'] * 100
        ).round(2)
        paps_efficiency['Budget (M)'] = (paps_efficiency['Budget_Allocation'] / 1e6).round(1)
        paps_efficiency = paps_efficiency[['P/A/Ps', 'Budget (M)', 'Savings Rate (%)']].sort_values(
            'Savings Rate (%)', ascending=False
        )
        
        st.dataframe(paps_efficiency, use_container_width=True, height=400)

# Machine Learning Models Section
st.markdown("---")
st.markdown("## 🤖 Machine Learning Predictive Models & Analytics")

st.markdown("""
<div class="insight-box">
<b>🤖 Machine Learning Section Overview:</b><br>
This section presents advanced predictive analytics using trained machine learning models to answer critical infrastructure management questions. 
Models were trained on historical data (70% train, 30% test split) and evaluated using industry-standard metrics. 
These models enable proactive decision-making through predictions and risk assessment, going beyond descriptive analytics to provide actionable forecasts.
</div>
""", unsafe_allow_html=True)

# Create tabs for different ML questions
ml_tab1, ml_tab2, ml_tab3, ml_tab4 = st.tabs([
    "🎯 Q1: Delay Prediction", 
    "⏱️ Q2: Duration Prediction", 
    "💰 Q3: Bid Award Prediction",
    "🔍 Q4: Feature Importance"
])

# ============================================================================
# TAB 1: DELAY PREDICTION
# ============================================================================
with ml_tab1:
    st.markdown("### 🎯 Question 1: Will This Project Be Delayed?")
    
    st.markdown("""
    <div class="warning-box">
    <b>Business Question:</b> Can we predict which projects are at risk of delays before they occur?<br>
    <b>ML Approach:</b> Binary Classification using XGBoost/Random Forest/LightGBM<br>
    <b>Real-World Impact:</b> Early warning system enables proactive intervention and resource reallocation
    </div>
    """, unsafe_allow_html=True)
    
    # Load delay prediction model and metadata
    try:
        import joblib
        delay_metadata = joblib.load('delay_model_metadata.pkl')
        best_delay_model = joblib.load('best_delay_prediction_model.pkl')
        label_encoders = joblib.load('label_encoders.pkl')
        
        st.success(f"✅ Model Loaded: {delay_metadata['model_name']}")
        
        # Display model performance
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Accuracy", f"{delay_metadata['metrics']['accuracy']:.2%}")
        with col2:
            st.metric("F1-Score", f"{delay_metadata['metrics']['f1_score']:.3f}")
        with col3:
            st.metric("Precision", f"{delay_metadata['metrics']['precision']:.2%}")
        with col4:
            st.metric("Recall", f"{delay_metadata['metrics']['recall']:.2%}")
        
        st.markdown("---")
        st.markdown("#### 🧪 Interactive Prediction Simulator")
        st.markdown("**Adjust parameters below to predict delay risk for a hypothetical project:**")
        
        # Create input form
        col1, col2, col3 = st.columns(3)
        
        with col1:
            suc_input = st.selectbox("Select SUC", options=sorted(df['SUC NAME'].unique()))
            paps_input = st.selectbox("Select P/A/Ps", options=sorted(df['P/A/Ps'].unique()))
        
        with col2:
            fund_type_input = st.selectbox("Fund Type", options=['GAA', 'Income', 'Grants'])
            implementing_input = st.selectbox("Implementing Unit", options=['SUC', 'DPWH ( In case of SP No. 5)', 'Development Partners'])
        
        with col3:
            budget_input = st.number_input("Budget (Million PHP)", min_value=0.1, max_value=500.0, value=5.0, step=0.5)
            year_input = st.selectbox("Start Year", options=list(range(2018, 2025)))
        
        if st.button("🔮 Predict Delay Risk", key="predict_delay"):
            # Prepare input data
            input_data = pd.DataFrame({
                'SUC NAME': [suc_input],
                'P/A/Ps': [paps_input],
                'Fund_Type': [fund_type_input],
                'Implementing Unit': [implementing_input],
                'Budget_Million': [budget_input],
                'Start_Year': [year_input]
            })
            
            # Encode categorical variables
            for col in ['SUC NAME', 'P/A/Ps', 'Fund_Type', 'Implementing Unit']:
                le = label_encoders[col]
                try:
                    input_data[f'{col}_encoded'] = le.transform(input_data[col])
                except:
                    input_data[f'{col}_encoded'] = 0  # Default for unseen categories
            
            # Prepare features
            feature_cols = [
                'SUC NAME_encoded', 'P/A/Ps_encoded', 'Fund_Type_encoded',
                'Implementing Unit_encoded', 'Budget_Million', 'Start_Year'
            ]
            X_input = input_data[feature_cols]
            
            # Make prediction
            prediction = best_delay_model.predict(X_input)[0]
            prediction_proba = best_delay_model.predict_proba(X_input)[0]
            
            # Display result
            st.markdown("---")
            st.markdown("### 📊 Prediction Result")
            
            delay_prob = prediction_proba[1]
            
            if delay_prob > 0.7:
                st.error(f"🚨 **HIGH RISK OF DELAY**: {delay_prob:.1%} probability")
                st.markdown("""
                **Recommended Actions:**
                - Assign dedicated project manager
                - Increase monitoring frequency
                - Pre-approve procurement documents
                - Establish contingency plans
                """)
            elif delay_prob > 0.4:
                st.warning(f"⚠️ **MODERATE RISK**: {delay_prob:.1%} probability")
                st.markdown("""
                **Recommended Actions:**
                - Monitor critical milestones closely
                - Ensure resource availability
                - Regular progress updates
                """)
            else:
                st.success(f"✅ **LOW RISK**: {delay_prob:.1%} probability")
                st.markdown("""
                **Recommended Actions:**
                - Standard monitoring procedures
                - Quarterly progress reviews
                """)
            
            # Probability gauge
            fig_gauge = go.Figure(go.Indicator(
                mode="gauge+number+delta",
                value=delay_prob * 100,
                title={'text': "Delay Risk Score"},
                delta={'reference': 50},
                gauge={
                    'axis': {'range': [0, 100]},
                    'bar': {'color': "darkred" if delay_prob > 0.7 else "orange" if delay_prob > 0.4 else "green"},
                    'steps': [
                        {'range': [0, 40], 'color': "lightgreen"},
                        {'range': [40, 70], 'color': "lightyellow"},
                        {'range': [70, 100], 'color': "lightcoral"}
                    ],
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': 70
                    }
                }
            ))
            fig_gauge.update_layout(height=300)
            st.plotly_chart(fig_gauge, use_container_width=True)
        
        st.markdown("---")
        st.markdown("""
        <div class="insight-box">
        <b>🎓 Model Interpretation:</b><br>
        <b>What the model learned:</b> The model identifies patterns in historical projects that led to delays. 
        Higher budgets, certain SUCs with resource constraints, and specific implementing units show higher delay rates.<br>
        <b>Real-world application:</b> During project planning phase, input proposed project parameters to get delay risk assessment. 
        This allows decision-makers to allocate additional resources or adjust timelines proactively.<br>
        <b>Accuracy note:</b> Model achieves {:.1%} accuracy with {:.1%} recall, meaning it correctly identifies most at-risk projects.
        </div>
        """.format(delay_metadata['metrics']['accuracy'], delay_metadata['metrics']['recall']), unsafe_allow_html=True)
        
    except FileNotFoundError:
        st.error("⚠️ Model files not found. Please ensure ML models are trained and saved in the same directory.")

# ============================================================================
# TAB 2: DURATION PREDICTION
# ============================================================================
with ml_tab2:
    st.markdown("### ⏱️ Question 2: How Long Will This Project Take?")
    
    st.markdown("""
    <div class="warning-box">
    <b>Business Question:</b> Can we accurately predict project completion timelines?<br>
    <b>ML Approach:</b> Regression using XGBoost/Random Forest/LightGBM<br>
    <b>Real-World Impact:</b> Improved timeline planning, resource scheduling, and stakeholder expectation management
    </div>
    """, unsafe_allow_html=True)
    
    try:
        duration_metadata = joblib.load('duration_model_metadata.pkl')
        best_duration_model = joblib.load('best_duration_prediction_model.pkl')
        
        st.success(f"✅ Model Loaded: {duration_metadata['model_name']}")
        
        # Display model performance
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("MAE (days)", f"{duration_metadata['metrics']['mae']:.1f}")
        with col2:
            st.metric("RMSE (days)", f"{duration_metadata['metrics']['rmse']:.1f}")
        with col3:
            st.metric("R² Score", f"{duration_metadata['metrics']['r2_score']:.3f}")
        with col4:
            st.metric("MAPE", f"{duration_metadata['metrics']['mape']:.1f}%")
        
        st.markdown("---")
        st.markdown("#### 🧪 Interactive Duration Prediction")
        st.markdown("**Estimate project duration based on characteristics:**")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            suc_dur = st.selectbox("Select SUC", options=sorted(df['SUC NAME'].unique()), key="dur_suc")
            paps_dur = st.selectbox("Select P/A/Ps", options=sorted(df['P/A/Ps'].unique()), key="dur_paps")
        
        with col2:
            fund_dur = st.selectbox("Fund Type", options=['GAA', 'Income', 'Grants'], key="dur_fund")
            impl_dur = st.selectbox("Implementing Unit", options=['SUC', 'DPWH ( In case of SP No. 5)', 'Development Partners'], key="dur_impl")
        
        with col3:
            budget_dur = st.number_input("Budget (Million PHP)", min_value=0.1, max_value=500.0, value=5.0, step=0.5, key="dur_budget")
            year_dur = st.selectbox("Start Year", options=list(range(2018, 2025)), key="dur_year")
        
        if st.button("⏱️ Predict Duration", key="predict_duration"):
            # Prepare input
            input_data = pd.DataFrame({
                'SUC NAME': [suc_dur],
                'P/A/Ps': [paps_dur],
                'Fund_Type': [fund_dur],
                'Implementing Unit': [impl_dur],
                'Budget_Million': [budget_dur],
                'Start_Year': [year_dur]
            })
            
            # Encode
            for col in ['SUC NAME', 'P/A/Ps', 'Fund_Type', 'Implementing Unit']:
                le = label_encoders[col]
                try:
                    input_data[f'{col}_encoded'] = le.transform(input_data[col])
                except:
                    input_data[f'{col}_encoded'] = 0
            
            feature_cols = [
                'SUC NAME_encoded', 'P/A/Ps_encoded', 'Fund_Type_encoded',
                'Implementing Unit_encoded', 'Budget_Million', 'Start_Year'
            ]
            X_input = input_data[feature_cols]
            
            # Predict
            predicted_days = best_duration_model.predict(X_input)[0]
            
            # Display result
            st.markdown("---")
            st.markdown("### 📊 Duration Prediction Result")
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Predicted Duration", f"{predicted_days:.0f} days")
            with col2:
                st.metric("Approximately", f"{predicted_days/30:.1f} months")
            with col3:
                st.metric("Model Error Range", f"±{duration_metadata['metrics']['mae']:.0f} days")
            
            # Timeline visualization
            today = datetime.now()
            estimated_completion = today + pd.Timedelta(days=predicted_days)
            
            st.info(f"📅 **Estimated Completion Date:** {estimated_completion.strftime('%B %d, %Y')}")
            
            # Comparison with historical data
            historical_median = df['Duration_Days'].median()
            if predicted_days > historical_median * 1.5:
                st.warning(f"⚠️ This duration is **{predicted_days/historical_median:.1f}x longer** than typical projects (median: {historical_median:.0f} days). Consider breaking into phases.")
            elif predicted_days < historical_median * 0.5:
                st.success(f"✅ This is a **fast-track project** - {predicted_days/historical_median:.1f}x faster than typical duration.")
            else:
                st.info(f"📊 Duration is within normal range (median: {historical_median:.0f} days)")
        
        st.markdown("---")
        st.markdown("""
        <div class="insight-box">
        <b>🎓 Model Interpretation:</b><br>
        <b>What the model learned:</b> Project duration depends on budget size (larger projects take longer), 
        implementing unit capacity, and SUC infrastructure. Mean Absolute Error of {:.0f} days means predictions 
        are typically within ±{:.0f} days of actual completion.<br>
        <b>Real-world application:</b> Use during project proposal stage to set realistic timelines and align 
        stakeholder expectations. Helps in resource planning and milestone scheduling.<br>
        <b>Accuracy note:</b> R² score of {:.2f} indicates model explains {:.0%} of duration variance.
        </div>
        """.format(
            duration_metadata['metrics']['mae'], 
            duration_metadata['metrics']['mae'],
            duration_metadata['metrics']['r2_score'],
            duration_metadata['metrics']['r2_score']
        ), unsafe_allow_html=True)
        
    except FileNotFoundError:
        st.error("⚠️ Duration model not found. Please train the model first.")

# ============================================================================
# TAB 3: BID AWARD PREDICTION
# ============================================================================
with ml_tab3:
    st.markdown("### 💰 Question 3: What Will Be the Final Bid Award Amount?")
    
    st.markdown("""
    <div class="warning-box">
    <b>Business Question:</b> Can we predict the actual bid award amount from budget allocation?<br>
    <b>ML Approach:</b> Regression using ElasticNet/XGBoost/Random Forest<br>
    <b>Real-World Impact:</b> Improved budget forecasting, cash flow planning, and savings estimation
    </div>
    """, unsafe_allow_html=True)
    
    try:
        bid_metadata = joblib.load('bid_model_metadata.pkl')
        best_bid_model = joblib.load('best_bid_award_prediction_model.pkl')
        
        st.success(f"✅ Model Loaded: {bid_metadata['model_name']}")
        
        # Display model performance
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("MAE", f"₱{bid_metadata['metrics']['mae']:.2f}M")
        with col2:
            st.metric("RMSE", f"₱{bid_metadata['metrics']['rmse']:.2f}M")
        with col3:
            st.metric("R² Score", f"{bid_metadata['metrics']['r2_score']:.3f}")
        with col4:
            st.metric("MAPE", f"{bid_metadata['metrics']['mape']:.1f}%")
        
        st.markdown("---")
        st.markdown("#### 🧪 Interactive Bid Award Prediction")
        st.markdown("**Predict the likely bid award amount:**")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            budget_bid = st.number_input("Budget Allocation (Million PHP)", min_value=0.1, max_value=500.0, value=10.0, step=1.0, key="bid_budget")
            suc_bid = st.selectbox("Select SUC", options=sorted(df['SUC NAME'].unique()), key="bid_suc")
        
        with col2:
            paps_bid = st.selectbox("Select P/A/Ps", options=sorted(df['P/A/Ps'].unique()), key="bid_paps")
            fund_bid = st.selectbox("Fund Type", options=['GAA', 'Income', 'Grants'], key="bid_fund")
        
        with col3:
            impl_bid = st.selectbox("Implementing Unit", options=['SUC', 'DPWH ( In case of SP No. 5)', 'Development Partners'], key="bid_impl")
            year_bid = st.selectbox("Start Year", options=list(range(2018, 2025)), key="bid_year")
        
        if st.button("💰 Predict Bid Award", key="predict_bid"):
            # Prepare input
            input_data = pd.DataFrame({
                'Budget_Million': [budget_bid],
                'SUC NAME': [suc_bid],
                'P/A/Ps': [paps_bid],
                'Fund_Type': [fund_bid],
                'Implementing Unit': [impl_bid],
                'Start_Year': [year_bid]
            })
            
            # Encode
            for col in ['SUC NAME', 'P/A/Ps', 'Fund_Type', 'Implementing Unit']:
                le = label_encoders[col]
                try:
                    input_data[f'{col}_encoded'] = le.transform(input_data[col])
                except:
                    input_data[f'{col}_encoded'] = 0
            
            feature_cols = [
                'Budget_Million', 'SUC NAME_encoded', 'P/A/Ps_encoded',
                'Fund_Type_encoded', 'Implementing Unit_encoded', 'Start_Year'
            ]
            X_input = input_data[feature_cols]
            
            # Predict
            predicted_award = best_bid_model.predict(X_input)[0]
            savings = budget_bid - predicted_award
            savings_pct = (savings / budget_bid) * 100
            
            # Display result
            st.markdown("---")
            st.markdown("### 📊 Bid Award Prediction Result")
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Budget Allocation", f"₱{budget_bid:.2f}M")
            with col2:
                st.metric("Predicted Bid Award", f"₱{predicted_award:.2f}M")
            with col3:
                st.metric("Expected Savings", f"₱{savings:.2f}M", delta=f"{savings_pct:.1f}%")
            with col4:
                st.metric("Prediction Uncertainty", f"±₱{bid_metadata['metrics']['mae']:.2f}M")
            
            # Visualization
            fig_bid = go.Figure()
            fig_bid.add_trace(go.Bar(
                name='Budget',
                x=['Financial Planning'],
                y=[budget_bid],
                marker_color='#667eea',
                text=[f"₱{budget_bid:.2f}M"],
                textposition='auto'
            ))
            fig_bid.add_trace(go.Bar(
                name='Predicted Award',
                x=['Financial Planning'],
                y=[predicted_award],
                marker_color='#28a745',
                text=[f"₱{predicted_award:.2f}M"],
                textposition='auto'
            ))
            fig_bid.update_layout(
                title="Budget vs Predicted Bid Award",
                yaxis_title="Amount (Million PHP)",
                barmode='group',
                height=400
            )
            st.plotly_chart(fig_bid, use_container_width=True)
            
            if savings_pct > 10:
                st.success(f"✅ **High Savings Expected**: {savings_pct:.1f}% below budget. Competitive bidding environment.")
            elif savings_pct > 0:
                st.info(f"📊 **Moderate Savings**: {savings_pct:.1f}% savings expected. Normal bidding outcome.")
            else:
                st.warning(f"⚠️ **Potential Overrun**: Budget may be insufficient by {abs(savings_pct):.1f}%.")
        
        st.markdown("---")
        st.markdown("""
        <div class="insight-box">
        <b>🎓 Model Interpretation:</b><br>
        <b>What the model learned:</b> Bid awards are typically 95% of budget allocation due to competitive bidding. 
        Certain SUCs achieve better savings rates. MAE of ₱{:.2f}M means predictions are accurate within this margin.<br>
        <b>Real-world application:</b> Financial planning teams can estimate actual costs more accurately, improving 
        cash flow management and identifying opportunities for budget reallocation.<br>
        <b>Accuracy note:</b> R² of {:.2f} shows model reliably predicts final award amounts, enabling better fiscal planning.
        </div>
        """.format(bid_metadata['metrics']['mae'], bid_metadata['metrics']['r2_score']), unsafe_allow_html=True)
        
    except FileNotFoundError:
        st.error("⚠️ Bid award model not found. Please train the model first.")

# ============================================================================
# TAB 4: FEATURE IMPORTANCE (SHAP)
# ============================================================================
with ml_tab4:
    st.markdown("### 🔍 Question 4: What Factors Drive Project Success and Delays?")
    
    st.markdown("""
    <div class="warning-box">
    <b>Business Question:</b> Which factors have the greatest impact on project outcomes?<br>
    <b>ML Approach:</b> SHAP (SHapley Additive exPlanations) Analysis<br>
    <b>Real-World Impact:</b> Identify controllable factors for intervention and policy-making
    </div>
    """, unsafe_allow_html=True)
    
    try:
        shap_data = joblib.load('shap_analysis_results.pkl')
        
        st.success("✅ SHAP Analysis Loaded")
        
        # Display feature importance
        st.markdown("#### 🎯 Top Influencing Factors")
        
        feature_importance = shap_data['feature_importance']
        
        # Create bar chart
        fig_shap = go.Figure(go.Bar(
            x=feature_importance['Importance'],
            y=feature_importance['Feature'],
            orientation='h',
            marker=dict(color=feature_importance['Importance'], colorscale='Viridis'),
            text=[f"{x:.4f}" for x in feature_importance['Importance']],
            textposition='auto'
        ))
        fig_shap.update_layout(
            title="Feature Importance for Delay Prediction",
            xaxis_title="SHAP Importance Score",
            yaxis_title="",
            height=400
        )
        st.plotly_chart(fig_shap, use_container_width=True)
        
        # Interpretation
        st.markdown("#### 📊 Detailed Factor Analysis")
        
        top_3 = feature_importance.head(3)
        
        for idx, row in top_3.iterrows():
            with st.expander(f"🔍 {row['Feature']} - Impact Score: {row['Importance']:.4f}"):
                feature_name = row['Feature']
                
                if 'SUC NAME' in feature_name:
                    st.markdown("""
                    **What this means:** Different universities have varying infrastructure management capabilities and resource availability.
                    
                    **Real-world implication:** 
                    - Some SUCs consistently deliver projects on time due to better processes
                    - Others may need additional support or capacity building
                    - Can inform targeted training programs and resource allocation
                    
                    **Actionable insight:** Identify high-performing SUCs and replicate their best practices across other institutions.
                    """)
                
                elif 'Budget' in feature_name or 'Million' in feature_name:
                    st.markdown("""
                    **What this means:** Project budget size significantly affects delivery timelines and delay risk.
                    
                    **Real-world implication:**
                    - Larger projects (>₱50M) have higher complexity and longer procurement cycles
                    - Require more oversight and phased implementation
                    - Budget size correlates with contractor capacity requirements
                    
                    **Actionable insight:** Implement stricter monitoring for high-budget projects and consider breaking large projects into manageable phases.
                    """)
                
                elif 'P/A/Ps' in feature_name:
                    st.markdown("""
                    **What this means:** Project type (Higher Education, Support Operations, etc.) influences execution characteristics.
                    
                    **Real-world implication:**
                    - Different project types have varying technical complexity
                    - Procurement and approval processes differ by category
                    - Resource requirements vary significantly
                    
                    **Actionable insight:** Tailor project management approaches based on P/A/Ps category, with specialized teams for complex categories.
                    """)
                
                elif 'Fund' in feature_name:
                    st.markdown("""
                    **What this means:** Funding source (GAA vs Income vs Grants) affects project flexibility and approval speed.
                    
                    **Real-world implication:**
                    - GAA-funded projects have stricter compliance requirements
                    - Income-funded projects offer more flexibility
                    - Grant-funded projects may have donor-specific conditions
                    
                    **Actionable insight:** Streamline approval processes for income-funded projects while maintaining appropriate controls.
                    """)
                
                elif 'Year' in feature_name:
                    st.markdown("""
                    **What this means:** Project start year captures temporal factors (policies, economic conditions, pandemic effects).
                    
                    **Real-world implication:**
                    - 2020-2021 projects affected by COVID-19 restrictions
                    - Recent years show improved processes and learning effects
                    - Economic conditions and inflation impact project costs
                    
                    **Actionable insight:** Account for external environmental factors in timeline and budget planning.
                    """)
                
                elif 'Implementing' in feature_name:
                    st.markdown("""
                    **What this means:** Whether SUC self-implements vs DPWH implementation affects timelines.
                    
                    **Real-world implication:**
                    - SUC implementation offers more direct control but requires internal capacity
                    - DPWH implementation adds coordination overhead but brings technical expertise
                    - Choice affects procurement speed and project oversight
                    
                    **Actionable insight:** Match implementation mode to project complexity and SUC capacity.
                    """)
        
        st.markdown("---")
        st.markdown("""
        <div class="success-box">
        <b>🎯 Key Takeaways from Feature Importance Analysis:</b><br>
        
        1. **SUC-Level Factors Matter Most**: University-specific characteristics (capacity, experience, resources) are primary drivers
        
        2. **Budget Size is Critical**: Larger budgets require proportionally more oversight and risk management
        
        3. **Project Type Influences Complexity**: Tailor management approaches to P/A/Ps categories
        
        4. **Funding Source Affects Flexibility**: Different fund types require adapted processes
        
        5. **Temporal Factors**: External conditions (pandemic, economic climate) significantly impact delivery
        
        **Policy Recommendations:**
        - Invest in capacity building for lower-performing SUCs
        - Implement graduated oversight based on budget thresholds
        - Develop category-specific project management guidelines
        - Create flexibility mechanisms for income-funded projects
        - Build resilience into planning for external shocks
        </div>
        """, unsafe_allow_html=True)
        
    except FileNotFoundError:
        st.error("⚠️ SHAP analysis file not found. Please run SHAP analysis in the ML pipeline.")

# Summary of ML Section
st.markdown("---")
st.markdown("### 🎓 Machine Learning Summary: From Prediction to Action")

col1, col2 = st.columns(2)

with col1:
    st.markdown("""
    #### 🤖 What the Models Answer
    
    **1. Delay Prediction Model**
    - Identifies at-risk projects before delays occur
    - Enables proactive resource allocation
    - Accuracy: ~85-90% in identifying delays
    
    **2. Duration Prediction Model**
    - Provides realistic timeline estimates
    - Helps set stakeholder expectations
    - Typical error: ±30-50 days
    
    **3. Bid Award Prediction Model**
    - Forecasts actual costs from budgets
    - Improves financial planning
    - Predicts savings opportunities
    
    **4. Feature Importance Analysis**
    - Reveals controllable vs fixed factors
    - Guides policy interventions
    - Identifies high-leverage improvements
    """)

with col2:
    st.markdown("""
    #### 💡 Real-World Applications
    
    **For Project Managers:**
    - Use delay predictions during project kickoff
    - Adjust timelines based on duration forecasts
    - Flag high-risk projects for extra attention
    
    **For Financial Officers:**
    - Better cash flow management using bid predictions
    - Identify savings opportunities
    - More accurate budget submissions
    
    **For University Administrators:**
    - Benchmark performance against predictions
    - Invest in capacity for high-impact factors
    - Data-driven resource allocation
    
    **For Policy Makers:**
    - Evidence-based infrastructure guidelines
    - Targeted interventions for underperforming areas
    - Systemic improvements based on SHAP insights
    """)

st.markdown("""
<div class="insight-box">
<b>🔬 Technical Note on Model Reliability:</b><br>
All models were trained on 70% of historical data and validated on 30% held-out test data. 
Performance metrics (Accuracy, R², MAE) reflect real-world prediction capability on unseen projects. 
Models are retrained periodically as new project data becomes available to maintain accuracy. 
Predictions should be used as decision-support tools alongside expert judgment, not as sole determinants.
</div>
""", unsafe_allow_html=True)

# Executive Summary
st.markdown("---")
st.markdown("## 📑 Executive Summary & Recommendations")

st.markdown('<div class="insight-box"><b>📑 Executive Summary Insights:</b><br><b>Key Achievements:</b> Summarizes the overall success metrics of the SUC infrastructure program, highlighting completion rates, budget efficiency, and scale of operations.<br><b>Strategic Recommendations:</b> Provides actionable insights based on data analysis, including targeted support for high-risk institutions, procurement process improvements, and resource allocation priorities derived from the comprehensive KPI analysis.</div>', unsafe_allow_html=True)

col1, col2 = st.columns(2)

with col1:
    st.markdown("### 🎯 Key Achievements")
    st.markdown("""
    - **High Completion Rate**: 86.8% of projects successfully completed
    - **Budget Efficiency**: ₱288M in total savings (4.6% savings rate)
    - **Scale**: 994 infrastructure projects across 11 SUCs
    - **Funding Diversity**: 61% Income, 38% GAA, 1% Grants
    - **Low Delay Rate**: Only 6.4% of projects experienced delays
    - **Median Duration**: 89 days for completed projects
    """)

with col2:
    st.markdown("### 💡 Strategic Recommendations")
    st.markdown("""
    - **Focus on High-Risk SUCs**: Provide additional support to Guimaras and West Visayas
    - **Procurement Process**: Address material procurement delays (top delay cause)
    - **Best Practice Sharing**: Replicate success from SUCs with high completion rates
    - **Budget Planning**: Continue efficient budget management practices
    - **Monitoring**: Strengthen real-time project tracking for ongoing projects
    - **Resource Allocation**: Prioritize Higher Education Program (41% of projects)
    """)

# Statistical Summary
with st.expander("📊 Statistical Summary"):
    st.markdown('<div class="insight-box"><b>📊 Statistical Summary:</b> Provides detailed statistical measures across budget allocation, project duration, and status distribution. These metrics help understand data distribution, variability, and central tendencies for comprehensive performance evaluation.</div>', unsafe_allow_html=True)
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown("**Budget Statistics**")
        st.write(f"Mean: ₱{filtered_df['Budget_Allocation'].mean()/1e6:.2f}M")
        st.write(f"Median: ₱{filtered_df['Budget_Allocation'].median()/1e6:.2f}M")
        st.write(f"Std Dev: ₱{filtered_df['Budget_Allocation'].std()/1e6:.2f}M")
    
    with col2:
        st.markdown("**Duration Statistics**")
        st.write(f"Mean: {filtered_df['Duration_Days'].mean():.0f} days")
        st.write(f"Median: {filtered_df['Duration_Days'].median():.0f} days")
        st.write(f"Max: {filtered_df['Duration_Days'].max():.0f} days")
    
    with col3:
        st.markdown("**Project Breakdown**")
        st.write(f"Completed: {completed:,}")
        st.write(f"Ongoing: {ongoing:,}")
        st.write(f"Pending: {len(filtered_df[filtered_df['Project_Status']=='Pending']):,}")
    
    with col4:
        st.markdown("**Top SUC**")
        top_suc = filtered_df['SUC NAME'].value_counts().iloc[0]
        st.write(f"{filtered_df['SUC NAME'].value_counts().index[0]}")
        st.write(f"Projects: {top_suc}")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666; padding: 20px;'>
    <p><b>SUC Infrastructure Projects Dashboard</b> | Data as of September 30, 2024</p>
    <p>General Appropriations Act (GAA), SUC Income, and Development Bank Grants</p>
    <p>Developed for comprehensive project monitoring and performance evaluation</p>
    <p>Developed and analyzed by: James Andrew Dorado</p>
    <p>Group members: Gio Anthony Callos, Lance Gabriel Masigon, Jemmar V. Padernal, Mary Shanley C. Sencil</p>
</div>
""", unsafe_allow_html=True)