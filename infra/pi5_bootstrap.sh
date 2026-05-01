#!/usr/bin/env bash
# Edge AI Node — first-boot bootstrap for the Pi 5 (NVMe-booted).
# Run on the Pi after flashing the OS to the 1TB NVMe and booting from it.
#
# Idempotent: re-running this is safe. Each step checks for prior install.
set -euo pipefail

USER_NAME="${USER:-pi}"
REPO_URL="${REPO_URL:-git@github.com:satishjonnala/edge_ai_node.git}"
INSTALL_DIR="${INSTALL_DIR:-/opt/edge_ai_node}"

log() { echo -e "\033[1;34m[bootstrap]\033[0m $*"; }

# 1. System updates -----------------------------------------------------------
log "apt update / upgrade"
sudo apt-get update
sudo apt-get upgrade -y
sudo apt-get install -y \
    build-essential cmake git curl ca-certificates \
    python3 python3-venv python3-dev \
    libcamera-apps gstreamer1.0-tools \
    libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev \
    pkg-config libusb-1.0-0 alsa-utils

# 2. Enable the camera + PCIe (Hailo) ----------------------------------------
log "enabling camera + PCIe in /boot/firmware/config.txt"
CFG="/boot/firmware/config.txt"
sudo grep -q "^camera_auto_detect=1" "$CFG" || echo "camera_auto_detect=1" | sudo tee -a "$CFG"
sudo grep -q "^dtparam=pciex1" "$CFG" || echo "dtparam=pciex1" | sudo tee -a "$CFG"
sudo grep -q "^dtparam=pciex1_gen=3" "$CFG" || echo "dtparam=pciex1_gen=3" | sudo tee -a "$CFG"

# 3. Hailo driver + HailoRT ---------------------------------------------------
# These .deb files are gated behind Hailo's developer zone; download manually
# and place in ~/hailo_install/ before running this script.
if [[ -d "${HOME}/hailo_install" ]]; then
    log "installing Hailo driver + HailoRT"
    sudo dpkg -i "${HOME}/hailo_install/hailort-pcie-driver_"*.deb || true
    sudo dpkg -i "${HOME}/hailo_install/hailort_"*.deb || true
    sudo apt-get install -f -y
    log "verifying Hailo device"
    hailortcli fw-control identify || log "WARN: Hailo device not detected (HEAD installed but PCIe not up?)"
else
    log "WARN: ${HOME}/hailo_install not found — skipping Hailo install."
fi

# 4. Ollama -------------------------------------------------------------------
if ! command -v ollama >/dev/null 2>&1; then
    log "installing Ollama"
    curl -fsSL https://ollama.com/install.sh | sh
fi
log "pulling LLM models (this is slow first time)"
ollama pull llama3:8b
ollama pull phi3:mini
ollama pull nomic-embed-text

# 5. uv (fast Python pkg manager) --------------------------------------------
if ! command -v uv >/dev/null 2>&1; then
    log "installing uv"
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="${HOME}/.local/bin:${PATH}"
fi

# 6. Clone & sync the project -------------------------------------------------
if [[ ! -d "${INSTALL_DIR}/.git" ]]; then
    log "cloning ${REPO_URL} → ${INSTALL_DIR}"
    sudo mkdir -p "${INSTALL_DIR}"
    sudo chown "${USER_NAME}:${USER_NAME}" "${INSTALL_DIR}"
    git clone "${REPO_URL}" "${INSTALL_DIR}"
fi
cd "${INSTALL_DIR}"
log "uv sync (all extras)"
uv sync --all-extras

# 7. systemd units ------------------------------------------------------------
log "installing systemd units"
sudo cp infra/systemd/edge-agent.service /etc/systemd/system/
sudo cp infra/systemd/edge-vision.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable edge-vision.service edge-agent.service

log "Bootstrap complete. Reboot, then: 'systemctl status edge-agent.service'"
