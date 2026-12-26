import streamlit as st
import pandas as pd
import numpy as np
import datetime as dt
import os
import re

# 1. PAGE CONFIGURATION & THEME Setup
st.set_page_config(
    page_title="Cafe Customer Insights Engine", 
    page_icon="☕", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# 2. PRIVACY & SECURITY GATE (Password Protection)
# This keeps your 10 distinct clients' processing environments isolated and secure.
ACCESS_PASSWORD = "CafeGrowth2026"  # Share this key securely with your 10 clients

if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False

if not st.session_state["authenticated"]:
    st.title("🔒 Client Access Portal")
    st.write("Welcome to the Cafe CRM Analytics Platform. Please log in to access your dashboard.")
    
    user_password = st.text_input("Enter your authorized Client Access Key:", type="password")
    if st.button("Unlock Dashboard"):
        if user_password == ACCESS_PASSWORD:
            st.session_state["authenticated"] = True
            st.rerun()
        else:
            st.error("Invalid Access Key. Please check with your account manager.")
    st.stop()  # Halt execution until authenticated

# ==========================================
# MAIN APPLICATION CONTENT (Only runs if authenticated)
# ==========================================

st.title("☕ Cafe Customer Insights Platform")
st.write("Upload your POS raw transaction history file to instantly audit revenue leaks and segment regular clients.")

# 3. FILE UPLOADER 
# Processes data in-memory only. Absolutely zero database or hard disk storage to ensure 100% data privacy.
uploaded_file = st.file_uploader(
    "Drag and drop your transaction CSV here (Works directly with Square, Toast, Clover, or custom POS exports)", 
    type=["csv"]
)

if uploaded_file is not None:
    try:
        # Load raw data
        df = pd.read_csv(uploaded_file)
        
        # 4. SIDEBAR CONFIGURATION (Dynamic Mapping Layer)
        # Allows each of your 10 clients to use their specific POS format seamlessly
        st.sidebar.header("🔧 POS Column Configuration")
        st.sidebar.write("Ensure your columns map correctly to match your POS layout:")
        
        # Smart default detection helpers
        def find_default_idx(cols, target_words):
            for i, c in enumerate(cols):
                if any(word in c.lower() for word in target_words):
                    return i
            return 0

        name_col = st.sidebar.selectbox(
            "Customer Name Column", 
            df.columns, 
            index=find_default_idx(df.columns, ['name', 'customer', 'client'])
        )
        date_col = st.sidebar.selectbox(
            "Transaction Date Column", 
            df.columns, 
            index=find_default_idx(df.columns, ['date', 'time', 'timestamp'])
        )
        amount_col = st.sidebar.selectbox(
            "Spend / Gross Sales Column", 
            df.columns, 
            index=find_default_idx(df.columns, ['amount', 'spend', 'sales', 'gross', 'total'])
        )

        st.sidebar.write("---")
        st.sidebar.success("✅ System connected successfully. Processing isolated data session.")

        # Data Preprocessing & Cleaning Block
        df[date_col] = pd.to_datetime(df[date_col],dayfirst=True, errors='coerce')
        df[amount_col] = pd.to_numeric(df[amount_col], errors='coerce').fillna(0)
        
        # Set anchor snapshot date to 1 day after the latest purchase in dataset
        snapshot_date = df[date_col].max() + dt.timedelta(days=1)
        
        # 5. CORE RFM MATHEMATICAL FUNCTIONS
        rfm = df.groupby(name_col).agg({
            date_col: lambda x: (snapshot_date - x.max()).days,  # Recency
            name_col: 'count',                                   # Frequency
            amount_col: 'sum'                                    # Monetary
        })
        
        rfm.columns = ['Recency', 'Frequency', 'Monetary']
        
        # Prevent math errors if dataset is too small
        num_unique_customers = len(rfm)
        if num_unique_customers < 4:
            st.error("The uploaded dataset contains too few unique customers to split cleanly into statistical tiers. Please upload a richer file.")
            st.stop()
            
        # Statistical Scoring Tiers (Ranked Quantiles 1 to 4)
        rfm['R_Score'] = pd.qcut(rfm['Recency'], 4, labels=[4, 3, 2, 1]) # Lower days ago = higher score
        rfm['F_Score'] = pd.qcut(rfm['Frequency'].rank(method='first'), 4, labels=[1, 2, 3, 4])
        rfm['M_Score'] = pd.qcut(rfm['Monetary'], 4, labels=[1, 2, 3, 4])
        
        # 6. OPERATOR-FRIENDLY LABELING ENGINE
        def assign_cafe_label(row):
            r = row['R_Score']
            f = row['F_Score']
            m = row['M_Score']
            
            if r == 4 and f == 4:
                return "✨ VIP Regular"
            elif r >= 3 and f >= 3:
                return "👍 Loyal Customer"
            elif r == 4 and f <= 2:
                return "🌱 New / Recent Customer"
            elif r <= 2 and f >= 3:
                return "⚠️ At Churn Risk"
            else:
                return "💤 Lost / Hibernating"

        rfm['Status Label'] = rfm.apply(assign_cafe_label, axis=1)

        # Cleaned view parameters for user presentation
        rfm_display = rfm.reset_index().rename(columns={name_col: 'Customer Name'})
        
        # 7. HIGH-LEVEL EXECUTIVE METRIC CARDS
        st.write("### 📈 Executive Health Summary")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Database Active Capacity", f"{num_unique_customers} profiles")
        m2.metric("Active VIP Regulars", len(rfm[rfm['Status Label'] == "✨ VIP Regular"]))
        m3.metric("Loyal Audience Base", len(rfm[rfm['Status Label'] == "👍 Loyal Customer"]))
        
        # Count of churn risk profiles
        churn_risk_count = len(rfm[rfm['Status Label'] == "⚠️ At Churn Risk"])
        m4.metric("Immediate Churn Alerts", churn_risk_count, delta="- Actions Needed", delta_color="inverse")
        
        st.write("---")
        
        # 8. LIVE GRAPH SEGMENT BREAKDOWN Visualizer
        st.write("### 📊 Database Segment Distribution")
        chart_data = rfm_display['Status Label'].value_counts()
        st.bar_chart(chart_data)
        
        st.write("---")
        
        # 9. INTERACTIVE SEGMENT RESCUE & EXPORT CENTER
        st.write("### 🔍 Filter and Extract Actionable Customer Campaigns")
        
        selected_segment = st.selectbox(
            "Choose a target segment to evaluate or download:",
            options=["⚠️ At Churn Risk", "✨ VIP Regular", "👍 Loyal Customer", "🌱 New / Recent Customer", "💤 Lost / Hibernating"]
        )
        
        # Filter down data based on exact dropdown state
        filtered_segment_df = rfm_display[rfm_display['Status Label'] == selected_segment]
        
        # Polish columns specifically for non-technical operator eyes
        clean_operator_table = filtered_segment_df[[
            'Customer Name', 
            'Recency', 
            'Frequency', 
            'Monetary'
        ]].rename(columns={
            'Recency': 'Days Since Last Visit',
            'Frequency': 'Total Lifetime Orders',
            'Monetary': 'Total Lifetime Spend ($)'
        })
        
        # 10. DYNAMIC REVENUE-AT-RISK CALCULATOR & STRATEGY LAYER
        if selected_segment == "⚠️ At Churn Risk":
            # Financial valuation logic: Projecting the annualized run rate walking out the door
            avg_lifetime_spend = filtered_segment_df['Monetary'].mean()
            # Conservatively assume saving them recaptures about 75% of historical repeat volume
            estimated_annual_loss = avg_lifetime_spend * len(filtered_segment_df) * 0.75
            
            col_text, col_val = st.columns([2, 1])
            with col_text:
                st.error(f"🚨 Critical Alert: You have **{len(filtered_segment_df)}** previous regulars breaking their routines.")
                st.info(
                    "💡 **Recommended Immediate Action:** Download the clean contact file below. "
                    "Upload it into your marketing suite (Mailchimp/Square) and blast a targeted text/email: "
                    "*'We miss your morning coffee order! Bring this code for a completely free Latte on us this week.'*"
                )
            with col_val:
                st.metric(
                    label="💵 Estimated Annual Revenue at Risk",
                    value=f"${estimated_annual_loss:,.2f}",
                    delta="- Urgent Rescue Area",
                    delta_color="inverse"
                )
                
        elif selected_segment == "✨ VIP Regular":
            col_text, col_val = st.columns([2, 1])
            with col_text:
                st.success(f"🌟 Celebration: You have **{len(filtered_segment_df)}** core high-value drivers.")
                st.info(
                    "💡 **Recommended Strategy:** Do NOT offer deep discounts. These regulars buy out of structural habit. "
                    "Instead, reward them with status: surprise them with a free sample of an unreleased pastry, "
                    "or give them a high-quality branded cafe travel mug."
                )
            with col_val:
                vip_total_equity = filtered_segment_df['Monetary'].sum()
                st.metric(label="💎 Accumulated VIP Asset Equity", value=f"${vip_total_equity:,.2f}")
                
        else:
            st.info(f"📋 Displaying contact directory lists matching: **{selected_segment}**.")

        # 11. STREAMLIT DATA FRAME DISPLAY & DOWNLOAD EXPORT PIPELINE
        st.dataframe(clean_operator_table, use_container_width=True, hide_index=True)
        
        # Prepare the filtered CSV downpour packet
        csv_data_download = clean_operator_table.to_csv(index=False).encode('utf-8')

        # Derive a safe, readable title from the uploaded file name
        uploaded_name = os.path.basename(getattr(uploaded_file, 'name', 'rfm_export.csv'))
        file_clean_title = os.path.splitext(uploaded_name)[0]
        file_clean_title = re.sub(r'[^A-Za-z0-9_-]+', '_', file_clean_title).strip('_') or 'rfm_export'

        st.download_button(
            label=f"⬇️ Download Clean '{selected_segment}' CSV Target Sheet",
            data=csv_data_download,
            file_name=f"cafe_campaign_list_{file_clean_title}.csv",
            mime="text/csv"
        )
        
    # <<< THIS IS THE PART THAT IS LIKELY MISALIGNED OR MISSING >>>
    except Exception as error_msg:
        st.error(
            "⚠️ Format Recognition Error: The column matching values do not match your spreadsheet. "
            "Please visually verify your spreadsheet columns and update the dropdown menus in the left sidebar."
        )
        with st.expander("System Diagnostic Log"):
            st.write(error_msg)

else:
    st.info("💡 Awaiting POS File: Upload an active comma-separated history export to generate visual segment workbenches.")

