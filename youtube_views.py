"""
YouTube channel video views grouped by content type (Short / Long).

Short  : duration <= 60 seconds  (YouTube Shorts)
Long   : duration >  60 seconds  (regular videos)

Requirements
------------
Set the following environment variables (or put them in a .env file):
  YOUTUBE_API_KEY  – YouTube Data API v3 key
  CHANNEL_ID       – Your YouTube channel ID  (e.g. UCxxxxxxxxxxxxxxxxxxxxxx)
                     Leave blank to auto-detect from the API key owner's channel.
"""

import csv
import os
from datetime import datetime
import isodate
from dotenv import load_dotenv
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

load_dotenv()

API_KEY    = os.environ["YOUTUBE_API_KEY"]
CHANNEL_ID = os.environ.get("CHANNEL_ID", "")   # optional; auto-detected if empty

SHORTS_MAX_SECONDS = 60   # videos <= this duration are classified as Shorts


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def get_youtube_client():
    return build("youtube", "v3", developerKey=API_KEY)


def resolve_channel_id(youtube) -> str:
    """Return CHANNEL_ID from env, or look it up from the channel name."""
    if CHANNEL_ID:
        return CHANNEL_ID
    resp = youtube.channels().list(part="id", mine=True).execute()
    items = resp.get("items", [])
    if not items:
        raise ValueError(
            "Could not auto-detect channel. "
            "Set CHANNEL_ID in your .env file."
        )
    return items[0]["id"]


def get_uploads_playlist_id(youtube, channel_id: str) -> str:
    resp = youtube.channels().list(
        part="contentDetails",
        id=channel_id,
    ).execute()
    return (
        resp["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    )


def get_all_video_ids(youtube, playlist_id: str) -> list[str]:
    """Paginate through the uploads playlist and collect every video ID."""
    video_ids = []
    next_page_token = None

    while True:
        resp = youtube.playlistItems().list(
            part="contentDetails",
            playlistId=playlist_id,
            maxResults=50,
            pageToken=next_page_token,
        ).execute()

        for item in resp["items"]:
            video_ids.append(item["contentDetails"]["videoId"])

        next_page_token = resp.get("nextPageToken")
        if not next_page_token:
            break

    return video_ids


def get_video_details(youtube, video_ids: list[str]) -> list[dict]:
    """Fetch statistics + contentDetails for up to 50 IDs at a time."""
    details = []

    for i in range(0, len(video_ids), 50):
        chunk = video_ids[i : i + 50]
        resp = youtube.videos().list(
            part="snippet,statistics,contentDetails",
            id=",".join(chunk),
        ).execute()
        details.extend(resp.get("items", []))

    return details


def classify(duration_iso: str) -> str:
    """Return 'short' or 'long' based on ISO 8601 duration."""
    seconds = int(isodate.parse_duration(duration_iso).total_seconds())
    return "short" if seconds <= SHORTS_MAX_SECONDS else "long"


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    youtube = get_youtube_client()

    channel_id = resolve_channel_id(youtube)
    print(f"Channel ID  : {channel_id}")

    playlist_id = get_uploads_playlist_id(youtube, channel_id)
    print(f"Playlist ID : {playlist_id}")

    print("Fetching video IDs …")
    video_ids = get_all_video_ids(youtube, playlist_id)
    print(f"Total videos: {len(video_ids)}")

    print("Fetching video details …")
    videos = get_video_details(youtube, video_ids)

    # Aggregate
    results = {"short": {"count": 0, "total_views": 0, "videos": []},
               "long":  {"count": 0, "total_views": 0, "videos": []}}

    for v in videos:
        duration_iso = v["contentDetails"]["duration"]
        content_type = classify(duration_iso)
        view_count   = int(v["statistics"].get("viewCount", 0))
        title        = v["snippet"]["title"]
        video_id     = v["id"]

        bucket = results[content_type]
        bucket["count"]       += 1
        bucket["total_views"] += view_count
        bucket["videos"].append({
            "id":         video_id,
            "title":      title,
            "duration":   duration_iso,
            "views":      view_count,
        })

    # -----------------------------------------------------------------------
    # Display
    # -----------------------------------------------------------------------

    print("\n" + "=" * 60)
    print(" YouTube Views by Content Type")
    print("=" * 60)

    for ctype in ("short", "long"):
        label   = "Shorts (≤60s)" if ctype == "short" else "Long videos (>60s)"
        bucket  = results[ctype]
        count   = bucket["count"]
        total   = bucket["total_views"]
        average = total // count if count else 0

        print(f"\n[{label}]")
        print(f"  Number of videos : {count:,}")
        print(f"  Total views      : {total:,}")
        print(f"  Average views    : {average:,}")
        print(f"  {'Title':<55} {'Views':>12}  Duration")
        print(f"  {'-'*55} {'-'*12}  {'-'*10}")

        sorted_videos = sorted(bucket["videos"], key=lambda x: x["views"], reverse=True)
        for v in sorted_videos:
            truncated = v["title"][:54]
            print(f"  {truncated:<55} {v['views']:>12,}  {v['duration']}")

    print("\n" + "=" * 60)
    grand_total = sum(r["total_views"] for r in results.values())
    print(f" Grand total views : {grand_total:,}")
    print("=" * 60)

    # -----------------------------------------------------------------------
    # CSV export
    # -----------------------------------------------------------------------
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = f"youtube_views_{timestamp}.csv"

    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["type", "title", "video_id", "views", "duration_iso"])
        for ctype in ("short", "long"):
            for v in sorted(results[ctype]["videos"], key=lambda x: x["views"], reverse=True):
                seconds = int(isodate.parse_duration(v["duration"]).total_seconds())
                writer.writerow([ctype, v["title"], v["id"], v["views"], seconds])

    print(f"\nCSV saved: {csv_path}")


if __name__ == "__main__":
    try:
        main()
    except HttpError as err:
        status = getattr(getattr(err, "resp", None), "status", "unknown")
        print(f"API request failed (HTTP {status}).")
        print("Check that YouTube Data API v3 is enabled and the API key is valid.")
    except KeyError as err:
        print(f"Missing required environment variable: {err}")
        print("Set YOUTUBE_API_KEY (and optionally CHANNEL_ID) in .env")
