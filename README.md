# 🧠 Personal Productivity Assistant

An AI-powered productivity tracking system that monitors your computer activity and provides intelligent recommendations using machine learning.

## 📋 Features

- **Real-time Activity Tracking**: Monitors active windows and applications
- **Category Classification**: Automatically categorizes activities (productivity, learning, entertainment, etc.)
- **ML-Powered Recommendations**: Suggests next actions based on your patterns
- **Interactive Dashboard**: Beautiful Streamlit dashboard with charts and insights
- **Privacy-First**: All data stored locally on your machine

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Start Activity Monitoring

```bash
python monitor.py
```

This will create a `user_history/activity_log.csv` file and start logging your activities every 60 seconds. Leave it running in the background.

### 3. Create Training Dataset (Optional but Recommended)

After collecting some activity logs, create labeled training data:

```bash
python make_dataset.py
```

This will:
- Aggregate your daily activities
- Ask you to label what you should do next
- Create a `dataset.csv` file for training

Or use the provided sample `dataset.csv` to get started quickly.

### 4. Train the ML Model

```bash
python train.py
```

This will:
- Load your labeled data from `dataset.csv`
- Train a Random Forest classifier
- Save the model to `model.pkl`
- Display accuracy metrics

### 5. Launch the Dashboard

```bash
streamlit run app.py
```

Open your browser to view:
- Time breakdowns by app and category
- Activity timelines
- ML-powered recommendations
- Top activities

### 6. Test Predictions (Optional)

```bash
python predict.py
```

See example predictions for different activity patterns.

## 📁 Project Structure

```
productivity-assistant/
├── monitor.py           # Activity tracking script
├── make_dataset.py      # Interactive labeling tool
├── train.py            # Model training script
├── predict.py          # Prediction functions
├── app.py              # Streamlit dashboard
├── requirements.txt    # Python dependencies
├── dataset.csv         # Labeled training data
├── model.pkl          # Trained ML model (generated)
└── user_history/
    └── activity_log.csv  # Activity logs (generated)
```

## 🔧 Configuration

### Adjust Monitoring Interval

Edit `monitor.py`:
```python
INTERVAL = 60  # Change to your preferred seconds
```

### Customize Categories

Edit the `CATEGORY_KEYWORDS` in `make_dataset.py` or `app.py`:
```python
CATEGORY_KEYWORDS = {
    "productivity": ["vscode", "code", "word", "excel"],
    "learning": ["pdf", "tutorial", "udemy"],
    # Add your own keywords...
}
```

### Model Parameters

Edit `train.py` to adjust:
- `n_estimators`: Number of trees in Random Forest (default: 100)
- `max_features`: Features for TF-IDF (default: 2000)
- `max_depth`: Tree depth (default: 10)

## 📊 How It Works

1. **Monitoring**: `monitor.py` tracks active windows every 60 seconds
2. **Categorization**: Activities are classified into categories using keywords
3. **Aggregation**: Daily activities are summarized with time spent per category
4. **Labeling**: You label what action you should take next for each day
5. **Training**: ML model learns patterns from your labeled data
6. **Prediction**: Model suggests actions based on current activity patterns

## 🎯 Usage Tips

### For Best Results:

1. **Run monitor.py for at least a week** to collect diverse activity data
2. **Label 10-20 days** of activities for decent model accuracy
3. **Be consistent with labels** - use similar phrasing for same recommendations
4. **Retrain periodically** as you add more labeled data
5. **Keep monitor.py running** in the background for continuous tracking

### Common Recommendations to Use:

- "continue coding"
- "take a break"
- "practice what you learned"
- "focus on tasks"
- "switch to productive task"
- "study [topic]"
- "exercise"
- "sleep"

## ⚠️ Troubleshooting

### No activity data?
- Make sure `monitor.py` is running
- Check that `pygetwindow` is installed: `pip install pygetwindow`
- On Linux, you may need additional X11 libraries

### Model won't train?
- Ensure you have at least 5 labeled samples in `dataset.csv`
- Check that all required columns exist
- Try reducing `n_estimators` for small datasets

### Dashboard errors?
- Run `streamlit run app.py` from the project directory
- Ensure all dependencies are installed
- Check that `activity_log.csv` exists

### Low accuracy?
- Add more labeled training data
- Use more consistent labels
- Ensure activity categories are well-defined

## 🔐 Privacy

All data is stored locally on your computer:
- Activity logs: `user_history/activity_log.csv`
- Training data: `dataset.csv`
- Model: `model.pkl`

No data is sent to external servers.

## 📝 License

This project is open source and available for personal use.

## 🤝 Contributing

Feel free to:
- Report bugs
- Suggest features
- Improve documentation
- Submit pull requests

## 📬 Support

If you encounter issues:
1. Check the troubleshooting section
2. Review the code comments
3. Ensure all dependencies are installed
4. Check Python version compatibility (3.7+)

---

**Happy Productivity! 🚀**