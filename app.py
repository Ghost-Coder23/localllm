import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
import os
import numpy as np

# Import prediction functions if model exists
try:
    from predict import load_model, top_k_predictions
    MODEL_AVAILABLE = os.path.exists("model.pkl")
except:
    MODEL_AVAILABLE = False

LOG_FILE = "user_history/activity_log.csv"

# Category keywords for classification
CATEGORY_KEYWORDS = {
    "productivity": ["vscode", "code", "word", "excel", "pycharm", "sublime", "notepad", "github"],
    "learning": ["pdf", "lecture", "udemy", "coursera", "tutorial", "youtube"],
    "entertainment": ["youtube", "netflix", "tiktok", "spotify", "steam", "minecraft", "game"],
    "communication": ["gmail", "outlook", "slack", "discord", "whatsapp", "telegram"],
    "health": ["stretch", "break", "meditation", "exercise"]
}

def classify_category(text):
    """Classify activity into category based on keywords."""
    if pd.isna(text):
        return "other"

    text = str(text).lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            if keyword in text:
                return category
    return "other"

@st.cache_data
def load_logs():
    """Load activity logs from CSV."""
    if not os.path.exists(LOG_FILE):
        return pd.DataFrame(columns=["timestamp", "app", "window_title", "duration"])

    try:
        df = pd.read_csv(LOG_FILE)

        # Handle different column formats
        if 'timestamp' not in df.columns and len(df.columns) >= 4:
            df.columns = ["timestamp", "app", "window_title", "duration"]

        df["timestamp"] = pd.to_datetime(df["timestamp"], format='mixed')
        df["duration"] = pd.to_numeric(df["duration"], errors='coerce').fillna(0)

        return df
    except Exception as e:
        st.error(f"Error loading logs: {e}")
        return pd.DataFrame(columns=["timestamp", "app", "window_title", "duration"])

def get_time_summary(df, hours=24):
    """Get activity summary for last N hours."""
    if df.empty:
        return None

    cutoff = datetime.now() - timedelta(hours=hours)
    recent = df[df['timestamp'] >= cutoff].copy()

    if recent.empty:
        return None

    # Add category
    recent['category'] = recent['window_title'].apply(classify_category)

    # Calculate totals
    summary = {
        'total_time': recent['duration'].sum(),
        'by_category': recent.groupby('category')['duration'].sum().to_dict(),
        'by_app': recent.groupby('app')['duration'].sum().sort_values(ascending=False).head(10).to_dict(),
        'top_activities': recent.groupby('window_title')['duration'].sum().sort_values(ascending=False).head(5)
    }

    return summary

def format_time(seconds):
    """Format seconds into human-readable time."""
    if seconds < 60:
        return f"{int(seconds)}s"
    elif seconds < 3600:
        return f"{int(seconds/60)}m"
    else:
        hours = int(seconds / 3600)
        minutes = int((seconds % 3600) / 60)
        return f"{hours}h {minutes}m"

# ===========================
# STREAMLIT APP
# ===========================

st.set_page_config(page_title="Ghost.23", layout="wide", page_icon="🧠")

st.title("Ghost.23")
st.markdown("*Real-time monitoring • ML recommendations • Daily insights*")

# Load data first
logs = load_logs()

if logs.empty:
    st.warning("⚠️ No activity logs found. Run `monitor.py` to start tracking your activities.")
    st.info("Example command: `python monitor.py`")
    st.stop()

# Sidebar configuration
with st.sidebar:
    st.header("⚙️ Settings")
    time_range = st.selectbox("Time Range", ["Last 24 Hours", "Last 7 Days", "Last 30 Days", "All Time"])
    show_raw_data = st.checkbox("Show Raw Data", False)

    st.markdown("---")
    st.markdown("### 🔍 Filters")

    # Category filter
    all_categories = ["All"] + list(CATEGORY_KEYWORDS.keys())
    selected_category = st.selectbox("Category", all_categories)

    # App filter
    all_apps = ["All"] + sorted(logs['app'].unique().tolist()) if not logs.empty else ["All"]
    selected_apps = st.multiselect("Apps", all_apps, default=["All"])

    # Date range picker
    if not logs.empty:
        min_date = logs['timestamp'].min().date()
        max_date = logs['timestamp'].max().date()
        start_date = st.date_input("Start Date", min_date)
        end_date = st.date_input("End Date", max_date)
    else:
        start_date = datetime.now().date()
        end_date = datetime.now().date()

    # Window title search
    search_term = st.text_input("Search Window Titles", "")

    st.markdown("---")
    st.markdown("### 📊 System Status")

    # Check files
    log_exists = os.path.exists(LOG_FILE)
    model_exists = os.path.exists("model.pkl")

    st.markdown(f"**Activity Logs:** {'✅' if log_exists else '❌'}")
    st.markdown(f"**ML Model:** {'✅' if model_exists else '❌'}")

    if not log_exists:
        st.warning("Run monitor.py to start tracking")
    if not model_exists:
        st.info("Run train.py to enable ML predictions")

