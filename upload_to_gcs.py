#!/usr/bin/env python3
"""
Upload a local file to Google Cloud Storage (public bucket).

This utility handles the upload correctly for buckets that use
Uniform Bucket-Level Access (no per-object ACL calls).

Usage:
    python3 upload_to_gcs.py --source local_file.mp4 --destination videos/my_video.mp4
    python3 upload_to_gcs.py --source output.mp4 --destination videos/output.mp4 --bucket my-other-bucket
"""

import argparse
import os
import sys

def main():
    parser = argparse.ArgumentParser(description="Upload a file to GCS")
    parser.add_argument("--source", required=True, help="Path to the local file to upload")
    parser.add_argument("--destination", required=True, help="Destination blob path in the bucket (e.g., videos/my_video.mp4)")
    parser.add_argument("--bucket", default="ckbrox-open-public", help="GCS bucket name (default: ckbrox-open-public)")
    parser.add_argument("--content-type", default=None, help="MIME content type (auto-detected if not provided)")
    args = parser.parse_args()

    if not os.path.exists(args.source):
        print(f"Error: Source file not found: {args.source}")
        sys.exit(1)

    file_size = os.path.getsize(args.source)
    if file_size == 0:
        print(f"Error: Source file is empty: {args.source}")
        sys.exit(1)

    # Auto-detect content type from extension if not provided
    content_type = args.content_type
    if not content_type:
        ext = os.path.splitext(args.source)[1].lower()
        content_types = {
            ".mp4": "video/mp4",
            ".webm": "video/webm",
            ".mov": "video/quicktime",
            ".mp3": "audio/mpeg",
            ".wav": "audio/wav",
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".gif": "image/gif",
            ".webp": "image/webp",
            ".json": "application/json",
            ".html": "text/html",
            ".css": "text/css",
            ".js": "application/javascript",
            ".pdf": "application/pdf",
        }
        content_type = content_types.get(ext, "application/octet-stream")

    try:
        from google.cloud import storage
    except ImportError:
        print("Error: google-cloud-storage is not installed. Run: pip install google-cloud-storage")
        sys.exit(1)

    try:
        client = storage.Client()
        bucket = client.bucket(args.bucket)
        blob = bucket.blob(args.destination)

        print(f"Uploading {args.source} ({file_size / (1024*1024):.1f} MB) to gs://{args.bucket}/{args.destination}...")
        blob.upload_from_filename(args.source, content_type=content_type)

        public_url = f"https://storage.googleapis.com/{args.bucket}/{args.destination}"
        print(f"Upload complete!")
        print(f"Public URL: {public_url}")

    except Exception as e:
        print(f"Error: Upload failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
