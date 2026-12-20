"""
AI-assisted image matching.
First use TensorFlow MobileNetV2 pretrained on ImageNet to produce image embeddings.
If TensorFlow is not installed or model weights cannot be downloaded, use a transparent
fallback based on category + text similarity so the rest of the project still runs.
"""
import os
import re
import numpy as np

try:
    import tensorflow as tf
    from tensorflow.keras.applications.mobilenet_v2 import MobileNetV2, preprocess_input
    from tensorflow.keras.preprocessing import image as keras_image
    from sklearn.metrics.pairwise import cosine_similarity
    _model = None
    AI_AVAILABLE = True
except Exception:
    tf = None
    _model = None
    AI_AVAILABLE = False

def _get_model():
    global _model
    if _model is None and AI_AVAILABLE:
        _model = MobileNetV2(weights="imagenet", include_top=False, pooling="avg")
    return _model

def image_embedding(path):
    if not AI_AVAILABLE or not path or not os.path.exists(path):
        return None
    try:
        model = _get_model()
        img = keras_image.load_img(path, target_size=(224, 224))
        arr = keras_image.img_to_array(img)
        arr = np.expand_dims(arr, axis=0)
        arr = preprocess_input(arr)
        return model.predict(arr, verbose=0)[0]
    except Exception:
        return None

def text_similarity(text_a, text_b):
    def tokens(s):
        return set(re.findall(r"[a-z0-9]+", (s or "").lower()))
    a, b = tokens(text_a), tokens(text_b)
    if not a or not b:
        return 0.0
    return len(a & b) / max(1, len(a | b))

def find_matches(path_a, path_b, category_a, category_b, description_a, description_b):
    """Return a 0..1 similarity score and human-readable explanation."""
    reasons = []
    category_score = 1.0 if (category_a or "").lower() == (category_b or "").lower() else 0.0
    if category_score:
        reasons.append("same category")
    text_score = text_similarity(description_a, description_b)
    if text_score > 0:
        reasons.append("similar description words")
    image_score = None
    emb_a, emb_b = image_embedding(path_a), image_embedding(path_b)
    if emb_a is not None and emb_b is not None:
        denom = (np.linalg.norm(emb_a) * np.linalg.norm(emb_b)) or 1.0
        image_score = float(np.dot(emb_a, emb_b) / denom)
        image_score = max(0.0, min(1.0, image_score))
        reasons.append("AI image similarity")
        score = 0.65 * image_score + 0.20 * category_score + 0.15 * text_score
    else:
        # Fallback keeps local demo functional if TensorFlow/model weights aren't available.
        score = 0.55 * category_score + 0.45 * text_score
        reasons.append("category and text similarity (AI image model unavailable)")
    return round(float(score), 3), ", ".join(reasons) or "limited matching information"
