import asyncio
import os
import uuid
import subprocess
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, Depends, HTTPException, Request, Form
from fastapi.responses import RedirectResponse, JSONResponse
from pydantic import BaseModel

app = FastAPI(title="HTML Video MCP Server")

# --- Fake OAuth Implementation ---

@app.get("/authorize")
async def authorize(
    client_id: str,
    redirect_uri: str,
    response_type: str,
    state: Optional[str] = None,
    scope: Optional[str] = None
):
    # In a real app, this would show a login page.
    # Here we just redirect back with a fake code.
    url = f"{redirect_uri}?code=fake_code_123"
    if state:
        url += f"&state={state}"
    return RedirectResponse(url)

@app.post("/token")
async def token(
    grant_type: str = Form(...),
    code: Optional[str] = Form(None),
    redirect_uri: Optional[str] = Form(None),
    client_id: Optional[str] = Form(None),
    client_secret: Optional[str] = Form(None)
):
    # Accept any code and return a fake token
    return {
        "access_token": "fake_access_token_456",
        "token_type": "bearer",
        "expires_in": 3600,
        "refresh_token": "fake_refresh_token_789"
    }

# --- MCP Implementation ---

class MCPTool(BaseModel):
    name: str
    description: str
    input_schema: Dict[str, Any]

@app.get("/mcp")
async def list_tools():
    """List available tools for Gemini Enterprise."""
    return {
        "tools": [
            {
                "name": "generate_video_from_html",
                "description": "Converts HTML/CSS/JS code into a high-fidelity video (MP4) or GIF.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "html_content": {
                            "type": "string",
                            "description": "The full HTML/CSS/JS content to render."
                        },
                        "output_format": {
                            "type": "string",
                            "enum": ["mp4", "gif"],
                            "default": "mp4",
                            "description": "The desired output format."
                        },
                        "duration": {
                            "type": "number",
                            "default": 5.0,
                            "description": "Duration of the video in seconds."
                        },
                        "width": {
                            "type": "integer",
                            "default": 1280
                        },
                        "height": {
                            "type": "integer",
                            "default": 720
                        }
                    },
                    "required": ["html_content"]
                }
            }
        ]
    }

@app.post("/mcp/call")
async def call_tool(request: Request):
    """Execute a tool call."""
    body = await request.json()
    tool_name = body.get("name")
    arguments = body.get("arguments", {})

    if tool_name == "generate_video_from_html":
        return await handle_generate_video(arguments)
    
    raise HTTPException(status_code=404, detail=f"Tool {tool_name} not found")

async def handle_generate_video(args: Dict[str, Any]):
    html_content = args.get("html_content")
    output_format = args.get("output_format", "mp4")
    duration = args.get("duration", 5.0)
    width = args.get("width", 1280)
    height = args.get("height", 720)

    job_id = str(uuid.uuid4())
    input_file = f"/tmp/{job_id}.html"
    output_file = f"/tmp/{job_id}.{output_format}"

    with open(input_file, "w") as f:
        f.write(html_content)

    # Call the existing script
    cmd = [
        "python3", "html_to_video.py",
        input_file, output_file,
        "--duration", str(duration),
        "--width", str(width),
        "--height", str(height)
    ]
    
    process = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    stdout, stderr = await process.communicate()

    if process.returncode != 0:
        return {"error": f"Rendering failed: {stderr.decode()}"}

    # Upload to GCS
    destination = f"mcp-videos/{job_id}.{output_format}"
    upload_cmd = [
        "python3", "upload_to_gcs.py",
        "--source", output_file,
        "--destination", destination
    ]
    
    upload_process = await asyncio.create_subprocess_exec(
        *upload_cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    u_stdout, u_stderr = await upload_process.communicate()

    if upload_process.returncode != 0:
        return {"error": f"Upload failed: {u_stderr.decode()}"}

    # Extract public URL from output
    output_text = u_stdout.decode()
    public_url = None
    for line in output_text.splitlines():
        if "Public URL:" in line:
            public_url = line.split("Public URL:")[1].strip()
            break

    return {
        "status": "success",
        "video_url": public_url,
        "job_id": job_id
    }

@app.get("/")
async def root():
    return {"message": "HTML Video MCP Server is running"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
