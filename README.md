# yt-dlp API Server

Self-hosted YouTube downloader API powered by yt-dlp. Deploy on Proxmox for full control.

## Quick Deploy on Proxmox

### Option 1: Docker (Recommended)

1. Create an LXC container or VM with Docker installed
2. Clone this repo:
```bash
git clone https://github.com/YOUR_USERNAME/yt-dlp-api.git
cd yt-dlp-api
```

3. Run with Docker Compose:
```bash
docker-compose up -d
```

4. API is now running at `http://YOUR_PROXMOX_IP:8000`

### Option 2: Direct Install (Debian/Ubuntu)

```bash
# Install dependencies
apt update && apt install -y python3 python3-pip ffmpeg

# Clone and install
git clone https://github.com/YOUR_USERNAME/yt-dlp-api.git
cd yt-dlp-api
pip3 install -r requirements.txt

# Run
python3 main.py
```

### Option 3: Systemd Service

Create `/etc/systemd/system/ytdlp-api.service`:
```ini
[Unit]
Description=yt-dlp API Server
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/yt-dlp-api
ExecStart=/usr/bin/python3 main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Then:
```bash
systemctl daemon-reload
systemctl enable ytdlp-api
systemctl start ytdlp-api
```

## API Endpoints

### GET /api/info?v={videoId}
Get video information and available formats.

**Response:**
```json
{
  "success": true,
  "videoId": "dQw4w9WgXcQ",
  "title": "Video Title",
  "author": "Channel Name",
  "duration": 212,
  "thumbnail": "https://...",
  "formats": [
    {
      "format_id": "137",
      "url": "https://...",
      "resolution": 1080,
      "quality": "1080p",
      "ext": "mp4",
      "filesize": 52428800,
      "hasAudio": true
    }
  ]
}
```

### GET /api/download?v={videoId}&q={quality}
Get direct download URL.

**Parameters:**
- `v` - Video ID or full YouTube URL
- `q` - Quality: `best`, `1080`, `720`, `480`, `360`

**Response:**
```json
{
  "success": true,
  "url": "https://direct-download-url...",
  "title": "Video Title",
  "quality": "1080"
}
```

### GET /api/stream/{videoId}?q={quality}
Redirects directly to video stream (use this in `<video>` tags or for direct download).

## Connect to Cloudflare Pages Frontend

Update your Cloudflare frontend to use your Proxmox API:

1. Set your API URL in the frontend
2. Or use Cloudflare Tunnel for secure access

## Reverse Proxy (Optional)

### Nginx
```nginx
server {
    listen 80;
    server_name ytdl.yourdomain.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### Cloudflare Tunnel (Recommended)
```bash
cloudflared tunnel --url http://localhost:8000
```

## Security Notes

- This API has no authentication by default
- Add API key authentication for production
- Use Cloudflare Tunnel or VPN for secure access
- Consider rate limiting
