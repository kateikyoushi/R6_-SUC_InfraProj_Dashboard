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