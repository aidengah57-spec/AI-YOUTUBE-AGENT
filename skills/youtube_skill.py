import os
import tempfile
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def upload_to_youtube(video_file: str, title: str, description: str, tags: list, privacy: str = "unlisted"):
    token_json = os.environ.get("YOUTUBE_TOKEN_JSON", "").strip()
    if not token_json:
        print("YOUTUBE_TOKEN_JSON belum diisi. Melewati tahap upload YouTube (video tersimpan lokal di runner).")
        return None

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        tf.write(token_json)
        token_path = tf.name

    try:
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)
        youtube = build("youtube", "v3", credentials=creds)

        body = {
            "snippet": {
                "title": title[:100],
                "description": description,
                "tags": tags if isinstance(tags, list) else [],
                "categoryId": "27",
            },
            "status": {
                "privacyStatus": privacy,
                "selfDeclaredMadeForKids": False,
            },
        }

        media = MediaFileUpload(video_file, chunksize=-1, resumable=True, mimetype="video/mp4")
        request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

        response = None
        while response is None:
            _, response = request.next_chunk()

        video_id = response.get("id")
        print(f"Berhasil diupload ke YouTube! Video ID: {video_id} (status: {privacy})")
        return video_id
    finally:
        if os.path.exists(token_path):
            os.remove(token_path)
