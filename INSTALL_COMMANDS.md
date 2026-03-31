# Raspberry Pi 4 Install Commands (RTL-SDR Blog V3)

Run these in the project root on the Raspberry Pi:

```bash
sudo apt-get update
sudo apt-get -y upgrade
sudo apt-get install -y rtl-sdr librtlsdr-dev python3 python3-pip python3-venv git

echo "blacklist dvb_usb_rtl28xxu" | sudo tee /etc/modprobe.d/blacklist-rtl.conf >/dev/null

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

rtl_test -t
```

Then make scripts executable and run:

```bash
chmod +x install_raspberry_pi.sh scripts/*.sh
./scripts/run_24h_scan.sh
./scripts/run_report.sh
```
