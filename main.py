from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
import yt_dlp
import os
import re
from typing import Optional

app = FastAPI(title="yt-dlp API", description="Self-hosted YouTube downloader API")

# CORS - Allow your Cloudflare Pages domain
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, set your actual domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def extract_video_id(url: str) -> Optional[str]:
    """Extract YouTube video ID from URL"""
    patterns = [
        r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([a-zA-Z0-9_-]{11})',
        r'youtube\.com\/shorts\/([a-zA-Z0-9_-]{11})',
        r'youtube\.com\/live\/([a-zA-Z0-9_-]{11})'
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None

@app.get("/")
async def root():
    return {"status": "ok", "service": "yt-dlp API", "version": "1.0"}

@app.get("/api/info")
async def get_video_info(v: str = Query(..., description="YouTube video ID or URL")):
    """Get video information and available formats"""
    
    # Handle both video ID and full URL
    video_id = extract_video_id(v) if 'youtube' in v or 'youtu.be' in v else v
    if not video_id:
        video_id = v
    
    url = f"https://www.youtube.com/watch?v={video_id}"
    
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': False,
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            # Process formats
            formats = []
            seen_resolutions = set()
            
            for f in info.get('formats', []):
                # Skip audio-only and storyboard formats
                if f.get('vcodec') == 'none' or f.get('format_note') == 'storyboard':
                    continue
                
                height = f.get('height', 0)
                if not height or height in seen_resolutions:
                    continue
                
                seen_resolutions.add(height)
                
                formats.append({
                    'format_id': f.get('format_id'),
                    'url': f.get('url'),
                    'resolution': height,
                    'quality': f.get('format_note', f'{height}p'),
                    'ext': f.get('ext', 'mp4'),
                    'filesize': f.get('filesize') or f.get('filesize_approx'),
                    'fps': f.get('fps'),
                    'vcodec': f.get('vcodec'),
                    'acodec': f.get('acodec'),
                    'hasAudio': f.get('acodec') != 'none' and f.get('acodec') is not None,
                })
            
            # Sort by resolution (highest first)
            formats.sort(key=lambda x: x['resolution'], reverse=True)
            
            return {
                'success': True,
                'videoId': video_id,
                'title': info.get('title'),
                'author': info.get('uploader'),
                'duration': info.get('duration'),
                'views': info.get('view_count'),
                'thumbnail': info.get('thumbnail'),
                'formats': formats
            }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/download")
async def get_download_url(
    v: str = Query(..., description="YouTube video ID"),
    q: str = Query("best", description="Quality: best, 1080, 720, 480, 360")
):
    """Get direct download URL for specified quality"""
    
    video_id = extract_video_id(v) if 'youtube' in v or 'youtu.be' in v else v
    if not video_id:
        video_id = v
        
    url = f"https://www.youtube.com/watch?v={video_id}"
    
    # Build format selector based on quality
    if q == 'best':
        format_selector = 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best'
    else:
        format_selector = f'bestvideo[height<={q}][ext=mp4]+bestaudio[ext=m4a]/best[height<={q}][ext=mp4]/best'
    
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'format': format_selector,
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            download_url = info.get('url')
            if not download_url:
                # Get from requested_formats for merged formats
                formats = info.get('requested_formats', [])
                if formats:
                    download_url = formats[0].get('url')
            
            if download_url:
                return {
                    'success': True,
                    'url': download_url,
                    'title': info.get('title'),
                    'quality': q
                }
            else:
                raise HTTPException(status_code=404, detail="No download URL found")
                
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/stream/{video_id}")
async def stream_redirect(video_id: str, q: str = Query("best")):
    """Redirect to direct video stream"""
    result = await get_download_url(v=video_id, q=q)
    if result.get('url'):
        return RedirectResponse(url=result['url'])
    raise HTTPException(status_code=404, detail="Stream not found")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
