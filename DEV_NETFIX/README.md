# DEV NETFIX — Smart Network Automation

Windows 10/11 desktop utility for Ethernet diagnostics and cautious network repair.

## Included in this first build
- Modern PySide6 dashboard
- Ethernet adapter discovery
- IP / gateway / DNS / DHCP status overview
- Gateway reachability, DNS lookup, and HTTPS connectivity tests
- One-Click Auto Fix: creates a text snapshot, flushes DNS, and renews DHCP leases only when DHCP is enabled
- Manual DNS flush, DHCP release/renew, enable DHCP + automatic DNS, Winsock reset, and TCP/IP reset
- Local repair log and backup under `%LOCALAPPDATA%\DEV_NETFIX`

## Important limitations
- This is the complete **source-code MVP**, not a precompiled Windows EXE. Build the EXE on a Windows 10/11 machine using `build_exe.bat`.
- Run as Administrator for repair operations.
- DHCP renewal may briefly interrupt connectivity.
- Enabling DHCP replaces manual IPv4 and DNS settings on the selected adapter. The app asks for confirmation and creates a backup first.
- Automatic repair does not modify static-IP adapters. It does not bypass captive portals, ISP outages, faulty cables, router faults, or hardware failures.
- Winsock/TCP-IP reset is manual because it can require a reboot and may affect custom configuration.
- Review the report before applying changes on corporate, VPN, or managed devices.

## Run from source
1. Install 64-bit Python 3.10 or newer on Windows 10/11.
2. Extract this folder.
3. Open Command Prompt in this folder.
4. Run:
   ```
   py -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   py run_DEV_NETFIX.py
   ```
5. For repair actions, close the app and relaunch it using **Run as administrator**.

## Build standalone EXE
Double-click `build_exe.bat`. The executable will be created at:
`dist\DEV_NETFIX\DEV_NETFIX.exe`

For a single-file build, replace the PyInstaller command with:
`pyinstaller --noconfirm --clean --onefile --windowed --name DEV_NETFIX --collect-all PySide6 run_DEV_NETFIX.py`

## Project structure
- `DEV_NETFIX/app.py` — dashboard and user interaction
- `DEV_NETFIX/network_engine.py` — Windows network inspection and repair engine
- `run_DEV_NETFIX.py` — application entry point
- `build_exe.bat` — Windows EXE build script
