import pandas as pd
import joblib
import numpy as np
import re
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.metrics import classification_report, accuracy_score
try:
    from xgboost import XGBClassifier
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False
    print("⚠ XGBoost not available, skipping XGBoost model comparison")
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
import nltk
import os

DATA_FILE = "dataset.csv"
MODEL_FILE = "model.pkl"

def preprocess_text(text):
    """Enhanced text preprocessing with cleaning, stopword removal, and lemmatization."""
    if not isinstance(text, str):
        return ""

    # Download required NLTK data if not present
    try:
        nltk.data.find('corpora/stopwords')
    except LookupError:
        nltk.download('stopwords', quiet=True)

    try:
        nltk.data.find('corpora/wordnet')
    except LookupError:
        nltk.download('wordnet', quiet=True)

    # Convert to lowercase
    text = text.lower()

    # Remove special characters and numbers
    text = re.sub(r'[^a-zA-Z\s]', '', text)

    # Tokenize and remove stopwords
    stop_words = set(stopwords.words('english'))
    words = text.split()
    words = [word for word in words if word not in stop_words]

    # Lemmatize
    lemmatizer = WordNetLemmatizer()
    words = [lemmatizer.lemmatize(word) for word in words]

    return ' '.join(words)

def load_data():
    """Load and prepare the dataset with enhanced preprocessing."""
    if not os.path.exists(DATA_FILE):
        raise FileNotFoundError(f"{DATA_FILE} not found. Run make_dataset.py first.")

    df = pd.read_csv(DATA_FILE)

    # Clean activities column with enhanced preprocessing
    df['activities'] = df['activities'].fillna("").apply(preprocess_text)

    # Ensure all numeric columns exist
    numeric_cols = [
        'productivity_time', 'learning_time', 'entertainment_time',
        'communication_time', 'health_time', 'other_time'
    ]

    for col in numeric_cols:
        if col not in df.columns:
            df[col] = 0
        else:
            df[col] = df[col].fillna(0)

    # Add feature engineering
    df = add_feature_engineering(df, numeric_cols)

    # Prepare features and target
    X = df[['activities'] + numeric_cols + ['total_time', 'activity_diversity', 'productivity_ratio']].copy()
    y = df['recommendation'].copy()

    return X, y

def add_feature_engineering(df, numeric_cols):
    """Add engineered features for better model performance."""
    # Total time spent
    df['total_time'] = df[numeric_cols].sum(axis=1)

    # Activity diversity (number of non-zero categories)
    df['activity_diversity'] = (df[numeric_cols] > 0).sum(axis=1)

    # Productivity ratio
    total_time = df['total_time'].replace(0, 1)  # Avoid division by zero
    df['productivity_ratio'] = df['productivity_time'] / total_time

    return df

def filter_top_labels(X, y, n=50):
    """Keep only top N most frequent labels."""
    value_counts = y.value_counts()
    top_labels = value_counts.index[:n].tolist()
    mask = y.isin(top_labels)
    return X[mask].copy(), y[mask].copy()

def build_pipeline(classifier_type="random_forest"):
    """Build the ML pipeline with different classifier options."""
    # Text feature extraction
    text_transformer = Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=2000,
            min_df=1
        ))
    ])

    # Numeric feature scaling
    numeric_transformer = Pipeline([
        ("scaler", StandardScaler())
    ])

    # Combine transformers
    numeric_cols = [
        'productivity_time', 'learning_time', 'entertainment_time',
        'communication_time', 'health_time', 'other_time'
    ]

    # Add engineered features
    engineered_cols = ['total_time', 'activity_diversity', 'productivity_ratio']

    preprocessor = ColumnTransformer(
        transformers=[
            ("text", text_transformer, "activities"),
            ("numeric", numeric_transformer, numeric_cols + engineered_cols)
        ],
        remainder='drop'
    )

    # Choose classifier
    if classifier_type == "random_forest":
        classifier = RandomForestClassifier(
            n_estimators=100,
            random_state=42,
            class_weight="balanced",
            n_jobs=-1,
            max_depth=10
        )
    elif classifier_type == "xgboost":
        classifier = XGBClassifier(
            n_estimators=100,
            random_state=42,
            n_jobs=-1,
            max_depth=6
        )
    elif classifier_type == "svm":
        classifier = SVC(
            kernel='rbf',
            C=1.0,
            probability=True,
            random_state=42,
            class_weight="balanced"
        )
    else:
        raise ValueError(f"Unknown classifier type: {classifier_type}")

    # Complete pipeline
    pipeline = Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", classifier)
    ])

    return pipeline

