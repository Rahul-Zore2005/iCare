# import json
# import random
# import sys
# import csv
# from dataclasses import dataclass
# from pathlib import Path
# from typing import Dict, List, Tuple, Optional

# import numpy as np
# from sklearn.linear_model import LogisticRegression
# from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
# from sklearn.svm import SVC
# from sklearn.neural_network import MLPClassifier
# from sklearn.model_selection import cross_val_score, GridSearchCV, StratifiedKFold
# from sklearn.preprocessing import StandardScaler
# from sklearn.metrics import accuracy_score, confusion_matrix, classification_report, f1_score
# from sklearn.utils.class_weight import compute_class_weight
# from sklearn.pipeline import Pipeline
# import warnings
# warnings.filterwarnings('ignore')


# # Simple multinomial logistic regression trained on (numeral, answer) features.


# @dataclass
# class Sample:
#     numeral: int
#     answer: int
#     label_idx: int  # 0: Normal, 1: Protanopia, 2: Deuteranopia, 3: Tritanopia


# def load_manifest(manifest_json: Path) -> List[Dict]:
#     with manifest_json.open("r", encoding="utf-8") as f:
#         return json.load(f)


# def load_real_data(responses_csv: Path, labels_csv: Optional[Path] = None, ground_truth_csv: Optional[Path] = None) -> List[Sample]:
#     """Load real user responses and labels from CSV files."""
#     samples: List[Sample] = []
    
#     # Load user labels if provided
#     user_labels = {}
#     if labels_csv and labels_csv.exists():
#         with labels_csv.open('r', encoding='utf-8') as f:
#             reader = csv.DictReader(f)
#             for row in reader:
#                 session_id = row['session_id']
#                 user_label = row['user_label']
#                 label_map = {"Normal": 0, "Protanopia": 1, "Deuteranopia": 2, "Tritanopia": 3}
#                 user_labels[session_id] = label_map.get(user_label, 0)
    
#     # Load ground truth if provided
#     ground_truth = {}
#     if ground_truth_csv and ground_truth_csv.exists():
#         with ground_truth_csv.open('r', encoding='utf-8') as f:
#             reader = csv.DictReader(f)
#             for row in reader:
#                 numeral = int(row['numeral'])
#                 expected_answer = int(row['expected_normal_answer'])
#                 ground_truth[numeral] = expected_answer
    
#     # Load responses
#     with responses_csv.open('r', encoding='utf-8') as f:
#         reader = csv.DictReader(f)
#         for row in reader:
#             numeral = int(row['numeral'])
#             type_idx = int(row['type_idx'])
#             answer = int(row['answer'])
            
#             # Use session_id as a simple identifier (you might want to modify this)
#             session_id = f"session_{len(samples) // 10}"  # Group every 10 responses as a session
#             label_idx = user_labels.get(session_id, 0)  # Default to Normal if no label
            
#             # If no labels provided, create synthetic labels based on response patterns
#             if not user_labels:
#                 # Analyze response patterns to infer color blindness type
#                 if type_idx == 1 and answer != numeral:  # Wrong on Protanopia plates
#                     label_idx = 1  # Protanopia
#                 elif type_idx == 2 and answer != numeral:  # Wrong on Deuteranopia plates
#                     label_idx = 2  # Deuteranopia
#                 elif type_idx == 3 and answer != numeral:  # Wrong on Tritanopia plates
#                     label_idx = 3  # Tritanopia
#                 else:
#                     label_idx = 0  # Normal
            
#             samples.append(Sample(numeral=numeral, answer=answer, label_idx=label_idx))
    
#     return samples, ground_truth


# def synthesize_dataset(manifest: List[Dict], n_users: int = 200) -> List[Sample]:
#     # Creates synthetic responses to bootstrap the pipeline until real data is collected.
#     # Rules: For each simulated user with a latent type, their answers follow plate type bias.
#     rng = random.Random(42)
#     samples: List[Sample] = []
#     classes = ["Normal", "Protanopia", "Deuteranopia", "Tritanopia"]
#     for _ in range(n_users):
#         label_idx = rng.randrange(len(classes))
#         for item in manifest:
#             plate = int(item.get("plate_id", item.get("numeral", 0)))  # Handle both formats
#             # Ground-truth shown number bucket by type_idx, but inject noise per class
#             base = item.get("type_idx", 0)
#             # fabricate an answer correlated with plate type and user class
#             bias = (label_idx + base) % 10
#             answer = (10 * base + bias) % 100
#             # add noise
#             answer += rng.randrange(0, 5)
#             answer %= 100
#             samples.append(Sample(numeral=plate, answer=answer, label_idx=label_idx))
#     return samples