if logs.empty:
    st.warning("⚠️ No activity logs found. Run `monitor.py` to start tracking your activities.")
    st.info("Example command: `python monitor.py`")
    st.stop()

# Determine time range
if time_range == "Last 24 Hours":
    hours = 24
elif time_range == "Last 7 Days":
    hours = 24 * 7
elif time_range == "Last 30 Days":
    hours = 24 * 30
else:
    hours = None

# Filter data by time range
if hours:
    cutoff = datetime.now() - timedelta(hours=hours)
    filtered_logs = logs[logs['timestamp'] >= cutoff].copy()
else:
    filtered_logs = logs.copy()

if filtered_logs.empty:
    st.warning(f"No activity data available for {time_range.lower()}")
    st.stop()

# Add category classification
filtered_logs['category'] = filtered_logs['window_title'].apply(classify_category)

# Apply filters
if selected_category != "All":
    filtered_logs = filtered_logs[filtered_logs['category'] == selected_category]

if "All" not in selected_apps:
    filtered_logs = filtered_logs[filtered_logs['app'].isin(selected_apps)]

# Date range filter
filtered_logs = filtered_logs[
    (filtered_logs['timestamp'].dt.date >= start_date) &
    (filtered_logs['timestamp'].dt.date <= end_date)
]

# Search filter
if search_term:
    filtered_logs = filtered_logs[filtered_logs['window_title'].str.contains(search_term, case=False, na=False)]

if filtered_logs.empty:
    st.warning("No data matches the selected filters.")
    st.stop()

# ===========================
# MAIN DASHBOARD
# ===========================

# Key metrics
col1, col2, col3, col4 = st.columns(4)

total_time = filtered_logs['duration'].sum()
unique_apps = filtered_logs['app'].nunique()
most_used_app = filtered_logs.groupby('app')['duration'].sum().idxmax() if not filtered_logs.empty else "N/A"
most_used_category = filtered_logs.groupby('category')['duration'].sum().idxmax() if not filtered_logs.empty else "N/A"

col1.metric("⏱️ Total Time", format_time(total_time))
col2.metric("📱 Apps Used", unique_apps)
col3.metric("🏆 Top App", most_used_app[:20])
col4.metric("📂 Top Category", most_used_category.title())

# ===========================
# TIME BREAKDOWN
# ===========================

st.markdown("---")
st.subheader("📊 Time Breakdown")

col1, col2 = st.columns(2)

with col1:
    st.markdown("#### By Application")
    app_time = filtered_logs.groupby("app")["duration"].sum().sort_values(ascending=False).head(10)
    
    if not app_time.empty:
        app_time_hours = app_time / 3600
        st.bar_chart(app_time_hours)
    else:
        st.info("No data to display")

with col2:
    st.markdown("#### By Category")
    cat_time = filtered_logs.groupby("category")["duration"].sum().sort_values(ascending=False)
    
    if not cat_time.empty:
        fig, ax = plt.subplots(figsize=(8, 6))
        colors = plt.cm.Set3(range(len(cat_time)))
        wedges, texts, autotexts = ax.pie(
            cat_time, 
            labels=[c.title() for c in cat_time.index],
            autopct='%1.1f%%',
            colors=colors,
            startangle=90
        )
        for text in texts:
            text.set_fontsize(10)
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontsize(9)
            autotext.set_weight('bold')
        
        st.pyplot(fig)
        plt.close()
    else:
        st.info("No data to display")

# ===========================
# ACTIVITY TIMELINE
# ===========================

st.markdown("---")
st.subheader("📈 Activity Timeline")

