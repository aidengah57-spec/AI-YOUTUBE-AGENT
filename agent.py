from skills.script_skill import generate_script
from skills.asset_skill import generate_voice, download_pexels_video
from skills.edit_skill import render_video
from skills.review_skill import review_video
from skills.youtube_skill import upload_to_youtube

MAX_RETRY = 2


def main():
    print("1. Agent membuat skrip...")
    data = generate_script()
    print(f"Judul: {data['title']}")

    for attempt in range(1, MAX_RETRY + 1):
        print(f"\n--- Percobaan ke-{attempt} ---")

        print("2. Agent membuat suara narasi & video latar...")
        audio_path = generate_voice(data["narration_text"], "voice.mp3")
        video_path = download_pexels_video(data["search_keyword"], "bg.mp4")

        print("3. Agent merender video 9:16...")
        final_video = render_video(video_path, audio_path, "output.mp4")

        print("4. Agent menilai hasil video...")
        is_approved, feedback = review_video(final_video, data)
        print(f"Hasil review: {is_approved} | Catatan: {feedback}")

        if is_approved:
            print("5. Agent mengunggah ke YouTube...")
            upload_to_youtube(
                video_file=final_video,
                title=data["title"],
                description=data["description"],
                tags=data["tags"],
                privacy="unlisted",
            )
            print("Proses selesai!")
            return

        print("Belum lolos standar, agent mencoba ulang...")

    print("Gagal memenuhi standar setelah batas percobaan.")


if __name__ == "__main__":
    main()
