import requests
import json

try:
    response = requests.get('http://localhost:11434/api/tags', timeout=3)
    data = response.json()
    
    models = data.get('models', [])
    print(f"\n✅ Ollama hat {len(models)} Modelle:\n")
    
    for i, model in enumerate(models, 1):
        print(f"{i}. {model['name']}")
        if 'size' in model:
            size_gb = model['size'] / (1024**3)
            print(f"   Größe: {size_gb:.1f} GB")
    
    print(f"\n💡 Total: {len(models)} Modelle gefunden!")
    
except Exception as e:
    print(f"❌ Fehler: {e}")
