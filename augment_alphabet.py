import numpy as np
import os

# --- CONFIGURATION ---
DATA_PATH = 'Alphabet_Data'
ALPHABETS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
NOISE_LEVEL = 0.02 # Adds a 2% random jitter to the coordinates
# ---------------------

print("🧬 Starting Data Augmentation (Adding Jitter)...")
total_augmented = 0

for letter in ALPHABETS:
    letter_path = os.path.join(DATA_PATH, letter)
    if not os.path.exists(letter_path): continue
    
    files = [f for f in os.listdir(letter_path) if f.endswith('.npy') and not f.startswith('aug_')]
    print(f"📂 Augmenting {len(files)} files for '{letter}'...")
    
    for file_name in files:
        file_path = os.path.join(letter_path, file_name)
        data = np.load(file_path)
        
        # Create a "shaky" version of the exact same hand sign
        noise = np.random.normal(0, NOISE_LEVEL, data.shape)
        augmented_data = data + noise
        
        # Save the new shaky version
        save_path = os.path.join(letter_path, f"aug_{file_name}")
        np.save(save_path, augmented_data)
        total_augmented += 1

print(f"\n🎉 Success! Added {total_augmented} augmented sequences to the dataset.")