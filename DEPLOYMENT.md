# Deployment Guide

Options for running NoteSync Agent continuously.

## Option 1: Screen/Tmux (Simplest)

### Using Screen

```bash
# Start a screen session
screen -S notesync

# Run the agent
python main.py

# Detach: Press Ctrl+A, then D
# Reattach later: screen -r notesync
```

### Using Tmux

```bash
# Start a tmux session
tmux new -s notesync

# Run the agent
python main.py

# Detach: Press Ctrl+B, then D
# Reattach later: tmux attach -t notesync
```

## Option 2: Nohup (Background Process)

```bash
# Run in background
nohup python main.py > output.log 2>&1 &

# Check if running
ps aux | grep main.py

# Stop it
pkill -f "python main.py"
```

## Option 3: Systemd Service (Linux)

Create `/etc/systemd/system/notesync.service`:

```ini
[Unit]
Description=NoteSync Agent
After=network.target

[Service]
Type=simple
User=your-username
WorkingDirectory=/path/to/notesync-agent
Environment="PATH=/usr/bin:/usr/local/bin"
ExecStart=/usr/bin/python3 /path/to/notesync-agent/main.py
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Then:

```bash
# Reload systemd
sudo systemctl daemon-reload

# Enable on boot
sudo systemctl enable notesync

# Start service
sudo systemctl start notesync

# Check status
sudo systemctl status notesync

# View logs
journalctl -u notesync -f
```

## Option 4: Cron (Scheduled Runs)

Instead of continuous loop, run periodically:

Edit `main.py`, change last lines:

```python
if __name__ == "__main__":
    orchestrator = NoteSyncOrchestrator()
    orchestrator.run_sync_cycle()  # Run once
```

Add to crontab:

```bash
crontab -e
```

Add line (runs every 10 minutes):

```
*/10 * * * * cd /path/to/notesync-agent && python main.py >> cron.log 2>&1
```

## Option 5: Docker (Portable)

Create `Dockerfile`:

```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "main.py"]
```

Create `docker-compose.yml`:

```yaml
version: '3.8'
services:
  notesync:
    build: .
    container_name: notesync-agent
    restart: unless-stopped
    volumes:
      - ./credentials.json:/app/credentials.json:ro
      - ./token.json:/app/token.json
      - ./last_sync.json:/app/last_sync.json
      - ./logs:/app/logs
    env_file:
      - .env
```

Run:

```bash
docker-compose up -d
```

## Option 6: Cloud Hosting

### AWS EC2

1. Launch a t3.micro instance (free tier eligible)
2. Install Python 3.9+
3. Clone your repository
4. Follow systemd setup above
5. Ensure port 8080 open for OAuth callback (if needed)

### Google Cloud Run (Serverless)

Note: Cloud Run is for HTTP services. For this use case, use Google Compute Engine with systemd instead.

### Heroku

Create `Procfile`:

```
worker: python main.py
```

Deploy:

```bash
heroku create notesync-app
git push heroku main
heroku ps:scale worker=1
```

## Monitoring

### Check Logs

```bash
tail -f notesync.log
```

### Monitor Resource Usage

```bash
# CPU and memory
top -p $(pgrep -f "python main.py")

# Detailed stats
htop
```

### Set Up Alerts

Add to your code or use external monitoring:

- **Healthchecks.io**: Ping a URL on each successful sync
- **Uptime Robot**: Monitor if process is running
- **CloudWatch/Datadog**: For production deployments

## Troubleshooting

### Agent Stops Running

**Check logs first:**
```bash
tail -100 notesync.log
```

**Common issues:**
- Token expired → Delete `token.json`, restart for OAuth
- API rate limit → Increase `CHECK_INTERVAL_MINUTES`
- Network timeout → Check internet connection

### Memory Issues

If using Docker or limited memory:

```bash
# Monitor memory
docker stats notesync-agent

# Reduce check interval
# Edit .env: CHECK_INTERVAL_MINUTES=30
```

### OAuth Token Expiry

Google tokens expire after 7 days of inactivity. If this happens:

```bash
# Delete token
rm token.json

# Restart agent (will trigger OAuth flow)
python main.py
```

To avoid this, enable refresh tokens in Google Cloud Console.

## Best Practices

1. **Use a dedicated server/VM** - Don't run on your laptop
2. **Monitor logs regularly** - Set up log rotation
3. **Test before deploying** - Run test_setup.py first
4. **Backup credentials** - Store securely, don't commit to git
5. **Set up alerts** - Get notified if agent stops
6. **Version control** - Track changes to config and code
7. **Document changes** - Keep notes on customizations

## Scaling

If processing large volumes:

1. **Increase check interval** - Reduce API calls
2. **Split into multiple agents** - One per source type
3. **Add caching** - Cache user info, channel names
4. **Batch processing** - Process in larger chunks
5. **Use async/await** - Replace ThreadPoolExecutor with asyncio

## Security

1. **Rotate API keys** - Regularly update tokens
2. **Use IAM roles** - On cloud platforms, use managed identities
3. **Limit permissions** - Use minimum required OAuth scopes
4. **Encrypt at rest** - Store credentials.json encrypted
5. **Monitor access** - Check API usage dashboards
6. **Use environment variables** - Never hardcode secrets

## Cost Optimization

- **OpenAI**: ~$0.01-0.10 per sync depending on volume
- **Google APIs**: Free tier covers most personal use
- **Slack**: Free for personal workspaces
- **Server**: $5-10/month for small VPS

**Reduce costs:**
- Increase sync interval
- Reduce channels monitored
- Use GPT-3.5-turbo instead of GPT-4
- Optimize prompts to use fewer tokens

Happy deploying! 🚀

