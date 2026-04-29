# HTML Video MCP Server

This repository implements an MCP (Model Context Protocol) server that exposes the ability to generate high-fidelity videos from HTML, CSS, and JavaScript.

## Features
- **Tool: `generate_video_from_html`**: Takes HTML content and renders it to MP4 or GIF.
- **Fake OAuth**: Implements `/authorize` and `/token` endpoints for integration with systems requiring OAuth2.
- **GCS Upload**: Automatically uploads generated videos to Google Cloud Storage.

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

2. Set up Google Cloud credentials for GCS upload.

3. Run the server:
   ```bash
   python main.py
   ```

## Integration with Gemini Enterprise
- **Authorize URL**: `http://<your-domain>/authorize`
- **Token URL**: `http://<your-domain>/token`
- **MCP Endpoint**: `http://<your-domain>/mcp`
- **MCP Call Endpoint**: `http://<your-domain>/mcp/call`

## Environment Variables
- `GOOGLE_APPLICATION_CREDENTIALS`: Path to your GCP service account key.
- `GCS_BUCKET`: (Optional) The bucket to upload videos to (default: `ckbrox-open-public`).
