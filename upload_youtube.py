import json
import os
import sys
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def get_youtube_service():
  token_json_str = os.environ.get("YOUTUBE_TOKEN_JSON")
  if not token_json_str:
    raise RuntimeError(
        "Environment variable YOUTUBE_TOKEN_JSON belum diatur atau kosong."
    )

  token_data = json.loads(token_json_str)
  creds = Credentials.from_authorized_user_info(token_data, SCOPES)

  if creds.expired and creds.refresh_token:
    creds.refresh(Request())

  return build("youtube", "v3", credentials=creds)


def upload_video(
    file_path: str,
    title: str,
    description: str = "",
    tags: list[str] | None = None,
    category_id: str = "22",
    privacy_status: str = "private",
):
  if not os.path.exists(file_path):
    raise FileNotFoundError(f"File video tidak ditemukan: {file_path}")

  youtube = get_youtube_service()

  body = {
      "snippet": {
          "title": title[:100],
          "description": description,
          "tags": tags or [],
          "categoryId": category_id,
      },
      "status": {
          "privacyStatus": privacy_status,
          "selfDeclaredMadeForKids": False,
      },
  }

  media = MediaFileUpload(file_path, chunksize=-1, resumable=True)
  request = youtube.videos().insert(
      part="snippet,status",
      body=body,
      media_body=media,
  )

  response = None
  while response is None:
    _, response = request.next_chunk()
    if response is not None:
      video_id = response.get("id")
      print(f"Upload berhasil! Video ID: {video_id}")
      print(f"Link: https://youtu.be/{video_id}")
      return video_id


if __name__ == "__main__":
  video_file = os.environ.get("VIDEO_PATH", "video.mp4")
  video_title = os.environ.get(
      "VIDEO_TITLE", "Video Baru - Serius Tanya.id"
  )
  video_desc = os.environ.get(
      "VIDEO_DESC", "Uploaded otomatis via GitHub Actions (@seriustanyanih)"
  )
  video_tags_raw = os.environ.get("VIDEO_TAGS", "seriustanya,edukasi,tanyajawab")
  video_tags = [t.strip() for t in video_tags_raw.split(",") if t.strip()]
  privacy = os.environ.get("VIDEO_PRIVACY", "private")

  try:
    upload_video(
        file_path=video_file,
        title=video_title,
        description=video_desc,
        tags=video_tags,
        privacy_status=privacy,
    )
  except Exception as e:
    print(f"Gagal mengupload video: {e}", file=sys.stderr)
    sys.exit(1)
