import os
import numpy as np
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout, Bidirectional, Conv1D, MaxPooling1D, BatchNormalization, Flatten
from tensorflow.keras.utils import to_categorical
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau
from sklearn.model_selection import train_test_split

# --- CONFIGURATION ---
DATA_PATH = os.path.join('frontend', 'models') 
SEQUENCE_LENGTH = 40 
TARGET_SIGNS = np.array([
    'accident', 'basketball', 'bed', 'before', 'bowling', 
    'call', 'candy', 'change', 'computer', 'cool', 
    'cousin', 'drink', 'go', 'help', 'short', 
    'tall', 'thanksgiving', 'thin', 'trade', 'who'
])
# ---------------------

def load_data():
    print(f"📂 Loading data from {DATA_PATH}...")
    label_map = {label: num for num, label in enumerate(TARGET_SIGNS)}
    sequences, labels = [], []
    
    try:
        all_files = [f for f in os.listdir(DATA_PATH) if f.endswith('.npy')]
    except FileNotFoundError:
        print(f"❌ Error: Folder {DATA_PATH} not found!")
        return np.array([]), np.array([])

    print(f"🔍 Found {len(all_files)} total files. Scanning...")

    class_counts = {word: 0 for word in TARGET_SIGNS}
    
    for file_name in all_files:
        lower_name = file_name.lower()
        
        for word in TARGET_SIGNS:
            if lower_name.startswith(word + '_') or lower_name.startswith(word + '.') or lower_name == f"{word}.npy":
                file_path = os.path.join(DATA_PATH, file_name)
                try:
                    res = np.load(file_path)
                    if res.shape[0] != SEQUENCE_LENGTH:
                        if res.shape[0] > SEQUENCE_LENGTH:
                            res = res[:SEQUENCE_LENGTH]
                        else:
                            pad = np.zeros((SEQUENCE_LENGTH - res.shape[0], 225))
                            res = np.concatenate([res, pad])
                    sequences.append(res)
                    labels.append(label_map[word])
                    class_counts[word] += 1
                except Exception as e:
                    print(f"⚠️ Corrupt: {file_name}")
                break 

    print("\n--- 📊 Data Distribution ---")
    total_loaded = 0
    for word, count in class_counts.items():
        status = "✅" if count >= 30 else "⚠️"
        if count == 0: status = "❌"
        print(f"{word.ljust(15)}: {status} {count} samples")
        total_loaded += count
    print(f"----------------------------")
    print(f"Total Training Samples: {total_loaded}\n")
    
    return np.array(sequences), to_categorical(labels).astype(int)

def train_model():
    X, y = load_data()
    if len(X) == 0: return

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.1, random_state=42)

    # --- ADVANCED MODEL ARCHITECTURE ---
    model = Sequential()
    
    # 1. Convolutional Layers (Extracts Motion Features)
    model.add(Conv1D(filters=64, kernel_size=3, activation='relu', input_shape=(SEQUENCE_LENGTH, 225)))
    model.add(BatchNormalization())
    model.add(MaxPooling1D(pool_size=2))
    
    model.add(Conv1D(filters=128, kernel_size=3, activation='relu'))
    model.add(BatchNormalization())
    model.add(MaxPooling1D(pool_size=2))

    # 2. LSTM Layers (Understands Sequence)
    model.add(Bidirectional(LSTM(128, return_sequences=True)))
    model.add(Dropout(0.4))
    
    model.add(Bidirectional(LSTM(64, return_sequences=False)))
    model.add(Dropout(0.4))

    # 3. Dense Layers (Decision Making)
    model.add(Dense(128, activation='relu'))
    model.add(Dropout(0.3))
    model.add(Dense(64, activation='relu'))
    model.add(Dense(len(TARGET_SIGNS), activation='softmax'))

    model.compile(optimizer='Adam', loss='categorical_crossentropy', metrics=['categorical_accuracy'])

    # Callbacks (More patience this time)
    callbacks = [
        EarlyStopping(monitor='val_loss', patience=30, verbose=1, restore_best_weights=True),
        ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=10, min_lr=0.000001, verbose=1),
        ModelCheckpoint('sign_language_model.h5', monitor='val_categorical_accuracy', save_best_only=True, verbose=1)
    ]

    print("🚀 Starting training (Deep ConvLSTM Model)...")
    model.fit(X_train, y_train, epochs=300, batch_size=32, validation_data=(X_test, y_test), callbacks=callbacks)
    
    np.save('sign_labels.npy', TARGET_SIGNS)
    model.save('sign_language_model.h5')
    print("✅ Training Complete!")

if __name__ == "__main__":
    train_model()