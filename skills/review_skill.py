import json
import os
import subprocess
from groq import Groq


def _get_video_duration(video_path: str) -> float:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        video_path,
    ]
    return float(subprocess.check_output(cmd, text=True).strip())


def review_video(video_path: str, script_data: dict):
    if not os.path.exists(video_path) or os.path.getsize(video_path) < 50_000:
        return False, "File video kosong atau ukurannya terlalu kecil."

    try:
        dur = _get_video_duration(video_path)
    except Exception as e:
        return False, f"Gagal membaca durasi video: {e}"

    if dur < 10 or dur > 120:
        return False, f"Durasi video ({dur:.1f}s) di luar batas ideal Shorts (10-120s)."

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        return True, "Lolos cek teknis (GROQ_API_KEY tidak tersedia untuk review teks)."

    client = Groq(api_key=api_key)
    prompt = f"""
    Nilai apakah rencana video YouTube Shorts ini layak diunggah.
    Standar:
    - Judul jelas dan tidak clickbait menyesatkan.
    - Narasi berbahasa Indonesia yang wajar, informatif, dan bebas karakter aneh.
    - Durasi hasil render: {dur:.1f} detik.

    Data:
    {json.dumps(script_data, ensure_ascii=False)}

    Balas HANYA JSON:
    {{"approved": true/false, "reason": "alasan singkat dalam bahasa Indonesia"}}
    """

    try:
        res = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            response_format={"type": "json_object"},
        )
        verdict = json.loads(res.choices[0].message.content)
        return bool(verdict.get("approved", True)), verdict.get("reason", "OK")
    except Exception as e:
        return True, f"Lolos cek teknis (review LLM dilewati karena: {e})"
