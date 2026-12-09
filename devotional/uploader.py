import os
from googleapiclient.http import MediaFileUpload
from talebot.uploader import _client   # same OAuth secrets as the Shorts workflow


def upload(video, thumb, title, description, tags):
    yt = _client()
    body = {"snippet": {"title": title[:100], "description": description[:4900], "tags": tags[:30],
                        "categoryId": os.environ.get("YT_CATEGORY", "24"),
                        "defaultLanguage": "en", "defaultAudioLanguage": "en"},
            "status": {"privacyStatus": os.environ.get("YT_PRIVACY", "public"), "selfDeclaredMadeForKids": False}}
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(video, chunksize=8 * 1024 * 1024, resumable=True))
    resp = None
    while resp is None:
        st, resp = req.next_chunk()
        if st:
            print(f"[upload] {int(st.progress() * 100)}%")
    vid = resp["id"]
    print("Uploaded: https://youtu.be/" + vid)
    try:
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(thumb, mimetype="image/jpeg")).execute()
        print("Thumbnail set")
    except Exception as e:
        print("Thumbnail not set:", e)
    return vid
