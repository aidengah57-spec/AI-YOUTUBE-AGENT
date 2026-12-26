import json
import os
from groq import Groq


def _pick_model(client: Groq) -> str:
    preferred = [
        "llama-3.3-70b-versatile",
        "llama-3.1-8b-instant",
        "llama3-70b-8192",
        "llama3-8b-8192",
        "gemma2-9b-it",
    ]
    try:
        models = client.models.list()
        available_ids = {m.id for m in getattr(models, "data", []) if getattr(m, "id", None)}
        for name in preferred:
            if name in available_ids:
                return name
        if available_ids:
            return sorted(available_ids)[0]
    except Exception:
        pass
    return "llama-3.1-8b-instant"


def generate_script():
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY belum diatur di environment.")

    client = Groq(api_key=api_key)
    model_name = _pick_model(client)
    print(f"Memakai model Groq: {model_name}")

    prompt = """
    Buatkan ide dan narasi untuk 1 video YouTube Shorts (durasi sekitar 35-45 detik, bahasa Indonesia).
    Topik bebas yang menarik (fakta sains, teknologi, psikologi, atau sejarah singkat).
    Narasi harus sekitar 85-110 kata, mengalir, jelas, dan siap dibacakan text-to-speech tanpa tanda baca aneh.

    Balas HANYA dalam format JSON valid dengan kunci persis seperti ini:
    {
      "title": "Judul singkat menarik + #shorts",
      "description": "Deskripsi singkat 2-3 kalimat.",
      "tags": ["shorts", "fakta", "edukasi"],
      "narration_text": "Teks narasi lengkap di sini.",
      "search_keyword": "2-3 english keywords for pexels video background"
    }
    """

    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "system", "content": "Kamu adalah kreator konten YouTube Shorts yang ringkas dan akurat."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.8,
        response_format={"type": "json_object"},
    )

    content = response.choices[0].message.content
    data = json.loads(content)

    data.setdefault("title", "Fakta Menarik Hari Ini #shorts")
    data.setdefault("description", "Video fakta singkat otomatis.")
    data.setdefault("tags", ["shorts", "fakta"])
    data.setdefault("narration_text", "Tahukah kamu bahwa ruang hampa di luar angkasa tidak sepenuhnya kosong? Ada partikel gas dan debu kosmik yang tersebar tipis.")
    data.setdefault("search_keyword", "space stars")
    return data