# def augment_data(samples: List[Sample], augmentation_factor: float = 2.0) -> List[Sample]:
#     """
#     Augment training data to improve model robustness.
#     """
#     rng = random.Random(42)
#     augmented_samples = samples.copy()
    
#     # Calculate how many samples to add
#     n_to_add = int(len(samples) * (augmentation_factor - 1.0))
    
#     for _ in range(n_to_add):
#         # Select a random sample to augment
#         base_sample = rng.choice(samples)
        
#         # Create variations based on color blindness patterns
#         if base_sample.label_idx == 0:  # Normal vision
#             # Normal users might occasionally make small errors
#             noise = rng.randint(-2, 2)
#             new_answer = max(0, min(99, base_sample.answer + noise))
#         elif base_sample.label_idx == 1:  # Protanopia
#             # Protanopia users confuse red-green, might see different numbers
#             confusion_answers = [0, 1, 2, 3, 8, 9]  # Common confusion patterns
#             if rng.random() < 0.3:  # 30% chance of confusion
#                 new_answer = rng.choice(confusion_answers)
#             else:
#                 new_answer = base_sample.answer
#         elif base_sample.label_idx == 2:  # Deuteranopia
#             # Deuteranopia users have different red-green confusion patterns
#             confusion_answers = [0, 2, 5, 6, 8]
#             if rng.random() < 0.3:
#                 new_answer = rng.choice(confusion_answers)
#             else:
#                 new_answer = base_sample.answer
#         else:  # Tritanopia
#             # Tritanopia users confuse blue-yellow
#             confusion_answers = [0, 1, 3, 7, 9]
#             if rng.random() < 0.25:  # Less common
#                 new_answer = rng.choice(confusion_answers)
#             else:
#                 new_answer = base_sample.answer
        
#         # Add the augmented sample
#         augmented_sample = Sample(
#             numeral=base_sample.numeral,
#             answer=new_answer,
#             label_idx=base_sample.label_idx
#         )
#         augmented_samples.append(augmented_sample)
    
#     return augmented_samples


# def build_feature_map(numerals: List[int], has_ground_truth: bool = False) -> Tuple[Dict[int, int], int]:
#     numerals_sorted = sorted(set(numerals))
#     id_to_idx = {nid: i for i, nid in enumerate(numerals_sorted)}
#     answer_dim = 100
#     correctness_dim = 1 if has_ground_truth else 0
#     type_dim = 4  # 3 plate types + 1 type-specific correctness
    
#     # Enhanced feature dimensions
#     pattern_dim = 10  # Response pattern features
#     confidence_dim = 5  # Confidence-based features
#     interaction_dim = 20  # Interaction features between numeral and answer
    
#     feat_dim = len(id_to_idx) + answer_dim + correctness_dim + type_dim + pattern_dim + confidence_dim + interaction_dim
#     return id_to_idx, feat_dim


# def sample_to_feature(x: Sample, id_to_idx: Dict[int, int], feat_dim: int, ground_truth: Dict[int, int] = None, all_samples: List[Sample] = None) -> np.ndarray:
#     answer_dim = 100
#     offset = len(id_to_idx)
#     feat = np.zeros((feat_dim,), dtype=np.float32)
    
#     # 1. Numeral one-hot encoding
#     i = id_to_idx.get(x.numeral)
#     if i is not None:
#         feat[i] = 1.0
    
#     # 2. Answer one-hot encoding
#     feat[offset + int(max(0, min(99, x.answer)))] = 1.0
    
#     current_offset = offset + answer_dim
    
#     # 3. Enhanced correctness features for healthcare accuracy
#     if ground_truth and x.numeral in ground_truth:
#         expected = ground_truth[x.numeral]
#         is_correct = 1.0 if x.answer == expected else 0.0
        
#         # Add correctness as additional feature
#         feat[current_offset] = is_correct
#         current_offset += 1
            
#         # Add plate type-specific correctness (critical for color blindness detection)
#         # Type 1: Protanopia plates, Type 2: Deuteranopia plates, Type 3: Tritanopia plates
#         plate_type = (x.numeral % 3) + 1  # Derive type from numeral pattern
#         if current_offset + 3 < len(feat):
#             # One-hot encode plate type
#             feat[current_offset + (plate_type - 1)] = 1.0
            