# Group by hour
filtered_logs['hour'] = filtered_logs['timestamp'].dt.floor('h')
hourly_activity = filtered_logs.groupby('hour')['duration'].sum() / 3600

if not hourly_activity.empty:
    st.line_chart(hourly_activity)
else:
    st.info("Not enough data for timeline")

# ===========================
# ML RECOMMENDATIONS
# ===========================

if MODEL_AVAILABLE:
    st.markdown("---")
    st.subheader("🤖 Smart Recommendations")
    
    try:
        # Load model
        model = load_model()
        
        # Prepare current session data
        summary = get_time_summary(filtered_logs, hours=8)
        
        if summary:
            # Create top activities text
            activities_text = "; ".join([
                f"{title} ({format_time(duration)})" 
                for title, duration in summary['top_activities'].items()
            ])
            
            # Prepare sample
            sample = {
                "activities": activities_text,
                "productivity_time": summary['by_category'].get('productivity', 0),
                "learning_time": summary['by_category'].get('learning', 0),
                "entertainment_time": summary['by_category'].get('entertainment', 0),
                "communication_time": summary['by_category'].get('communication', 0),
                "health_time": summary['by_category'].get('health', 0),
                "other_time": summary['by_category'].get('other', 0)
            }
            
            # Get predictions
            recommendations = top_k_predictions(model, sample, k=3)
            
            st.markdown("### 💡 Personalized Suggestions")
            st.markdown("*Based on your recent activity patterns:*")
            
            for i, (label, confidence) in enumerate(recommendations, 1):
                col1, col2 = st.columns([4, 1])
                with col1:
                    st.markdown(f"**{i}. {label}**")
                with col2:
                    st.markdown(f"*{confidence*100:.0f}% match*")
        else:
            st.info("Not enough recent activity data for recommendations")
            
    except Exception as e:
        st.error(f"Error generating recommendations: {e}")
else:
    st.info("💡 Train a model with `train.py` to enable smart recommendations!")

# ===========================
# PRODUCTIVITY SCORE
# ===========================

st.markdown("---")
st.subheader("📈 Productivity Score")

if not filtered_logs.empty:
    productive_categories = ['productivity', 'learning']
    productive_time = filtered_logs[filtered_logs['category'].isin(productive_categories)]['duration'].sum()
    total_time = filtered_logs['duration'].sum()
    productivity_score = (productive_time / total_time * 100) if total_time > 0 else 0

    col1, col2 = st.columns([1, 3])
    with col1:
        st.metric("Productivity Score", f"{productivity_score:.1f}%")
    with col2:
        st.progress(productivity_score / 100)
else:
    st.info("No data to calculate productivity score")

# ===========================
# DAILY COMPARISON
# ===========================

st.markdown("---")
st.subheader("📊 Daily Comparison")

if not filtered_logs.empty:
    today = datetime.now().date()
    yesterday = today - timedelta(days=1)

    today_data = filtered_logs[filtered_logs['timestamp'].dt.date == today]
    yesterday_data = filtered_logs[filtered_logs['timestamp'].dt.date == yesterday]

    today_total = today_data['duration'].sum() / 3600 if not today_data.empty else 0
    yesterday_total = yesterday_data['duration'].sum() / 3600 if not yesterday_data.empty else 0

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Today (hours)", f"{today_total:.1f}")
    with col2:
        st.metric("Yesterday (hours)", f"{yesterday_total:.1f}")

    # Simple bar chart
    comparison_data = pd.DataFrame({
        'Day': ['Yesterday', 'Today'],
        'Hours': [yesterday_total, today_total]
    })
    st.bar_chart(comparison_data.set_index('Day'))
else:
    st.info("Not enough data for daily comparison")

# ===========================
# ACTIVITY HEATMAP
# ===========================

st.markdown("---")
st.subheader("🔥 Activity Heatmap")

