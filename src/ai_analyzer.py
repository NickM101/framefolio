import base64
import io
import json
import ollama
from PIL import Image
from pydantic import BaseModel
from typing import List
from src.db import init_db

# Ollama runs as a WSL2 service; localhost:11434 is reachable from here.
# (Previously it ran on the Windows host and required the gateway IP.)
OLLAMA_HOST = "http://localhost:11434"
MODEL = "qwen2.5vl:3b"  # note: no dash, matches the pulled tag
MAX_DIMENSION = 512  # downscale before sending; big speed win on CPU inference

client = ollama.Client(host=OLLAMA_HOST)

class ImageAnalysis(BaseModel):
    description: str
    category: str
    tags: List[str]
    confidence: float

def encode_image(img_path: str) -> str:
    """Read, downscale and JPEG-encode an image to a base64 string."""
    with Image.open(img_path) as img:
        img = img.convert("RGB")
        img.thumbnail((MAX_DIMENSION, MAX_DIMENSION))
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode("utf-8")

def analyze_image(img_path: str) -> ImageAnalysis:
    response = client.chat(
        model=MODEL,
        messages=[{
            'role': 'user',
            'content': "Analyze this image. Reply with JSON: a one-sentence description, a primary category, at most 3 short tags, and confidence (0.0-1.0) in the classification.",
            'images': [encode_image(img_path)]
        }],
        format=ImageAnalysis.model_json_schema(),
        keep_alive="10m"  # keep the model loaded between batch calls
    )
    return ImageAnalysis.model_validate_json(response['message']['content'])

def process_batch(limit=50):
    conn = init_db()
    c = conn.cursor()
    c.execute("SELECT id, path FROM images WHERE description IS NULL LIMIT ?", (limit,))
    rows = c.fetchall()
    
    for img_id, path in rows:
        try:
            print(f"Analyzing {path}...")
            analysis = analyze_image(path)
            c.execute("""UPDATE images SET description=?, category=?, tags=?, confidence=? WHERE id=?""",
                      (analysis.description, analysis.category, json.dumps(analysis.tags), analysis.confidence, img_id))
            conn.commit()
        except Exception as e:
            print(f"Failed on {path}: {e}")
            
    conn.close()
    print(f"Batch complete. Processed {len(rows)} images.")