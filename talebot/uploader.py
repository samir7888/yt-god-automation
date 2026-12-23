import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload


def _creds():
    return Credentials(None, refresh_token=os.environ["REFRESH_TOKEN"],
                       token_uri="https://oauth2.googleapis.com/token",
                       client_id=os.environ["CLIENT_ID"], client_secret=os.environ["CLIENT_SECRET"],
                       scopes=["https://www.googleapis.com/auth/youtube.upload"])


def _client():
    return build("youtube", "v3", credentials=_creds())


def preflight():
    """Refresh the OAuth token right now. A dead token used to be discovered only after the whole video was rendered."""
    from google.auth.transport.requests import Request
    from google.auth.exceptions import RefreshError
    try:
        _creds().refresh(Request())
        print("[auth]    YouTube token OK")
    except RefreshError as e:
        print("\n" + "=" * 78)
        print("YOUTUBE LOGIN FAILED:", e)
        print("The REFRESH_TOKEN secret is expired or revoked (no video can be uploaded until it is replaced).")
        print("If it died exactly 7 days after you created it, your Google OAuth app is in 'Testing' mode:")
        print("  1. console.cloud.google.com > APIs & Services > OAuth consent screen > PUBLISH APP (In production)")
        print("  2. generate a NEW refresh token (the old one stays dead) and update the REFRESH_TOKEN secret.")
        print("=" * 78 + "\n")
        raise SystemExit(1)


def upload(video, thumb, title, description, tags, lang="hi", category=None):
    yt = _client()
    body = {"snippet": {"title": title[:100], "description": description[:4900], "tags": tags,
                        "categoryId": os.environ.get("YT_CATEGORY", "24"),
                        "defaultLanguage": lang, "defaultAudioLanguage": lang},
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}}
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(video, chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    print("Uploaded: https://youtube.com/shorts/" + vid)
    try:  # custom thumbnails need a phone-verified channel
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(thumb, mimetype="image/jpeg")).execute()
        print("Thumbnail set")
    except Exception as e:
        print("Thumbnail not set:", e)
    return vid
