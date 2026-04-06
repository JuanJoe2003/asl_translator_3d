import numpy as np
import os
from sklearn.model_selection import train_test_split
from tensorflow.keras.utils import to_categorical
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout, Bidirectional
from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau

# --- CONFIGURATION ---
DATA_PATH = os.path.join('Alphabet_Data') 
TARGET_SIGNS = np.array(list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")) # Fixed variable name!
# ---------------------

def load_data():
    print(f"📂 Loading data from {DATA_PATH}...")
    label_map = {label:num for num, label in enumerate(TARGET_SIGNS)}
    sequences, labels = [], []
    
    for sign in TARGET_SIGNS:
        sign_path = os.path.join(DATA_PATH, sign)
        if not os.path.exists(sign_path):
            print(f"⚠️ Warning: Missing folder for '{sign}'")
            continue
            
        files = [f for f in os.listdir(sign_path) if f.endswith('.npy')]
        for file_name in files:
            res = np.load(os.path.join(sign_path, file_name))
            sequences.append(res)
            labels.append(label_map[sign])
            
    if len(sequences) == 0:
        print("❌ ERROR: No data found. Run process_alphabets.py first.")
        exit()
        
    print(f"✅ Loaded {len(sequences)} total alphabet samples.")
    X = np.array(sequences)
    y = to_categorical(labels).astype(int)
    
    # Split the data
    return train_test_split(X, y, test_size=0.05, random_state=42)

# 1. Load the Data
X_train, X_test, y_train, y_test = load_data()

# 2. Build the Heavyweight Neural Network
print("\n🚀 Building Advanced Alphabet Model...")
model = Sequential()
# Thicker first layer (128 neurons instead of 64)
model.add(Bidirectional(LSTM(128, return_sequences=True, activation='relu'), input_shape=(40, 63)))
model.add(Dropout(0.3)) # Higher dropout to prevent memorizing the Kaggle data
# Added a middle layer for deeper pattern recognition
model.add(Bidirectional(LSTM(64, return_sequences=True, activation='relu')))
model.add(Dropout(0.3))
# Final LSTM layer
model.add(Bidirectional(LSTM(32, return_sequences=False, activation='relu')))
model.add(Dropout(0.2))
model.add(Dense(64, activation='relu'))
model.add(Dense(TARGET_SIGNS.shape[0], activation='softmax'))

model.compile(optimizer='Adam', loss='categorical_crossentropy', metrics=['categorical_accuracy'])

# 3. Safety Nets
callbacks = [
    EarlyStopping(monitor='val_categorical_accuracy', patience=25, restore_best_weights=True),
    ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=8, min_lr=0.00001)
]

# 4. Train
print("\n🧠 Starting Training...")
model.fit(X_train, y_train, epochs=300, validation_data=(X_test, y_test), callbacks=callbacks)

# 5. Save the Alphabet Brain
print("\n💾 Saving Model...")
model.save('alphabet_model.h5')
np.save('alphabet_labels.npy', TARGET_SIGNS) # Save the A-Z list for the live predictor
print("✅ Training Complete! Saved as 'alphabet_model.h5' and 'alphabet_labels.npy'")