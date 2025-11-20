import pandas as pd
import random

# Existing data
existing_data = [
    {
        "activities": "vscode - project.py (120m); chrome - docs (60m)",
        "productivity_time": 7200,
        "learning_time": 3600,
        "entertainment_time": 0,
        "communication_time": 600,
        "health_time": 0,
        "other_time": 0,
        "recommendation": "continue coding"
    },
    {
        "activities": "chrome - youtube (90m); vscode - code (30m)",
        "productivity_time": 1800,
        "learning_time": 0,
        "entertainment_time": 5400,
        "communication_time": 0,
        "health_time": 0,
        "other_time": 0,
        "recommendation": "take a break"
    },
    {
        "activities": "pdf - tutorial (60m); vscode - practice (60m)",
        "productivity_time": 3600,
        "learning_time": 3600,
        "entertainment_time": 0,
        "communication_time": 0,
        "health_time": 0,
        "other_time": 0,
        "recommendation": "practice what you learned"
    },
    {
        "activities": "gmail - emails (30m); whatsapp - chat (30m)",
        "productivity_time": 0,
        "learning_time": 0,
        "entertainment_time": 0,
        "communication_time": 1800,
        "health_time": 0,
        "other_time": 0,
        "recommendation": "focus on tasks"
    },
    {
        "activities": "vscode - debugging (100m); stackoverflow - research (20m)",
        "productivity_time": 6000,
        "learning_time": 1200,
        "entertainment_time": 0,
        "communication_time": 0,
        "health_time": 0,
        "other_time": 0,
        "recommendation": "debug code"
    },
    {
        "activities": "youtube - music (50m); netflix - show (70m)",
        "productivity_time": 0,
        "learning_time": 0,
        "entertainment_time": 4200,
        "communication_time": 0,
        "health_time": 0,
        "other_time": 0,
        "recommendation": "switch to productive task"
    },
    {
        "activities": "vscode - new feature (80m); github - commit (40m)",
        "productivity_time": 4800,
        "learning_time": 2400,
        "entertainment_time": 0,
        "communication_time": 0,
        "health_time": 0,
        "other_time": 0,
        "recommendation": "continue coding"
    },
    {
        "activities": "slack - team chat (60m); email - reply (30m)",
        "productivity_time": 0,
        "learning_time": 0,
        "entertainment_time": 0,
        "communication_time": 1800,
        "health_time": 0,
        "other_time": 0,
        "recommendation": "focus on tasks"
    },
    {
        "activities": "coursera - course (90m); notes - review (30m)",
        "productivity_time": 0,
        "learning_time": 5400,
        "entertainment_time": 0,
        "communication_time": 0,
        "health_time": 0,
        "other_time": 0,
        "recommendation": "practice what you learned"
    }
]

# Templates for generating new data
activity_templates = [
    "vscode - coding ({}m); chrome - research ({}m)",
    "youtube - videos ({}m); spotify - music ({}m)",
    "gmail - emails ({}m); slack - chat ({}m)",
    "pdf - reading ({}m); vscode - practice ({}m)",
    "netflix - show ({}m); break - rest ({}m)",
    "github - pull request ({}m); vscode - debug ({}m)",
    "coursera - lesson ({}m); notes - summarize ({}m)",
    "whatsapp - messages ({}m); email - send ({}m)",
    "stackoverflow - question ({}m); vscode - implement ({}m)"
]

recommendations = [
    "continue coding",
    "take a break",
    "practice what you learned",
    "focus on tasks",
    "switch to productive task",
    "debug code",
    "learn something new",
    "communicate with team",
    "review progress"
]

def generate_sample():
    template = random.choice(activity_templates)
    times = [random.randint(30, 120) for _ in range(2)]
    activities = template.format(*times)

    # Assign times to categories based on activities
    productivity_time = 0
    learning_time = 0
    entertainment_time = 0
    communication_time = 0
    health_time = 0
    other_time = 0

    if "vscode" in activities.lower() or "github" in activities.lower():
        productivity_time = sum(times) * 60
    if "pdf" in activities.lower() or "coursera" in activities.lower() or "stackoverflow" in activities.lower():
        learning_time = sum(times) * 60
    if "youtube" in activities.lower() or "netflix" in activities.lower() or "spotify" in activities.lower():
        entertainment_time = sum(times) * 60
    if "gmail" in activities.lower() or "slack" in activities.lower() or "whatsapp" in activities.lower():
        communication_time = sum(times) * 60
    if "break" in activities.lower():
        health_time = sum(times) * 60

    # Random recommendation
    recommendation = random.choice(recommendations)

    return {
        "activities": activities,
        "productivity_time": productivity_time,
        "learning_time": learning_time,
        "entertainment_time": entertainment_time,
        "communication_time": communication_time,
        "health_time": health_time,
        "other_time": other_time,
        "recommendation": recommendation
    }

# Generate 20 new samples
new_samples = [generate_sample() for _ in range(20)]

# Combine with existing
all_data = existing_data + new_samples

# Save to CSV
df = pd.DataFrame(all_data)
df.to_csv("dataset.csv", index=False)

print(f"Generated {len(new_samples)} new samples. Total samples: {len(all_data)}")
