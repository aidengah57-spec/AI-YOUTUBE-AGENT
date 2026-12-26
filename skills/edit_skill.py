import os
import subprocess


def get_audio_duration(audio_path: str) -> float:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        audio_path,
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return float(out)


def render_video(bg_video: str, voice_mp3: str, output_mp4: str = "output.mp4") -> str:
    if not os.path.exists(bg_video):
        raise FileNotFoundError(f"Video latar tidak ditemukan: {bg_video}")
    if not os.path.exists(voice_mp3):
        raise FileNotFoundError(f"Audio narasi tidak ditemukan: {voice_mp3}")

    dur = max(5.0, get_audio_duration(voice_mp3))

    vf_filter = (
        "scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,fps=30,format=yuv420p"
    )

    cmd = [
        "ffmpeg", "-y",
        "-stream_loop", "-1", "-i", bg_video,
        "-i", voice_mp3,
        "-vf", vf_filter,
        "-t", f"{dur:.2f}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest",
        output_mp4,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    if not os.path.exists(output_mp4) or os.path.getsize(output_mp4) == 0:
        raise RuntimeError("Gagal merender output.mp4")
    return output_mp4
