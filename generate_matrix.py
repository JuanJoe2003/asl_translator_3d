import numpy as np
import os
import tensorflow as tf
from tensorflow.keras.models import load_model
from sklearn.model_selection import train_test_split
from sklearn.metrics import confusion_matrix, classification_report
import seaborn as sns
import matplotlib.pyplot as plt

# --- CONFIGURATION ---
TARGET_ACTIONS = np.array(['accident', 'basketball', 'bed', 'before', 'bowling', 'call', 'candy', 'change', 'computer', 'cool', 'cousin', 'drink', 'go', 'help', 'short', 'tall', 'thanksgiving', 'thin', 'trade', 'who'])
# ---------------------

def find_data_root(start_dir, target_folder_name):
    print(f"🕵️‍♂️ Searching for folder named '{target_folder_name}'...")
    for root, dirs, files in os.walk(start_dir):
        # Case-insensitive search
        lower_dirs = [d.lower() for d in dirs]
        if target_folder_name.lower() in lower_dirs:
            # Found it! Return the directory CONTAINING the target
            found_path = os.path.join(root, dirs[lower_dirs.index(target_folder_name.lower())])
            # We want the parent of 'accident', because 'accident' is one of the classes
            return os.path.dirname(found_path)
    return None

# 1. LOCATE THE DATA
print("--- Step 1: Locating Data ---")
# We look for 'accident' because we know it exists in your dataset
dataset_root = find_data_root(os.getcwd(), 'accident')

if dataset_root:
    print(f"✅ FOUND DATASET ROOT AT: {dataset_root}")
else:
    print("❌ CRITICAL ERROR: Could not find the 'accident' folder anywhere.")
    print("   Please ensure your .npy files exist.")
    exit()

# 2. LOAD THE DATA
print("\n--- Step 2: Loading Sequences ---")
label_map = {label:num for num, label in enumerate(TARGET_ACTIONS)}
sequences, labels = [], []
files_count = 0

for action in TARGET_ACTIONS:
    # Handle case-sensitivity (e.g. folder is 'Accident' but action is 'accident')
    actual_folder = None
    for item in os.listdir(dataset_root):
        if item.lower() == action.lower():
            actual_folder = item
            break
            
    if not actual_folder:
        print(f"⚠️  Warning: Missing folder for '{action}'")
        continue

    action_path = os.path.join(dataset_root, actual_folder)
    file_list = [f for f in os.listdir(action_path) if f.endswith('.npy')]
    files_count += len(file_list)
    
    for file_name in file_list:
        window = np.load(os.path.join(action_path, file_name))
        sequences.append(window)
        labels.append(label_map[action])

print(f"ℹ️  Loaded {files_count} total sequences.")

if files_count == 0:
    print("❌ Error: Found folders, but no .npy files inside.")
    exit()

# 3. PREPARE & PREDICT
print("\n--- Step 3: Running Evaluation ---")
X = np.array(sequences)
y = tf.keras.utils.to_categorical(labels).astype(int)

# Use same split as training to ensure we test on unseen data
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.05, random_state=42)

# Load Model
model_name = 'sign_language_model.h5'
if os.path.exists(model_name):
    model = load_model(model_name)
else:
    # Look inside frontend/models if not in root
    alt_path = os.path.join('frontend', 'models', model_name)
    if os.path.exists(alt_path):
        model = load_model(alt_path)
    else:
        print(f"❌ Error: Could not find {model_name}")
        exit()

print(f"🧠 Model loaded. Testing on {len(X_test)} samples...")

yhat = model.predict(X_test)
ytrue = np.argmax(y_test, axis=1).tolist()
yhat = np.argmax(yhat, axis=1).tolist()

# 4. PLOT MATRIX
print("\n--- Step 4: Generating Chart ---")
cm = confusion_matrix(ytrue, yhat)

plt.figure(figsize=(14, 12))
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
            xticklabels=TARGET_ACTIONS, yticklabels=TARGET_ACTIONS)

accuracy = int(100 * (np.array(ytrue) == np.array(yhat)).mean())
plt.title(f'Confusion Matrix (Test Accuracy: {accuracy}%)')
plt.ylabel('Actual Sign (Truth)')
plt.xlabel('Predicted Sign (AI Output)')
plt.tight_layout()
plt.show()

print(classification_report(ytrue, yhat, target_names=TARGET_ACTIONS))