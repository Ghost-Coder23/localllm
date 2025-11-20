import pandas as pd
import joblib
import numpy as np
import os

MODEL_FILE = "model.pkl"

def load_model():
    """Load the trained model from disk."""
    if not os.path.exists(MODEL_FILE):
        raise FileNotFoundError(f"Model file {MODEL_FILE} not found. Run train.py first.")
    return joblib.load(MODEL_FILE)

def top_k_predictions(model, sample, k=3):
    """Get top k predictions with confidence scores."""
    # Convert sample to DataFrame
    df = pd.DataFrame([sample])

    # Get prediction probabilities
    proba = model.predict_proba(df)

    # Get class labels
    classes = model.classes_

    # Get top k indices
    top_k_indices = np.argsort(proba[0])[-k:][::-1]

    # Return list of (label, confidence) tuples
    return [(classes[i], proba[0][i]) for i in top_k_indices]

def create_sample_from_activities(activities_text, time_data=None):
    """Create a sample dictionary from activities text and optional time data."""
    sample = {
        'activities': activities_text,
        'productivity_time': 0,
        'learning_time': 0,
        'entertainment_time': 0,
        'communication_time': 0,
        'health_time': 0,
        'other_time': 0
    }

    if time_data:
        sample.update(time_data)

    # Add feature engineering to match training data
    sample = add_feature_engineering_to_sample(sample)

    return sample

def add_feature_engineering_to_sample(sample):
    """Add engineered features to match training data."""
    # Calculate total time
    numeric_cols = [
        'productivity_time', 'learning_time', 'entertainment_time',
        'communication_time', 'health_time', 'other_time'
    ]

    sample['total_time'] = sum(sample[col] for col in numeric_cols)

    # Activity diversity (number of non-zero categories)
    sample['activity_diversity'] = sum(1 for col in numeric_cols if sample[col] > 0)

    # Productivity ratio
    total_time = sample['total_time']
    sample['productivity_ratio'] = sample['productivity_time'] / total_time if total_time > 0 else 0

    return sample

def main():
    print("=" * 60)
    print("PRODUCTIVITY ASSISTANT - PREDICTIONS")
    print("=" * 60)

    # Load model
    print("\n📂 Loading model...")
    try:
        model = load_model()
        print("✓ Model loaded successfully")
    except FileNotFoundError as e:
        print(f"❌ Error: {e}")
        return
    except Exception as e:
        print(f"❌ Error loading model: {e}")
        return

    # Example predictions
    print("\n🔮 Testing predictions with example scenarios...")

    examples = [
        {
            "name": "Coding Session",
            "activities": "vscode - python project (120m); chrome - documentation (60m)",
            "times": {"productivity_time": 7200, "learning_time": 3600}
        },
        {
            "name": "Entertainment Break",
            "activities": "youtube - videos (90m); netflix - show (30m)",
            "times": {"entertainment_time": 7200}
        },
        {
            "name": "Learning Time",
            "activities": "coursera - course (60m); notes - review (60m)",
            "times": {"learning_time": 7200}
        },
        {
            "name": "Communication",
            "activities": "gmail - emails (45m); slack - chat (45m)",
            "times": {"communication_time": 5400}
        }
    ]

    for example in examples:
        print(f"\n📊 {example['name']}:")
        print(f"   Activities: {example['activities']}")

        # Create sample
        sample = create_sample_from_activities(
            example['activities'],
            example['times']
        )

        # Get predictions
        try:
            predictions = top_k_predictions(model, sample, k=3)

            print("   Top recommendations:")
            for i, (rec, conf) in enumerate(predictions, 1):
                print(f"     {i}. {rec} ({conf:.1%} confidence)")

        except Exception as e:
            print(f"   ❌ Error making prediction: {e}")

    print("\n" + "=" * 60)
    print("✓ PREDICTIONS COMPLETE!")
    print("=" * 60)
    print("\n💡 Tips:")
    print("  • Run 'streamlit run app.py' to see predictions in the dashboard")
    print("  • Use make_dataset.py to add more training data")
    print("  • Retrain with train.py after adding data")

if __name__ == "__main__":
    main()