#             # Add type-specific correctness (crucial for diagnosis)
#             feat[current_offset + 3] = is_correct * (plate_type / 3.0)  # Weighted by type importance
#         current_offset += 4
#     else:
#         # Skip correctness features if no ground truth
#         current_offset += 1 if ground_truth else 0
#         current_offset += 4  # Skip type features
    
#     # 4. Enhanced pattern features
#     if current_offset + 10 <= len(feat):
#         # Response consistency patterns
#         feat[current_offset] = abs(x.answer - x.numeral) / 100.0  # Normalized difference
#         feat[current_offset + 1] = 1.0 if x.answer == x.numeral else 0.0  # Exact match
#         feat[current_offset + 2] = 1.0 if abs(x.answer - x.numeral) <= 1 else 0.0  # Close match
#         feat[current_offset + 3] = 1.0 if abs(x.answer - x.numeral) >= 10 else 0.0  # Far off
        
#         # Digit-level analysis
#         numeral_digits = [int(d) for d in str(x.numeral).zfill(2)]
#         answer_digits = [int(d) for d in str(x.answer).zfill(2)]
#         feat[current_offset + 4] = 1.0 if numeral_digits[0] == answer_digits[0] else 0.0  # First digit match
#         feat[current_offset + 5] = 1.0 if numeral_digits[1] == answer_digits[1] else 0.0  # Second digit match
        
#         # Color blindness specific patterns
#         feat[current_offset + 6] = 1.0 if x.answer in [0, 1, 2, 3] else 0.0  # Common confusion answers
#         feat[current_offset + 7] = 1.0 if x.answer == 0 and x.numeral != 0 else 0.0  # "Can't see" pattern
#         feat[current_offset + 8] = float(x.numeral % 10) / 10.0  # Numeral modulo feature
#         feat[current_offset + 9] = float(x.answer % 10) / 10.0  # Answer modulo feature
#         current_offset += 10
    
#     # 5. Confidence-based features
#     if current_offset + 5 <= len(feat):
#         # Response time simulation (in real implementation, use actual response time)
#         simulated_confidence = 1.0 - (abs(x.answer - x.numeral) / 100.0)
#         feat[current_offset] = simulated_confidence
#         feat[current_offset + 1] = 1.0 if simulated_confidence > 0.8 else 0.0  # High confidence
#         feat[current_offset + 2] = 1.0 if simulated_confidence < 0.3 else 0.0  # Low confidence
#         feat[current_offset + 3] = float(len(str(x.answer))) / 3.0  # Answer length normalized
#         feat[current_offset + 4] = 1.0 if x.answer > 50 else 0.0  # High number bias
#         current_offset += 5
    
#     # 6. Interaction features between numeral and answer
#     if current_offset + 20 <= len(feat):
#         # Polynomial interactions
#         feat[current_offset] = (x.numeral * x.answer) / 10000.0  # Normalized product
#         feat[current_offset + 1] = ((x.numeral + x.answer) ** 2) / 20000.0  # Sum squared
#         feat[current_offset + 2] = abs(x.numeral - x.answer) ** 0.5 / 10.0  # Square root of difference
        
#         # Binned interactions
#         numeral_bin = x.numeral // 10
#         answer_bin = x.answer // 10
#         for i in range(10):
#             feat[current_offset + 3 + i] = 1.0 if numeral_bin == i else 0.0
#         for i in range(7):  # 0-6 for answer bins 0-60+
#             feat[current_offset + 13 + i] = 1.0 if answer_bin == i else 0.0
    
#     return feat


# def train_advanced_model(
#     X: np.ndarray,
#     y: np.ndarray,
#     num_classes: int,
#     use_cross_validation: bool = True,
# ) -> Tuple[object, np.ndarray, np.ndarray, Dict]:
#     """
#     Train advanced models with hyperparameter tuning and cross-validation.
#     Returns the best model, weights, bias, and performance metrics.
#     """
#     class_names = ["Normal", "Protanopia", "Deuteranopia", "Tritanopia"]
    
#     # Compute class weights for imbalanced data
#     class_weights = compute_class_weight('balanced', classes=np.unique(y), y=y)
#     class_weight_dict = {i: class_weights[i] for i in range(len(class_weights))}
    
#     # Define models to try - focusing on Logistic Regression variants
#     models = {
#         'Multinomial Logistic Regression': LogisticRegression(
#             solver="lbfgs", max_iter=2000, class_weight='balanced', 
#             multi_class='multinomial', random_state=42
#         )
#     }
    
