# Infrastructure — provisioning the Pi 5

Two paths to the same end state:

- **`pi5_bootstrap.sh`** — run on the Pi itself. Fast for a single device.
- **`ansible/playbook.yml`** — run from your laptop against one or more Pis. Use when you'll have multiple devices or want declarative re-provisioning.

The end state both produce:

- Camera + PCIe enabled in `/boot/firmware/config.txt`
- HailoRT installed (if you've staged the `.deb`s in `~/hailo_install/`)
- Ollama installed with `llama3:8b`, `phi3:mini`, `nomic-embed-text` pulled
- `uv` installed
- Repo cloned to `/opt/edge_ai_node`
- `edge-vision.service` and `edge-agent.service` enabled (start on boot)

## After provisioning

```bash
sudo systemctl status edge-agent.service
journalctl -u edge-agent.service -f
```

## Updating from your laptop

```bash
# Iterate locally → push → pull on Pi
git push origin main
ssh pi@pi5-01 'cd /opt/edge_ai_node && git pull && uv sync --all-extras && sudo systemctl restart edge-agent.service'
```

For lower-friction iteration, configure `rsync` over SSH:

```bash
rsync -avz --exclude='.venv' --exclude='__pycache__' \
    ./ pi@pi5-01:/opt/edge_ai_node/
ssh pi@pi5-01 'sudo systemctl restart edge-agent.service'
```
