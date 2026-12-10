# DEV NETFIX — Smart Network Automation

Windows 10/11 desktop utility for Ethernet diagnostics and cautious network repair.

## Included in this source build
- PySide6 desktop dashboard
- Ethernet adapter discovery and IP / gateway / DNS / DHCP overview
- Gateway reachability, DNS lookup, and HTTPS connectivity checks
- Conservative Auto Fix: saves a network snapshot, flushes DNS, and renews DHCP leases only when DHCP is enabled
- Manual DNS flush, DHCP release/renew, enable DHCP + automatic DNS, Winsock reset, and TCP/IP reset
- Local repair log and backup under `%LOCALAPPDATA%\\DEV_NETFIX`

## Requirements
- Windows 10/11 (64-bit)
- Python 3.10 or newer
- Administrator rights for repair operations

## Run from source
Open Command Prompt in this `DEV_NETFIX` folder and run:

```bat
py -m venv .venv
.venv\\Scripts\\activate
py -m pip install --upgrade pip
pip install -r requirements.txt
py run_dev_netfix.py
```

The dashboard can run without elevation, but network repair actions require launching Command Prompt or the app as Administrator.

## Build standalone EXE
Double-click `build_exe.bat`. The output will be:

`dist\\DEV_NETFIX\\DEV_NETFIX.exe`

## Safety notes
- DHCP renewal can briefly interrupt connectivity.
- Enabling DHCP replaces manual IPv4 and DNS settings on the selected adapter. The app asks for confirmation and creates a snapshot first.
- Automatic repair does not change static-IP adapters.
- Winsock and TCP/IP resets are manual because they can require a reboot and affect custom configuration.
- Review reports before making changes on corporate, VPN, or managed devices.

## Project structure
- `dev_netfix/app.py` — dashboard and user interaction
- `dev_netfix/network_engine.py` — Windows network inspection and repair engine
- `run_dev_netfix.py` — application entry point
- `build_exe.bat` — Windows EXE build script