def hyperparameter_tuning(X_train, y_train):
    """Perform hyperparameter tuning for Random Forest."""
    print("\n🔧 Performing hyperparameter tuning...")

    # Define parameter grid
    param_grid = {
        'classifier__n_estimators': [50, 100, 200],
        'classifier__max_depth': [None, 10, 20, 30],
        'classifier__min_samples_split': [2, 5, 10],
        'classifier__min_samples_leaf': [1, 2, 4]
    }

    # Build base pipeline
    pipeline = build_pipeline("random_forest")

    # Grid search with cross-validation
    grid_search = GridSearchCV(
        pipeline,
        param_grid,
        cv=3,
        scoring='accuracy',
        n_jobs=-1,
        verbose=1
    )

    grid_search.fit(X_train, y_train)

    print(f"✓ Best parameters: {grid_search.best_params_}")
    print(f"✓ Best cross-validation score: {grid_search.best_score_:.2%}")

    return grid_search.best_estimator_

def compare_models(X_train, y_train, X_test, y_test):
    """Compare different ML models."""
    print("\n🔍 Comparing different models...")

    models = {
        "Random Forest": build_pipeline("random_forest"),
        "XGBoost": build_pipeline("xgboost"),
        "SVM": build_pipeline("svm")
    }

    results = {}

    for name, model in models.items():
        try:
            # Train model
            model.fit(X_train, y_train)

            # Evaluate
            y_pred = model.predict(X_test)
            accuracy = accuracy_score(y_test, y_pred)

            # Cross-validation score
            cv_scores = cross_val_score(model, X_train, y_train, cv=3, scoring='accuracy')
            cv_mean = cv_scores.mean()

            results[name] = {
                'accuracy': accuracy,
                'cv_mean': cv_mean,
                'cv_std': cv_scores.std(),
                'model': model
            }

            print(f"  {name}: Test Accuracy = {accuracy:.2%}, CV = {cv_mean:.2%} (+/- {cv_scores.std()*2:.2%})")

        except Exception as e:
            print(f"  {name}: Error - {e}")
            results[name] = None

    # Find best model
    best_model_name = max(results.keys(),
                         key=lambda x: results[x]['accuracy'] if results[x] else 0)

    print(f"\n🏆 Best model: {best_model_name} (Test Accuracy: {results[best_model_name]['accuracy']:.2%})")

    return results[best_model_name]['model'] if results[best_model_name] else build_pipeline("random_forest")

