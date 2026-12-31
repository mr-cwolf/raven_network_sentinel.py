# RAVEN Network Sentinel

A Tkinter desktop utility for inventorying devices on a private IPv4 LAN. It detects the active interface, performs ARP-based device discovery, resolves hostnames and MAC vendors when possible, checks a limited list of common TCP ports, displays results, and exports CSV.

## Requirements

- Linux / Fedora
- Python 3
- Tkinter
- Root privileges for ARP discovery
- Packages listed in `requirements.txt`

## Install and run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
sudo -E .venv/bin/python raven_sentinel.py
```

## Scope and safety

Use only on networks you own or are explicitly authorized to administer. The application restricts scans to private IPv4 space, caps the requested range at /24, and requires it to overlap the detected local network. It checks only the small port list in the source. An open port is not proof of a vulnerability.

## Status

Completed development snapshot. Runtime behavior still depends on local interface, privileges, and installed system packages.
