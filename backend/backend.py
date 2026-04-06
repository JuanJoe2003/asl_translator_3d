import json
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

ANIMATION_MAP = {}

def build_animation_map():
    print("Building animation map from WLASL dataset...")
    try:
        with open('missing.txt', 'r') as f:
            missing_ids = set(line.strip() for line in f)
        print(f"Loaded {len(missing_ids)} missing video IDs.")
    except FileNotFoundError:
        print("WARNING: missing.txt not found.")
        missing_ids = set()

    try:
        with open('WLASL_v0.3.json', 'r') as f:
            wlasl_data = json.load(f)
    except FileNotFoundError:
        print("FATAL ERROR: WLASL_v0.3.json not found in the backend folder.")
        return

    for entry in wlasl_data:
        gloss = entry['gloss']
        available_videos = []
        for instance in entry['instances']:
            video_id = instance['video_id']
            if video_id not in missing_ids:
                available_videos.append(video_id)
        
        if available_videos:
            ANIMATION_MAP[gloss] = available_videos
    
    print(f"Animation map built. Found {len(ANIMATION_MAP)} unique signs.")

@app.route('/translate', methods=['POST'])
def translate_text():
    text_to_translate = request.json['text'].lower()
    instructions = []
    
    if text_to_translate in ANIMATION_MAP:
        available_videos = ANIMATION_MAP[text_to_translate]
        video_id = available_videos[0]
        instructions.append(f"play:{video_id}.json")
    else:
        for letter in text_to_translate:
            instructions.append(f"spell:{letter}.json")

    return jsonify({"instructions": instructions})

if __name__ == '__main__':
    build_animation_map()
    app.run(debug=True)

 