import os
import numpy as np

DATA_PATH = os.path.join('frontend', 'models')
TARGET_WORDS = ['accident', 'basketball', 'bed', 'before', 'bowling', 'call', 'candy', 'change', 
                'computer', 'cool', 'cousin', 'drink', 'go', 'help', 'short', 'tall', 
                'thanksgiving', 'thin', 'trade', 'who']

def get_class_counts():
    files = [f for f in os.listdir(DATA_PATH) if f.endswith('.npy') and "_aug" not in f]
    counts = {word: 0 for word in TARGET_WORDS}
    for f in files:
        for word in TARGET_WORDS:
            if f.startswith(word + '_') or f.startswith(word + '.') or f == f"{word}.npy":
                counts[word] += 1
                break
    return counts

def augment_data():
    print(f"⚡ Starting Smart Augmentation in {DATA_PATH}...")
    
    # 1. Analyze the health of the dataset
    counts = get_class_counts()
    print("--- Current Data Health ---")
    for word, count in counts.items():
        print(f"{word.ljust(15)}: {count} original samples")
    print("---------------------------")

    files = [f for f in os.listdir(DATA_PATH) if f.endswith('.npy') and "_aug" not in f]
    new_files_count = 0

    for file_name in files:
        # Identify the word
        current_word = None
        for word in TARGET_WORDS:
            if file_name.startswith(word + '_') or file_name.startswith(word + '.') or file_name == f"{word}.npy":
                current_word = word
                break
        
        if not current_word: continue

        # 2. DECIDE AGGRESSION LEVEL
        # If we have very little data, clone aggressively (10x)
        # If we have okay data, clone gently (2x)
        original_count = counts[current_word]
        if original_count < 20:
            num_clones = 10
        elif original_count < 50:
            num_clones = 5
        else:
            num_clones = 2

        file_path = os.path.join(DATA_PATH, file_name)
        try:
            data = np.load(file_path) # Shape: (40, 225)
            
            for i in range(num_clones):
                # Copy original data
                aug_data = data.copy()
                
                # A. JITTER (Random noise - simulates bad webcam)
                noise = np.random.normal(0, 0.02, aug_data.shape)
                aug_data += noise

                # B. SCALING (Zoom in/out - simulates distance)
                scale_factor = np.random.uniform(0.9, 1.1) # +/- 10% zoom
                aug_data = aug_data * scale_factor

                # C. SHIFT (Move left/right/up/down)
                shift_x = np.random.uniform(-0.05, 0.05)
                shift_y = np.random.uniform(-0.05, 0.05)
                # Apply shift only to x (0,3,6...) and y (1,4,7...) coordinates
                aug_data[:, 0::3] += shift_x
                aug_data[:, 1::3] += shift_y
                
                # Save
                new_name = file_name.replace('.npy', f'_aug_{i}.npy')
                np.save(os.path.join(DATA_PATH, new_name), aug_data)
                new_files_count += 1
                
        except Exception as e:
            print(f"Skipped {file_name}: {e}")

    print(f"\n✅ Success! Generated {new_files_count} new synthetic samples.")
    print(f"🚀 Run 'train_model.py' now to teach the brain.")

if __name__ == "__main__":
    augment_data()