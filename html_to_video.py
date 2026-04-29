import asyncio
import os
import subprocess
import tempfile
import sys
from playwright.async_api import async_playwright

async def html_to_video(input_path, output_path, width=1280, height=720, fps=30, duration=5):
    """
    Converts an HTML file or URL into a video or GIF using Playwright and FFmpeg.
    """
    async with async_playwright() as p:
        # Launch browser
        browser = await p.chromium.launch()
        context = await browser.new_context(viewport={'width': width, 'height': height})
        page = await context.new_page()
        
        # Resolve path
        if not input_path.startswith(('http://', 'https://')):
            input_path = f'file://{os.path.abspath(input_path)}'
            
        print(f"Loading: {input_path}")
        await page.goto(input_path)
        
        # Wait for network idle to ensure assets are loaded
        try:
            await page.wait_for_load_state('networkidle', timeout=10000)
        except Exception:
            print("Warning: Network idle timeout reached. Proceeding anyway.")
        
        # Give a small buffer for JS-based initial animations
        await page.wait_for_timeout(1000)
        
        total_frames = int(duration * fps)
        
        with tempfile.TemporaryDirectory() as tmp_dir:
            print(f"Capturing {total_frames} frames to temporary directory...")
            for i in range(total_frames):
                frame_path = os.path.join(tmp_dir, f"frame_{i:05d}.png")
                await page.screenshot(path=frame_path)
                
                # We use wait_for_timeout to simulate the passing of time.
                await page.wait_for_timeout(1000 / fps)
                
                if (i + 1) % 10 == 0 or (i + 1) == total_frames:
                    print(f"Captured {i + 1}/{total_frames} frames...")
            
            print(f"Encoding output to {output_path}...")
            
            # Base FFmpeg command
            if output_path.lower().endswith('.gif'):
                ffmpeg_cmd = [
                    'ffmpeg', '-y',
                    '-framerate', str(fps),
                    '-i', os.path.join(tmp_dir, 'frame_%05d.png'),
                    '-vf', f'scale={width}:-1:flags=lanczos,split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse',
                    output_path
                ]
            else:
                ffmpeg_cmd = [
                    'ffmpeg', '-y',
                    '-framerate', str(fps),
                    '-i', os.path.join(tmp_dir, 'frame_%05d.png'),
                    '-c:v', 'libx264',
                    '-pix_fmt', 'yuv420p',
                    '-vf', f'scale={width}:{height}',
                    output_path
                ]
            
            try:
                result = subprocess.run(ffmpeg_cmd, capture_output=True, text=True, check=True)
                print("FFmpeg encoding complete.")
            except subprocess.CalledProcessError as e:
                print(f"FFmpeg error: {e.stderr}")
                raise
        
        await browser.close()

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Convert HTML/CSS/JS to Video or GIF")
    parser.add_argument("input", help="Input HTML file path or URL")
    parser.add_argument("output", help="Output file path (e.g., output.mp4, output.gif)")
    parser.add_argument("--width", type=int, default=1280, help="Viewport width (default: 1280)")
    parser.add_argument("--height", type=int, default=720, help="Viewport height (default: 720)")
    parser.add_argument("--fps", type=int, default=30, help="Frames per second (default: 30)")
    parser.add_argument("--duration", type=float, default=5.0, help="Duration in seconds (default: 5.0)")
    
    args = parser.parse_args()
    
    try:
        asyncio.run(html_to_video(
            args.input, 
            args.output, 
            width=args.width, 
            height=args.height, 
            fps=args.fps, 
            duration=args.duration
        ))
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
