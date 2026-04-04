#!/usr/bin/env bash
set -euo pipefail

# Update base packages.
sudo apt-get update
sudo apt-get -y upgrade

# RTL-SDR and Python prerequisites.
sudo apt-get install -y \
  rtl-sdr \
  librtlsdr-dev \
  python3 \
  python3-pip \
  python3-venv \
  git

# Prevent kernel DVB driver from claiming RTL-SDR dongles.
if ! grep -q "blacklist dvb_usb_rtl28xxu" /etc/modprobe.d/blacklist-rtl.conf 2>/dev/null; then
  echo "blacklist dvb_usb_rtl28xxu" | sudo tee /etc/modprobe.d/blacklist-rtl.conf >/dev/null
fi

# Optional, but helps verify the dongle is visible.
rtl_test -t || true

# Create and populate virtual environment in project root.
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt

# Change the boot mode to CLI (no GUI) and remove GUI components to make more disk space available.
sudo systemctl set-default multi-user.target
sudo apt purge raspberrypi-ui-mods lxsession lxde lxde-core lightdm xserver-xorg
sudo apt purge chromium-browser scratch* sonic-pi* wolfram-engine
sudo apt autoremove --purge -y
sudo apt clean

echo "Install complete. Reboot recommended if this is first RTL-SDR setup."
