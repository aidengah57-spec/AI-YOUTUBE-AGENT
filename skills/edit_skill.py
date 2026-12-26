import glob
import json
import os
import re
import subprocess


def get_audio_duration(audio_path: str) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        audio_path,
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return float(out)


def _find_narration_from_json() -> str:
    keys = ("narration_text", "narration", "script", "text", "voiceover")
    json_files = sorted(
        glob.glob("*.json"),
        key=lambda p: os.path.getmtime(p),
        reverse=True,
    )
    for path in json_files:
        base = os.path.basename(path).lower()
        if base in {"token.json", "client_secret.json"}:
            continue
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                for k in keys:
                    val = data.get(k)
                    if isinstance(val, str) and val.strip():
                        return val.strip()
        except Exception:
            continue
    return ""


def _format_srt_time(seconds: float) -> str:
    ms = max(0, int(round(seconds * 1000)))
    hours = ms // 3_600_000
    ms %= 3_600_000
    minutes = ms // 60_000
    ms %= 60_000
    secs = ms // 1000
    millis = ms % 1000
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def _split_subtitle_chunks(text: str, max_chars: int = 42) -> list[str]:
    clean = re.sub(r"\s+", " ", (text or "")).strip()
    if not clean:
        return []

    raw_parts = re.split(r"(?<=[.!?])\s+|,\s+", clean)
    chunks: list[str] = []

    for part in raw_parts:
        part = part.strip()
        if not part:
            continue
        if len(part) <= max_chars:
            chunks.append(part)
            continue

        words = part.split()
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if len(candidate) <= max_chars:
                current = candidate
            else:
                if current:
                    chunks.append(current)
                current = word
        if current:
            chunks.append(current)

    return chunks


def generate_srt(
    text: str, duration: float, srt_path: str = "subtitle.srt"
) -> str | None:
    chunks = _split_subtitle_chunks(text)
    if not chunks:
        return None

    total_chars = sum(len(c) for c in chunks) or 1
    current_time = 0.0
    lines: list[str] = []

    for idx, chunk in enumerate(chunks, start=1):
        ratio = len(chunk) / total_chars
        chunk_dur = max(0.8, duration * ratio)
        start_t = min(current_time, max(0.0, duration - 0.5))
        end_t = (
            duration if idx == len(chunks) else min(duration, start_t + chunk_dur)
        )
        if end_t <= start_t:
            end_t = min(duration, start_t + 0.8)

        lines.append(str(idx))
        lines.append(
            f"{_format_srt_time(start_t)} --> {_format_srt_time(end_t)}"
        )
        lines.append(chunk)
        lines.append("")
        current_time = end_t

    with open(srt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    return srt_path


def _escape_subtitles_path(path: str) -> str:
    escaped = path.replace("\\", "/")
    escaped = escaped.replace(":", "\\:")
    escaped = escaped.replace("'", "\\'")
    return escaped


def render_video(
    bg_video: str,
    voice_mp3: str,
    output_mp4: str = "output.mp4",
    subtitle_text: str = "",
) -> str:
    if not os.path.exists(bg_video):
        raise FileNotFoundError(f"Video latar tidak ditemukan: {bg_video}")
    if not os.path.exists(voice_mp3):
        raise FileNotFoundError(f"Audio narasi tidak ditemukan: {voice_mp3}")

    dur = max(5.0, get_audio_duration(voice_mp3))

    vf_filter = (
        "scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,fps=30,format=yuv420p"
    )

    text_to_use = subtitle_text.strip() or _find_narration_from_json()
    srt_file = generate_srt(text_to_use, dur, "subtitle.srt")
    if srt_file and os.path.exists(srt_file):
        sub_path = _escape_subtitles_path(os.path.abspath(srt_file))
        style = (
            "FontName=Arial,FontSize=18,PrimaryColour=&H00FFFFFF,"
            "OutlineColour=&H00000000,BackColour=&H80000000,"
            "BorderStyle=3,Outline=2,Shadow=0,Alignment=2,MarginV=140"
        )
        vf_filter = f"{vf_filter},subtitles='{sub_path}':force_style='{style}'"

    cmd = [
        "ffmpeg",
        "-y",
        "-stream_loop",
        "-1",
        "-i",
        bg_video,
        "-i",
        voice_mp3,
        "-vf",
        vf_filter,
        "-t",
        f"{dur:.2f}",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "23",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-shortest",
        output_mp4,
    ]

    subprocess.run(
        cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    if not os.path.exists(output_mp4) or os.path.getsize(output_mp4) == 0:
        raise RuntimeError("Gagal merender output.mp4")

    return output_mp4
