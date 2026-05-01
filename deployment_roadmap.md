# Deployment Roadmap — laptop staging → Pi 5 NVMe

The end-to-end path that takes the code on this MacBook to a self-booting,
auto-restarting Edge AI Node on the Raspberry Pi 5. Five stages.

## Stage 1 — Local staging (this laptop)

- [x] Scaffold repository structure (4 phases + `core/` + `infra/` + `docs/`).
- [x] Pydantic event schemas in `core/events.py` define the cross-phase contract.
- [x] Hardware Abstraction Layer in `core/hardware.py` provides macOS mocks for every Pi-only device.
- [x] Existing placeholder scripts revised to use async I/O, structured logging, and config externalisation.
- [x] LangGraph agent skeleton (`phase_3_orchestration/agent_framework/langgraph_agent.py`).
- [x] PRD template + ADR for framework choice.
- [ ] Round-trip the agent end-to-end on macOS with mocks.
- [ ] Initialise git, write commit history, push to GitHub.

```bash
# What "round-trip" means in practice:
uv sync --all-extras
ollama serve &        # in another terminal
ollama pull llama3:8b
uv run python -m phase_3_orchestration.main_orchestrator
```

## Stage 2 — Pi 5 hardware initialisation

### 2.1 Boot from the 1 TB NVMe

1. Use Raspberry Pi Imager to flash **Raspberry Pi OS Bookworm 64-bit** directly to the NVMe SSD (over a USB-NVMe adapter).
2. Pre-configure SSH + user via the Imager's settings dialog.
3. Insert the NVMe into the Waveshare M.2 HAT, mount on the Pi 5.
4. First boot: enter EEPROM config (`sudo rpi-eeprom-config --edit`) and set `BOOT_ORDER=0xf416` to prioritise NVMe.
5. Confirm: `lsblk` should show the system on `/dev/nvme0n1p2`.

### 2.2 Peripheral connectivity

- **Pi Camera 3 Wide:** connect via the CSI-1 ribbon. With Bookworm, libcamera works out of the box; verify with `libcamera-hello --timeout 2000`.
- **Hailo-8 M.2 HAT:** since the M.2 slot is already occupied by the NVMe, the Hailo HAT must sit on the second PCIe header (Pi 5's PCIe FPC connector). Verify with `lspci -nn | grep Hailo`.
- **Jabra Speak 510:** plug USB. Verify with `aplay -l` (output) and `arecord -l` (input). Set as default in `/etc/asound.conf`.

## Stage 3 — Software stack

Two equivalent paths:

```bash
# Path A — single Pi
git clone <repo> ~/edge_ai_node
cd ~/edge_ai_node
./infra/pi5_bootstrap.sh

# Path B — declarative (multiple Pis or repeatable)
ansible-playbook -i inventory.ini infra/ansible/playbook.yml
```

Both produce:

- `apt` system packages (build-essential, libcamera, GStreamer, ALSA).
- HailoRT + PCIe driver (from `~/hailo_install/`; download from Hailo Developer Zone).
- Ollama with `llama3:8b`, `phi3:mini`, `nomic-embed-text` pulled.
- `uv` for Python package management.
- Repo cloned to `/opt/edge_ai_node`, `uv sync --all-extras` run.
- systemd units `edge-vision.service` and `edge-agent.service` enabled.

### Key change from the v0 roadmap

We use **`uv` + `pyproject.toml`** instead of `pip install -r requirements.txt`.
This gives us a real lockfile, ~10× faster installs, and per-phase optional
extras (`[brain]`, `[eyes]`, `[agent]`, `[quant]`, `[pranascan]`, `[dev]`).

## Stage 4 — Model compilation

The vision pipeline needs a Hailo `.hef` file. YOLOv8 is **not** a native
Hailo model — you compile it on an x86 Linux host.

```bash
# On x86 Linux dev host (NOT the Pi):
pip install ultralytics hailo_dataflow_compiler  # behind Hailo dev-zone gate

yolo export model=yolov8s.pt format=onnx opset=11
hailo parser onnx yolov8s.onnx --hw-arch hailo8 -o yolov8s.har
hailo optimize yolov8s.har --calib-set-path ./calib_imgs
hailo compiler yolov8s_optimized.har -o yolov8s.hef

# Copy to Pi:
scp yolov8s.hef pi@pi5-01:/opt/edge_ai_node/phase_2_vision_eyes/models/compiled/
```

**Shortcut:** Hailo Model Zoo distributes a pre-compiled YOLOv8s `.hef` —
use that for first light. See `phase_2_vision_eyes/models/compilation/README.md`.

## Stage 5 — Integration + observability

```bash
# After bootstrap, on the Pi
sudo systemctl start edge-vision.service edge-agent.service
journalctl -u edge-agent.service -f       # follow agent logs
journalctl -u edge-vision.service -f      # follow vision logs

# Benchmark Phase 1 on the actual hardware
cd /opt/edge_ai_node
uv run python -m phase_1_llm_brain.benchmark_inference

# Verify the bus end-to-end with a manual event injection
uv run python -c "
import asyncio
from core.bus import bus
from core.events import AudioEvent
asyncio.run(bus.publish(AudioEvent(transcript='hello', confidence=0.9, duration_seconds=1.0)))
"
```

### CI/CD for ongoing iteration

- **rsync-over-SSH** for fast laptop→Pi pushes during development.
- **GitHub Actions self-hosted runner** on the Pi for triggered deploys (`git push` on `main` → Pi pulls → restarts services).
- Restart policies in the systemd units already keep services up across crashes; CI just rolls out new code.

## Hard constraints to respect

- **Don't load both Llama 3 8B and Phi-3 simultaneously** unless you also reduce concurrent vision throughput — RAM contention crushes throughput on the 16 GB Pi 5.
- **Hailo HEF compilation must match the runtime version.** A `.hef` compiled with HailoRT 4.18 won't run on 4.16 — pin the Pi's HailoRT version in `pi5_bootstrap.sh` and the DFC version on the build host.
- **Pi Camera 3 Wide barrel distortion** must be calibrated before rPPG (Phase 4) — see `phase_4_capstones/pranascan_rppg/calibration.py`.