def main():
    print("=" * 60)
    print("PRODUCTIVITY ASSISTANT - MODEL TRAINING")
    print("=" * 60)
    
    # Load data
    print("\n📂 Loading data...")
    try:
        X, y = load_data()
        print(f"✓ Loaded {len(X)} samples")
        print(f"✓ Found {y.nunique()} unique recommendation labels")
    except FileNotFoundError as e:
        print(f"❌ Error: {e}")
        return
    except Exception as e:
        print(f"❌ Error loading data: {e}")
        return
    
    # Check minimum samples
    if len(X) < 5:
        print("\n❌ Not enough samples in dataset.csv")
        print("   Please add more labeled days using make_dataset.py")
        return
    
    # Filter out labels with only 1 occurrence (can't be split)
    label_counts = y.value_counts()
    single_occurrence_labels = label_counts[label_counts == 1].index.tolist()
    
    if len(single_occurrence_labels) > 0:
        print(f"\n🔍 Filtering out {len(single_occurrence_labels)} labels that appear only once...")
        mask = ~y.isin(single_occurrence_labels)
        X, y = X[mask].copy(), y[mask].copy()
        print(f"✓ Reduced to {len(X)} samples with {y.nunique()} labels")
        
        if len(X) < 4:
            print("\n❌ Not enough samples remaining after filtering")
            print("   Add more diverse labeled data with make_dataset.py")
            return
    
    # Filter to top labels if many exist
    if y.nunique() > 20:
        print(f"\n🔍 Filtering to top 20 most frequent labels...")
        X, y = filter_top_labels(X, y, n=20)
        print(f"✓ Reduced to {len(X)} samples with {y.nunique()} labels")
    
    # Cross-validation evaluation
    print("\n📊 Performing cross-validation...")
    try:
        # Adjust CV folds based on dataset size and class distribution
        n_classes = y.nunique()
        min_samples_per_class = y.value_counts().min()

        # Use fewer folds if dataset is small or classes are imbalanced
        if len(X) < 50 or min_samples_per_class < 3:
            cv_folds = min(3, min_samples_per_class)
        else:
            cv_folds = 5

        print(f"   Using {cv_folds}-fold cross-validation")

        cv_scores = cross_val_score(build_pipeline(), X, y, cv=cv_folds, scoring='accuracy')
        print(f"✓ Cross-validation scores: {cv_scores}")
        print(f"✓ Mean CV accuracy: {cv_scores.mean():.2%} (+/- {cv_scores.std()*2:.2%})")

        # Still create a train/test split for detailed evaluation
        # Ensure test size is adequate for number of classes
        min_test_samples = max(y.nunique(), 5)  # At least number of classes or 5 samples
        test_size = min(0.3, max(0.2, min_test_samples / len(X)))

        # Handle stratification carefully
        label_counts = y.value_counts()
        min_count = label_counts.min()

        if min_count >= 2 and len(X) * test_size >= y.nunique():
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=test_size, random_state=42, stratify=y
            )
        else:
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=test_size, random_state=42
            )
            print(f"   ⚠ Using random split (stratification not possible)")

        print(f"✓ Training samples: {len(X_train)}")
        print(f"✓ Testing samples: {len(X_test)}")

    except Exception as e:
        print(f"❌ Error in cross-validation: {e}")
        return
    
    # Build and train model
    print("\n🤖 Building and training model...")
    try:
        model = build_pipeline()
        model.fit(X_train, y_train)
        print("✓ Model trained successfully")
    except Exception as e:
        print(f"❌ Error training model: {e}")
        return
    
    # Evaluate model
    print("\n📈 Evaluating final model...")
    try:
        y_pred = model.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)

        print(f"\n{'=' * 60}")
        print(f"FINAL MODEL ACCURACY: {accuracy:.2%}")
        print(f"{'=' * 60}")

        # Show detailed metrics
        print("\nDetailed Classification Report:")
        print(classification_report(y_test, y_pred, zero_division=0))

        # Show confusion matrix for small test sets
        if len(X_test) <= 20:
            from sklearn.metrics import confusion_matrix
            cm = confusion_matrix(y_test, y_pred)
            print("\nConfusion Matrix:")
            print(cm)

    except Exception as e:
        print(f"❌ Error evaluating model: {e}")
    
    # Save model
    print("\n💾 Saving model...")
    try:
        joblib.dump(model, MODEL_FILE)
        print(f"✓ Model saved to {MODEL_FILE}")
        print(f"✓ Model size: {os.path.getsize(MODEL_FILE) / 1024:.1f} KB")
    except Exception as e:
        print(f"❌ Error saving model: {e}")
        return
    
    print("\n" + "=" * 60)
    print("✓ TRAINING COMPLETE!")
    print("=" * 60)
    print("\nNext steps:")
    print("  • Run predict.py to test predictions")
    print("  • Run streamlit run app.py to use the dashboard")

if __name__ == "__main__":
    main()