#     # Hyperparameter grids for tuning
#     param_grids = {
#         'Multinomial Logistic Regression': {
#             'C': [0.1, 1.0, 10.0, 100.0],
#             'penalty': ['l2', None],
#             'solver': ['lbfgs', 'newton-cg']
#         }
#     }
    
#     best_model = None
#     best_score = 0
#     best_model_name = ""
#     results = {}
    
#     # Cross-validation setup - use fewer splits for smaller datasets
#     cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
    
#     print("Training and evaluating multiple models...")
#     print("=" * 60)
    
#     for name, model in models.items():
#         print(f"\nTraining {name}...")
        
#         if use_cross_validation and name in param_grids:
#             # Hyperparameter tuning with GridSearchCV
#             grid_search = GridSearchCV(
#                 model, param_grids[name], cv=cv, 
#                 scoring='f1_weighted', n_jobs=-1, verbose=0
#             )
#             grid_search.fit(X, y)
#             tuned_model = grid_search.best_estimator_
#             best_params = grid_search.best_params_
#             print(f"Best parameters: {best_params}")
#         else:
#             # Use default parameters
#             tuned_model = model
#             tuned_model.fit(X, y)
#             best_params = "Default"
        
#         # Cross-validation scores
#         if use_cross_validation:
#             cv_scores = cross_val_score(tuned_model, X, y, cv=cv, scoring='f1_weighted')
#             mean_cv_score = cv_scores.mean()
#             std_cv_score = cv_scores.std()
#             print(f"CV F1 Score: {mean_cv_score:.4f} (+/- {std_cv_score * 2:.4f})")
#         else:
#             mean_cv_score = 0
#             std_cv_score = 0
        
#         # Training performance
#         tuned_model.fit(X, y)
#         y_pred = tuned_model.predict(X)
#         train_accuracy = accuracy_score(y, y_pred)
#         train_f1 = f1_score(y, y_pred, average='weighted')
        
#         print(f"Training Accuracy: {train_accuracy:.4f} ({train_accuracy*100:.2f}%)")
#         print(f"Training F1 Score: {train_f1:.4f}")
        
#         # Store results
#         results[name] = {
#             'model': tuned_model,
#             'cv_score': mean_cv_score,
#             'cv_std': std_cv_score,
#             'train_accuracy': train_accuracy,
#             'train_f1': train_f1,
#             'best_params': best_params
#         }
        
#         # Select best model based on CV score (or training F1 if no CV)
#         score_to_compare = mean_cv_score if use_cross_validation else train_f1
#         if score_to_compare > best_score:
#             best_score = score_to_compare
#             best_model = tuned_model
#             best_model_name = name
    
#     print("\n" + "=" * 60)
#     print(f"BEST MODEL: {best_model_name}")
#     print(f"Best Score: {best_score:.4f}")
#     print("=" * 60)
    
#     # Final evaluation of best model
#     best_model.fit(X, y)
#     y_pred = best_model.predict(X)
    
#     # Print detailed results for best model
#     print(f"\nFinal {best_model_name} Results:")
#     print(f"Training Accuracy: {accuracy_score(y, y_pred):.4f}")
#     print(f"Training F1 Score: {f1_score(y, y_pred, average='weighted'):.4f}")
    
#     # Confusion matrix
#     cm = confusion_matrix(y, y_pred)
#     print("\nConfusion Matrix:")
#     print("Rows: True labels, Columns: Predicted labels")
#     print(cm)
    
#     # Classification report
#     print("\nClassification Report:")
#     print(classification_report(y, y_pred, target_names=class_names))
    
#     # Extract weights and bias for compatibility (if applicable)
#     W, b = extract_model_params(best_model, X.shape[1], num_classes)
    
#     return best_model, W, b, results


# def extract_model_params(model, n_features: int, n_classes: int) -> Tuple[np.ndarray, np.ndarray]:
#     """Extract weights and bias from trained model for compatibility."""
#     if hasattr(model, 'coef_') and hasattr(model, 'intercept_'):
#         # Linear models (Logistic Regression, SVM)
#         W = model.coef_.astype(np.float32)
#         b = model.intercept_.astype(np.float32)
#     elif hasattr(model, 'feature_importances_'):
#         # Tree-based models (Random Forest, Gradient Boosting)
#         # Create pseudo-weights from feature importances
#         importances = model.feature_importances_
#         W = np.tile(importances, (n_classes, 1)).astype(np.float32)
#         b = np.zeros(n_classes, dtype=np.float32)
#     else:
#         # Neural networks or other models
#         # Create identity weights as fallback
#         W = np.eye(n_classes, n_features, dtype=np.float32)
#         b = np.zeros(n_classes, dtype=np.float32)
    
