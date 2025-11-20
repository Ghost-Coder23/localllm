# make_dataset.py
import pandas as pd
import os
from datetime import datetime, timedelta

LOG_FILE = "user_history/activity_log.csv"
OUT_FILE = "dataset.csv"

# Simple keyword -> category mapping (edit as you like)
CATEGORY_KEYWORDS = {
    "productivity": ["vscode", "code", "word", "excel", "pycharm", "sublime", "notepad"],
    "learning": ["pdf", "lecture", "udemy", "coursera", "tutorial", "youtube"],
    "entertainment": ["youtube", "netflix", "tiktok", "spotify", "steam", "minecraft"],
    "communication": ["gmail", "outlook", "slack", "discord", "whatsapp", "telegram"],
    "health": ["stretch", "break", "meditation"]
}

def categorize(app, title):
    text = (app + " " + title).lower()
    for cat, kws in CATEGORY_KEYWORDS.items():
        for kw in kws:
            if kw in text:
                return cat
    return "other"

def aggregate_day(df, date):
    # Filter rows for date
    start = datetime.strptime(date, "%Y-%m-%d")
    end = start + timedelta(days=1)
    d = df[(pd.to_datetime(df.timestamp) >= start) & (pd.to_datetime(df.timestamp) < end)]
    if d.empty:
        return None

    # Sum durations per category
    d["category"] = d.apply(lambda r: categorize(str(r.app), str(r.window_title)), axis=1)
    sums = d.groupby("category")["duration"].sum().to_dict()

    # Build a short textual summary (top apps/window titles)
    top_titles = d.groupby("window_title")["duration"].sum().sort_values(ascending=False).head(5)
    activities_text = "; ".join([f"{t} ({int(s/60)}m)" for t, s in top_titles.items()])

    sample = {
        "date": date,
        "activities": activities_text,
        "productivity_time": int(sums.get("productivity", 0)),
        "learning_time": int(sums.get("learning", 0)),
        "entertainment_time": int(sums.get("entertainment", 0)),
        "communication_time": int(sums.get("communication", 0)),
        "health_time": int(sums.get("health", 0)),
        "other_time": int(sums.get("other", 0))
    }
    return sample

def interactive_label(sample):
    print("\n--- Sample for date:", sample["date"], "---")
    print("Activities summary:", sample["activities"])
    print("Times (seconds):", {k: sample[k] for k in sample if k.endswith("_time")})
    rec = input("Enter the recommended next activity (e.g. 'take a walk', 'study python', 'sleep'):\n> ").strip()
    return rec

def main():
    if not os.path.exists(LOG_FILE):
        print("No activity log found:", LOG_FILE)
        return

    os.makedirs(os.path.dirname(OUT_FILE), exist_ok=True)
    df = pd.read_csv(LOG_FILE)
    df.timestamp = pd.to_datetime(df.timestamp)

    # iterate over dates present in log
    dates = df.timestamp.dt.date.unique()
    rows = []
    if os.path.exists(OUT_FILE):
        existing = pd.read_csv(OUT_FILE)
        labeled_dates = set(existing.date.astype(str).tolist())
    else:
        labeled_dates = set()

    for d in sorted(dates):
        date_str = d.strftime("%Y-%m-%d")
        if date_str in labeled_dates:
            continue
        sample = aggregate_day(df, date_str)
        if sample:
            rec = interactive_label(sample)
            if rec:
                sample["recommendation"] = rec
                rows.append(sample)

    if rows:
        out_df = pd.DataFrame(rows)
        header = not os.path.exists(OUT_FILE)
        out_df.to_csv(OUT_FILE, mode='a', index=False, header=header)
        print(f"Appended {len(rows)} labeled samples to {OUT_FILE}")
    else:
        print("No new samples to label.")

if __name__ == "__main__":
    main()
