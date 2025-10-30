from flask import Flask, request, jsonify, render_template
from diffusers import DiffusionPipeline
import torch
import uuid
import os
import json

app = Flask(__name__)

# 📁 Шлях до файлу з історією
HISTORY_FILE = "history.json"

# 📥 Завантаження історії
def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r") as f:
            return json.load(f)
    return []

# 💾 Збереження історії
def save_history(history):
    with open(HISTORY_FILE, "w") as f:
        json.dump(history, f)

# Ініціалізація
history = load_history()

# 🧠 Завантаження SDXL-Turbo
print("🧠 Завантаження моделі SDXL-Turbo...")
pipe = DiffusionPipeline.from_pretrained(
    "stabilityai/sdxl-turbo",
    torch_dtype=torch.float32,
    variant="fp16"
)
pipe.to("cpu")  # або "cuda" для GPU

def enhance_generation_params(steps, scale, sharpness, realism):
    """Покращує параметри генерації на основі налаштувань чіткості та реалістичності"""
    
    # Налаштування для чіткості
    sharpness_adjustments = {
        'low': {'steps_mod': 0, 'scale_mod': 0},
        'medium': {'steps_mod': 1, 'scale_mod': 0.1},
        'high': {'steps_mod': 2, 'scale_mod': 0.2},
        'ultra': {'steps_mod': 3, 'scale_mod': 0.3}
    }
    
    # Налаштування для реалістичності  
    realism_adjustments = {
        'artistic': {'steps_mod': 0, 'scale_mod': -0.2},
        'semi-realistic': {'steps_mod': 0, 'scale_mod': 0},
        'realistic': {'steps_mod': 1, 'scale_mod': 0.1},
        'photorealistic': {'steps_mod': 2, 'scale_mod': 0.2},
        'hyperrealistic': {'steps_mod': 3, 'scale_mod': 0.3}
    }
    
    # Застосовуємо модифікації
    sharp_adj = sharpness_adjustments.get(sharpness, sharpness_adjustments['medium'])
    real_adj = realism_adjustments.get(realism, realism_adjustments['realistic'])
    
    # Обчислюємо нові параметри
    enhanced_steps = min(10, max(1, steps + sharp_adj['steps_mod'] + real_adj['steps_mod']))
    enhanced_scale = min(2.0, max(0.5, scale + sharp_adj['scale_mod'] + real_adj['scale_mod']))
    
    return enhanced_steps, enhanced_scale

def get_negative_prompt(realism):
    """Генерує негативний промпт для покращення якості"""
    base_negative = "blurry, low quality, distorted, deformed, disfigured, bad anatomy, bad proportions"
    
    realism_negatives = {
        'artistic': base_negative + ", overly realistic, photographic",
        'semi-realistic': base_negative + ", extreme stylization",
        'realistic': base_negative + ", cartoon, anime, painting",
        'photorealistic': base_negative + ", painting, drawing, cartoon, anime, artistic, stylized",
        'hyperrealistic': base_negative + ", painting, drawing, cartoon, anime, artistic, stylized, unrealistic, fake"
    }
    
    return realism_negatives.get(realism, base_negative)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/generate", methods=["POST"])
def generate():
    data = request.json
    prompt = data.get("prompt", "a photo of a girl in the forest")[:1000]
    steps = int(data.get("steps", 4))
    scale = float(data.get("scale", 1.0))
    width = int(data.get("width", 512))
    height = int(data.get("height", 512))
    sharpness = data.get("sharpness", "medium")
    realism = data.get("realism", "realistic")
    
    # Покращуємо параметри генерації
    enhanced_steps, enhanced_scale = enhance_generation_params(steps, scale, sharpness, realism)
    negative_prompt = get_negative_prompt(realism)
    
    print(f"⚡ Prompt: {prompt}")
    print(f"📊 Original params: steps={steps}, scale={scale}")
    print(f"🔧 Enhanced params: steps={enhanced_steps}, scale={enhanced_scale}")
    print(f"🎨 Sharpness: {sharpness}, Realism: {realism}")
    print(f"❌ Negative prompt: {negative_prompt}")
    
    try:
        # Генеруємо зображення з покращеними параметрами
        if hasattr(pipe, 'negative_prompt'):  # Перевіряємо чи підтримується negative prompt
            image = pipe(
                prompt=prompt,
                negative_prompt=negative_prompt,
                num_inference_steps=enhanced_steps,
                guidance_scale=enhanced_scale,
                width=width,
                height=height
            ).images[0]
        else:
            # Fallback для моделей що не підтримують negative prompt
            image = pipe(
                prompt=prompt,
                num_inference_steps=enhanced_steps,
                guidance_scale=enhanced_scale,
                width=width,
                height=height
            ).images[0]
        
        # 📂 Переконайся, що директорія static існує
        if not os.path.exists("static"):
            os.makedirs("static")
            
        # Створюємо більш описове ім'я файлу
        quality_suffix = f"{sharpness}_{realism}"
        filename = f"static/{uuid.uuid4().hex}_{quality_suffix}.png"
        
        # Зберігаємо з високою якістю
        image.save(filename, format='PNG', optimize=True, quality=95)
        
        # Оновлюємо історію
        history.insert(0, filename)
        if len(history) > 20:
            old = history.pop()
            if os.path.exists(old):
                os.remove(old)
        save_history(history)
        
        return jsonify({
            "image_url": filename,
            "enhanced_params": {
                "steps": enhanced_steps,
                "scale": enhanced_scale,
                "sharpness": sharpness,
                "realism": realism
            }
        })
        
    except Exception as e:
        print("❌ Помилка:", e)
        return jsonify({"error": str(e)}), 500

@app.route("/history")
def get_history():
    return jsonify(history)

@app.route("/clear-history", methods=["POST"])
def clear_history():
    try:
        for file in history:
            if os.path.exists(file):
                os.remove(file)
        history.clear()
        save_history(history)
        return '', 204
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/delete-image", methods=["POST"])
def delete_image():
    data = request.json
    image_path = data.get("path")
    try:
        if image_path in history:
            history.remove(image_path)
        if os.path.exists(image_path):
            os.remove(image_path)
        save_history(history)
        return '', 204
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    print("🚀 Сервер з покращеною якістю зображень запущено!")
    print("🔍 Доступні рівні чіткості: low, medium, high, ultra")
    print("📸 Доступні рівні реалістичності: artistic, semi-realistic, realistic, photorealistic, hyperrealistic")
    app.run(debug=True)