#     return W, b


# def main() -> None:
#     if len(sys.argv) < 3:
#         print("Usage: python scripts/train_response_model.py <web_manifest.json> <out_weights.json> [responses.csv] [labels.csv] [ground_truth.csv]")
#         print("  If responses.csv is provided, use real data instead of synthetic")
#         sys.exit(1)
#     manifest_json = Path(sys.argv[1])
#     out_weights = Path(sys.argv[2])
#     manifest = load_manifest(manifest_json)
    
#     # Check if real data is provided
#     if len(sys.argv) >= 4:
#         responses_csv = Path(sys.argv[3])
#         labels_csv = Path(sys.argv[4]) if len(sys.argv) >= 5 else None
#         ground_truth_csv = Path(sys.argv[5]) if len(sys.argv) >= 6 else None
        
#         if responses_csv.exists():
#             print(f"Loading real data from {responses_csv}")
#             samples, ground_truth = load_real_data(responses_csv, labels_csv, ground_truth_csv)
#         else:
#             print(f"responses.csv not found at {responses_csv}, using synthetic data")
#             samples = synthesize_dataset(manifest, n_users=300)
#             ground_truth = {}
#     else:
#         print("Using synthetic data (provide responses.csv for real data)")
#         samples = synthesize_dataset(manifest, n_users=300)
#         ground_truth = {}

#     # Apply data augmentation for better model performance
#     print(f"Original dataset size: {len(samples)} samples")
#     if len(samples) < 1000:  # Only augment if we have limited data
#         samples = augment_data(samples, augmentation_factor=2.5)
#         print(f"Augmented dataset size: {len(samples)} samples")
    
#     numerals = [s.numeral for s in samples]
#     has_ground_truth = len(ground_truth) > 0
#     id_to_idx, feat_dim = build_feature_map(numerals, has_ground_truth)
    
#     print(f"Feature dimension: {feat_dim}")
#     print(f"Building features for {len(samples)} samples...")
    
#     X = np.stack([sample_to_feature(s, id_to_idx, feat_dim, ground_truth, samples) for s in samples], axis=0)
#     y = np.array([s.label_idx for s in samples], dtype=np.int64)

#     # Add simple type one-hot features from manifest (if present)
#     type_onehot = np.zeros((len(samples), 3), dtype=np.float32)
#     type_map: Dict[int, int] = {1: 0, 2: 1, 3: 2}
#     for i, s in enumerate(samples):
#         idx = type_map.get(s.label_idx, None)
#         if idx is not None and 0 <= idx < 3:
#             type_onehot[i, idx] = 1.0
#     # Concatenate extra features
#     X = np.concatenate([X, type_onehot], axis=1)
    
#     print(f"Final feature matrix shape: {X.shape}")
#     print(f"Class distribution: {np.bincount(y)}")

#     # Use advanced model training with cross-validation and hyperparameter tuning
#     best_model, W, b, training_results = train_advanced_model(X, y, num_classes=4, use_cross_validation=True)

#     correctness_offset = len(id_to_idx) + 100
#     type_offset = correctness_offset + (1 if has_ground_truth else 0)
    
#     # Enhanced payload with model metadata and performance metrics
#     payload = {
#         "classes": ["Normal", "Protanopia", "Deuteranopia", "Tritanopia"],
#         "W": W.tolist(),
#         "b": b.tolist(),
#         "feature": {
#             "numeral_offset": 0,
#             "answer_offset": len(id_to_idx),
#             "answer_dim": 100,
#             "correctness_offset": correctness_offset if has_ground_truth else None,
#             "correctness_dim": 1 if has_ground_truth else 0,
#             "extra_type_offset": type_offset,
#             "extra_type_dim": 3,
#             "numerals": sorted(id_to_idx.keys()),
#         },
#         "model_metadata": {
#             "model_type": type(best_model).__name__,
#             "feature_count": X.shape[1],
#             "training_samples": len(samples),
#             "has_ground_truth": has_ground_truth,
#             "augmentation_applied": len(samples) >= 1000,
#             "cross_validation_used": True
#         },
#         "performance_metrics": {
#             "best_model_name": [name for name, result in training_results.items() 
#                               if result['model'] == best_model][0],
#             "training_accuracy": float(training_results[[name for name, result in training_results.items() 
#                                      if result['model'] == best_model][0]]['train_accuracy']),
#             "cv_score": float(training_results[[name for name, result in training_results.items() 
#                             if result['model'] == best_model][0]]['cv_score']),
#             "all_model_results": {name: {
#                 "train_accuracy": float(result['train_accuracy']),
#                 "train_f1": float(result['train_f1']),
#                 "cv_score": float(result['cv_score']),
#                 "cv_std": float(result['cv_std'])
#             } for name, result in training_results.items()}
#         }
#     }
#     out_weights.parent.mkdir(parents=True, exist_ok=True)
#     with out_weights.open("w", encoding="utf-8") as f:
#         json.dump(payload, f)
#     print(f"Wrote weights to {out_weights}")