if not filtered_logs.empty:
    # Create heatmap data
    filtered_logs['date'] = filtered_logs['timestamp'].dt.date
    filtered_logs['hour'] = filtered_logs['timestamp'].dt.hour

    heatmap_data = filtered_logs.groupby(['date', 'hour'])['duration'].sum().unstack(fill_value=0)

    if not heatmap_data.empty:
        # Normalize to 0-1 for better visualization
        heatmap_normalized = heatmap_data.div(heatmap_data.max().max(), axis=0) if heatmap_data.max().max() > 0 else heatmap_data

        fig, ax = plt.subplots(figsize=(12, 6))
        sns.heatmap(heatmap_normalized, cmap='YlOrRd', ax=ax, cbar_kws={'label': 'Activity Intensity'})
        ax.set_title('Activity Intensity by Hour and Date')
        ax.set_xlabel('Hour of Day')
        ax.set_ylabel('Date')
        plt.xticks(rotation=0)
        st.pyplot(fig)
        plt.close()
    else:
        st.info("Not enough data for heatmap")
else:
    st.info("No data for heatmap")

# ===========================
# GOALS TRACKER
# ===========================

st.markdown("---")
st.subheader("🎯 Goals Tracker")

st.markdown("### Set Daily Goals (hours)")
col1, col2, col3 = st.columns(3)
with col1:
    productivity_goal = st.number_input("Productivity", min_value=0.0, value=4.0, step=0.5)
with col2:
    learning_goal = st.number_input("Learning", min_value=0.0, value=2.0, step=0.5)
with col3:
    health_goal = st.number_input("Health", min_value=0.0, value=1.0, step=0.5)

if not filtered_logs.empty:
    today = datetime.now().date()
    today_data = filtered_logs[filtered_logs['timestamp'].dt.date == today]

    if not today_data.empty:
        today_productivity = today_data[today_data['category'] == 'productivity']['duration'].sum() / 3600
        today_learning = today_data[today_data['category'] == 'learning']['duration'].sum() / 3600
        today_health = today_data[today_data['category'] == 'health']['duration'].sum() / 3600

        st.markdown("### Today's Progress")
        col1, col2, col3 = st.columns(3)
        with col1:
            progress = min(today_productivity / productivity_goal, 1.0) if productivity_goal > 0 else 0
            st.metric("Productivity", f"{today_productivity:.1f}/{productivity_goal}h")
            st.progress(progress)
        with col2:
            progress = min(today_learning / learning_goal, 1.0) if learning_goal > 0 else 0
            st.metric("Learning", f"{today_learning:.1f}/{learning_goal}h")
            st.progress(progress)
        with col3:
            progress = min(today_health / health_goal, 1.0) if health_goal > 0 else 0
            st.metric("Health", f"{today_health:.1f}/{health_goal}h")
            st.progress(progress)

        # Goal reminders
        st.markdown("### 📢 Goal Reminders")
        reminders = []

        if today_productivity < productivity_goal:
            remaining = productivity_goal - today_productivity
            reminders.append(f"⚠️ Productivity goal: {remaining:.1f}h remaining")
        else:
            reminders.append("✅ Productivity goal achieved!")

        if today_learning < learning_goal:
            remaining = learning_goal - today_learning
            reminders.append(f"⚠️ Learning goal: {remaining:.1f}h remaining")
        else:
            reminders.append("✅ Learning goal achieved!")

        if today_health < health_goal:
            remaining = health_goal - today_health
            reminders.append(f"⚠️ Health goal: {remaining:.1f}h remaining")
        else:
            reminders.append("✅ Health goal achieved!")

        for reminder in reminders:
            st.markdown(reminder)

    else:
        st.info("No activity data for today")
        st.markdown("### 📢 Goal Reminders")
        st.warning("⚠️ No activity data recorded today. Start tracking to meet your goals!")
else:
    st.info("No data for goals tracking")

# ===========================
# TOP ACTIVITIES
# ===========================

st.markdown("---")
st.subheader("🎯 Top Activities")

top_activities = filtered_logs.groupby('window_title')['duration'].sum().sort_values(ascending=False).head(10)

for i, (activity, duration) in enumerate(top_activities.items(), 1):
    col1, col2 = st.columns([4, 1])
    with col1:
        st.markdown(f"**{i}. {activity[:60]}**")
    with col2:
        st.markdown(f"*{format_time(duration)}*")

# ===========================
# RAW DATA
# ===========================

if show_raw_data:
    st.markdown("---")
    st.subheader("📋 Raw Data")
    st.dataframe(
        filtered_logs[['timestamp', 'app', 'window_title', 'duration', 'category']]
        .sort_values('timestamp', ascending=False)
        .head(100),
        use_container_width=True
    )

# Footer
st.markdown("---")
st.markdown("*💾 Data is stored locally in user_history/activity_log.csv*")