# SUC Infrastructure Projects Dashboard

A comprehensive Streamlit dashboard for analyzing and monitoring State Universities and Colleges (SUC) infrastructure projects funded through General Appropriations Act (GAA), SUC Income, and Development Bank Grants.

## 📊 Overview

This interactive dashboard provides detailed insights into infrastructure project performance across 11 Philippine State Universities and Colleges. It applies a complete data pipeline including data cleaning, feature engineering, and KPI calculations to transform raw project data into actionable insights for project monitoring and performance evaluation.

## ✨ Features

### 🔍 Interactive Filtering
- Filter by State University/College (SUC)
- Project status filtering (Completed, Ongoing, Pending, etc.)
- Program/Activity/Project (P/A/Ps) filtering
- Funding source filtering (GAA, Income, Grants)
- Budget range selection
- Year-based filtering
- Delayed projects toggle

### 📈 Comprehensive Analytics

#### Key Performance Indicators (KPIs)
- Total projects and completion rates
- Budget allocation and savings analysis
- Average project duration
- Delay rate monitoring

#### Visualizations
- **Project Status Distribution**: Donut chart showing completion status breakdown
- **Funding Source Distribution**: Funding composition analysis
- **SUC Performance**: Project counts and budget allocation by university
- **Budget Analysis**: Budget vs. award comparison by program categories
- **Timeline Analysis**: Project starts by year and duration distributions
- **Risk Analysis**: Delay analysis by institution and common delay reasons

#### Detailed Data Tables
- Complete project listings with download capability
- Top performers (budget savings and fastest completions)
- Delayed projects with reasons and catch-up plans
- Budget variance analysis

### 📋 Data Pipeline Applied

The dashboard implements a comprehensive data processing pipeline:

1. **Data Loading & Cleaning**
   - Column name standardization
   - Numeric data cleaning (handling malformed values like "4,998.995.20")
   - Date parsing and Excel serial date conversion

2. **Feature Engineering**
   - Project duration calculations
   - Budget variance analysis (savings/overruns)
   - Funding type classification (GAA/Income/Grants)
   - Delay flag identification

3. **KPI Calculations**
   - Completion rates and status breakdowns
   - Budget efficiency metrics
   - Duration statistics
   - Risk indicators

## 🚀 Installation

### Prerequisites
- Python 3.8 or higher
- pip package manager

### Local Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/your-username/suc-infrastructure-dashboard.git
   cd suc-infrastructure-dashboard
   ```

2. **Create a virtual environment (recommended)**
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Place data file**
   - Ensure `INFRA_SUM.csv` is in the same directory as `SUC.py`
   - The CSV should contain the infrastructure project data

5. **Run the dashboard**
   ```bash
   streamlit run SUC.py
   ```

6. **Access the dashboard**
   - Open your browser to `http://localhost:8501`

## 📁 Data Requirements

### INFRA_SUM.csv Structure

The dashboard expects a CSV file with the following key columns:

| Column | Description | Type |
|--------|-------------|------|
| SUC NAME | State University/College name | String |
| P/A/Ps | Program/Activity/Project category | String |
| Project Title | Project description | String |
| Source of funds | Funding source description | String |
| Implementing Unit | Responsible unit | String |
| Development Partner | External partners (if any) | String |
| Budget_Allocation | Allocated budget amount | Numeric |
| Bid_Award | Awarded bid amount | Numeric |
| Start_Date | Project start date | Date |
| Completion_Date | Project completion date | Date |
| Project_Status | Current status | String |
| Delay_Reason | Reason for delays (if any) | String |
| Catch-up_Plan | Remediation plans | String |

### Data Quality Notes
- Budget amounts may contain commas and malformed decimals
- Dates may be in Excel serial format or standard date formats
- Status values need standardization
- Missing values are handled gracefully

## 🌐 Deployment

### Streamlit Cloud

1. **Push to GitHub**
   ```bash
   git add .
   git commit -m "Initial commit"
   git push origin main
   ```

2. **Deploy on Streamlit Cloud**
   - Go to [share.streamlit.io](https://share.streamlit.io)
   - Connect your GitHub repository
   - Set main file path to `SUC.py`
   - Deploy

### Other Deployment Options

#### Heroku
1. Create `Procfile`:
   ```
   web: streamlit run SUC.py --server.port $PORT --server.headless true
   ```

2. Create `setup.sh`:
   ```bash
   mkdir -p ~/.streamlit/
   echo "[server]
   headless = true
   port = $PORT
   " > ~/.streamlit/config.toml
   ```

#### Docker
```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8501

CMD ["streamlit", "run", "SUC.py", "--server.address", "0.0.0.0"]
```

## 📂 Project Structure

```
suc-infrastructure-dashboard/
│
├── SUC.py                    # Main Streamlit application
├── requirements.txt          # Python dependencies
├── README.md                 # Project documentation
├── INFRA_SUM.csv            # Infrastructure project data (not included)
│
├── .gitignore               # Git ignore file
└── .streamlit/
    └── config.toml          # Streamlit configuration
```

## 👥 Contributors

**Developed and Analyzed by:** James Andrew Dorado

**Group Members:**
- Gio Anthony Callos
- Lance Gabriel Masigon
- Jemmar V. Padernal
- Mary Shanley C. Sencil

## 📄 License

This project is developed for educational and analytical purposes. Please ensure compliance with data privacy and institutional policies when deploying.

## 🔧 Troubleshooting

### Common Issues

1. **Data Loading Errors**
   - Ensure `INFRA_SUM.csv` is in the correct directory
   - Check file encoding (should be UTF-8)
   - Verify column names match expected format

2. **Package Installation Issues**
   - Use Python 3.8+
   - Try `pip install --upgrade pip` if installation fails
   - Consider using conda instead of pip

3. **Streamlit Port Issues**
   - Default port is 8501
   - Use `streamlit run SUC.py --server.port 8502` for alternative port

### Performance Optimization

- The dashboard uses `@st.cache_data` for data loading
- Large datasets may benefit from additional caching
- Consider data preprocessing for very large files

## 📞 Support

For questions or issues, please check the troubleshooting section or create an issue in the GitHub repository.

---

**Data as of September 30, 2024** | **994 Projects Analyzed** | **₱6.3B Total Budget**</content>
<parameter name="filePath">d:\User\Downloads\DiaTrack\DFU_Healing_ML\DiaTrack_DFU_Detection_Models\DS_Class\Keith\README.md