# if __name__ == "__main__":
#     main()


import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold, GridSearchCV
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, VotingClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.svm import SVC
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report

# ==============================
# Advanced Training Function
# ==============================
def train_advanced_model(X, y):
    """
    Trains multiple ML models for color blindness classification,
    performs GridSearchCV hyperparameter tuning, and returns the best model.
    """

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    # Define models
    models = {
        'Multinomial Logistic Regression': LogisticRegression(
            solver="lbfgs", max_iter=2000, class_weight='balanced',
            multi_class='multinomial', random_state=42
        ),
        'Random Forest': RandomForestClassifier(
            n_estimators=200, class_weight='balanced', random_state=42
        ),
        'Gradient Boosting': GradientBoostingClassifier(random_state=42),
        'Neural Net (MLP)': Pipeline([
            ("scaler", StandardScaler()),
            ("clf", MLPClassifier(max_iter=500, random_state=42))
        ]),
        'SVM (RBF)': Pipeline([
            ("scaler", StandardScaler()),
            ("clf", SVC(kernel='rbf', class_weight='balanced', probability=True, random_state=42))
        ])
    }

    # Define param grids for each
    param_grids = {
        'Multinomial Logistic Regression': {
            'C': [0.1, 1.0, 10.0],
            'penalty': ['l2'],
            'solver': ['lbfgs', 'newton-cg']
        },
        'Random Forest': {
            'n_estimators': [100, 200, 300],
            'max_depth': [None, 10, 20]
        },
        'Gradient Boosting': {
            'n_estimators': [100, 200],
            'learning_rate': [0.05, 0.1],
            'max_depth': [3, 5]
        },
        'Neural Net (MLP)': {
            'clf__hidden_layer_sizes': [(64,), (128, 64)],
            'clf__alpha': [0.0001, 0.001]
        },
        'SVM (RBF)': {
            'clf__C': [0.1, 1, 10],
            'clf__gamma': ['scale', 0.01, 0.001]
        }
    }

    best_models = {}
    results = []

    # Train all models with GridSearchCV
    for name, model in models.items():
        print(f"\nTraining {name}...")
        grid = GridSearchCV(
            model,
            param_grids[name],
            cv=cv,
            scoring="f1_weighted",
            n_jobs=-1,
            verbose=1
        )
        grid.fit(X, y)

        print(f"Best params for {name}: {grid.best_params_}")
        print(f"Best CV F1 (weighted): {grid.best_score_:.4f}")

        best_models[name] = grid.best_estimator_
        results.append((name, grid.best_score_, grid.best_estimator_))

    # Pick best single model
    results.sort(key=lambda x: x[1], reverse=True)
    best_name, best_score, best_model = results[0]
    print(f"\nBest individual model: {best_name} (CV F1 = {best_score:.4f})")

    # Build Ensemble (Voting Classifier) using top 3 models
    top_models = results[:3]
    ensemble = VotingClassifier(
        estimators=[(n, m) for n, _, m in top_models],
        voting='soft', n_jobs=-1
    )
    ensemble.fit(X, y)
    print("\nEnsemble Voting Classifier trained with top 3 models.")

    return best_model, ensemble, best_models

# ==============================
# Example Usage
# ==============================
if __name__ == "__main__":
    # Example synthetic dataset
    from sklearn.datasets import make_classification
    X, y = make_classification(
        n_samples=1000, n_features=50, n_informative=20, n_classes=4,
        random_state=42
    )

    best_model, ensemble, all_models = train_advanced_model(X, y)

    # Quick check on training set
    preds = ensemble.predict(X)
    print("\nClassification Report (Ensemble on Training Data):")
    print(classification_report(y, preds))
