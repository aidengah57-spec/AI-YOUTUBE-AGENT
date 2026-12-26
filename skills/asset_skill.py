import asyncio
import os
import subprocess
import edge_tts
import requests


async def _make_voice(text: str, output_mp3: str, voice: str = "id-ID-ArdiNeural"):
    communicate = edge_tts.Communicate(text=text, voice=voice)
    await communicate.save(output_mp3)


def generate_voice(text: str, output_mp3: str = "voice.mp3") -> str:
    asyncio.run(_make_voice(text, output_mp3))
    if not os.path.exists(output_mp3) or os.path.getsize(output_mp3) == 0:
        raise RuntimeError("Gagal membuat file suara voice.mp3")
    return output_mp3


def download_pexels_video(keyword: str, output_mp4: str = "bg.mp4", duration_sec: int = 45) -> str:
    api_key = os.environ.get("PEXELS_API_KEY", "").strip()

    if api_key:
        try:
            resp = requests.get(
                "https://api.pexels.com/videos/search",
                headers={"Authorization": api_key},
                params={"query": keyword, "per_page": 5, "orientation": "portrait"},
                timeout=20,
            )
            resp.raise_for_status()
            videos = resp.json().get("videos", [])
            for vid in videos:
                for vf in vid.get("video_files", []):
                    if vf.get("file_type") == "video/mp4" and vf.get("link"):
                        dl = requests.get(vf["link"], timeout=60)
                        dl.raise_for_status()
                        with open(output_mp4, "wb") as f:
                            f.write(dl.content)
                        return output_mp4
        except Exception as e:
            print(f"Peringatan Pexels ({e}), memakai background cadangan FFmpeg.")

    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", f"color=c=#0f172a:s=1080x1920:d={duration_sec}:r=30",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        output_mp4,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return output_mp4
