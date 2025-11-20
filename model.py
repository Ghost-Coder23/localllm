from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
import random

# Toy training dataset (you can expand anytime)
dataset = [
    ("coding vscode python project", "continue coding"),
    ("chrome youtube gaming social media", "take a break"),
    ("reading tutorial pdf learning", "practice what you learned"),
    ("whatsapp gmail chatting messaging", "focus on tasks"),
    ("tiktok netflix movies entertainment", "limit entertainment use"),
]

texts = [x[0] for x in dataset]
labels = [x[1] for x in dataset]

vectorizer = TfidfVectorizer()
X = vectorizer.fit_transform(texts)

model = MultinomialNB()
model.fit(X, labels)

# Keyword-based category detection (simple version)
def classify_category(text):
    text = text.lower()
    if "vscode" in text or "excel" in text or "code" in text:
        return "productivity"
    if "tutorial" in text or "pdf" in text:
        return "learning"
    if "youtube" in text or "tiktok" in text or "game" in text:
        return "entertainment"
    if "gmail" in text or "whatsapp" in text:
        return "communication"
    return "other"

def recommend_action(text):
    vec = vectorizer.transform([text])
    pred = model.predict(vec)[0]
    prob = max(model.predict_proba(vec)[0])

    alt = [
        {"text": pred, "prob": prob},
        {"text": "take a 5-min stretch", "prob": random.uniform(0.1, 0.5)},
        {"text": "review your goals", "prob": random.uniform(0.1, 0.5)},
    ]

    return sorted(alt, key=lambda x: x["prob"], reverse=True)
