"""Utility for discovering the Jabra Speak 510 audio device dynamically."""

from __future__ import annotations

import sounddevice as sd
from core.logging import get_logger

log = get_logger(__name__)

def find_jabra_device_index(is_input: bool = True) -> int | None:
    """Find the sounddevice index for the Jabra Speak 510.

    Looks for 'Jabra' or 'Speak 510' in the device name.
    """
    try:
        devices = sd.query_devices()
        target_name = "Jabra"

        for idx, dev in enumerate(devices):
            name = dev.get("name", "")
            # Check if it has the right number of channels
            if is_input and dev.get("max_input_channels", 0) > 0 and target_name in name:
                log.info("audio.device.found", type="input", name=name, index=idx)
                return idx
            if not is_input and dev.get("max_output_channels", 0) > 0 and target_name in name:
                log.info("audio.device.found", type="output", name=name, index=idx)
                return idx
    except Exception as e:
        log.warning("audio.device.query_error", error=str(e))

    return None
