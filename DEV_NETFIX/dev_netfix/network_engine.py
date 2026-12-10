import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

APP_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "DEV_NETFIX"
BACKUP_DIR = APP_DIR / "backups"
LOG_DIR = APP_DIR / "logs"

def _run(command, timeout=25):
    p = subprocess.run(command, capture_output=True, text=True, timeout=timeout,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                       shell=False)
    return {"returncode": p.returncode, "stdout": p.stdout.strip(),
            "stderr": p.stderr.strip()}

def is_admin():
    if os.name != "nt":
        return False
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False

def powershell(script, timeout=30):
    return _run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                 "-Command", script], timeout=timeout)

def adapters():
    script = (
        "Get-NetAdapter -ErrorAction SilentlyContinue | "
        "Select-Object Name, InterfaceDescription, Status, MacAddress, LinkSpeed, ifIndex | "
        "ConvertTo-Json -Depth 3 -Compress"
    )
    r = powershell(script)
    if r["returncode"] != 0:
        return []
    try:
        data = json.loads(r["stdout"] or "[]")
        return data if isinstance(data, list) else ([data] if data else [])
    except json.JSONDecodeError:
        return []

def ip_config():
    script = (
        "Get-NetIPConfiguration | Select-Object InterfaceAlias, "
        "IPv4Address, IPv4DefaultGateway, DNSServer | ConvertTo-Json -Depth 5 -Compress"
    )
    r = powershell(script)
    try:
        data = json.loads(r["stdout"] or "[]")
        return data if isinstance(data, list) else ([data] if data else [])
    except json.JSONDecodeError:
        return []

def dhcp_status():
    script = (
        "Get-NetIPInterface -AddressFamily IPv4 | "
        "Select-Object InterfaceAlias, Dhcp, ConnectionState | ConvertTo-Json -Compress"
    )
    r = powershell(script)
    try:
        data = json.loads(r["stdout"] or "[]")
        return data if isinstance(data, list) else ([data] if data else [])
    except json.JSONDecodeError:
        return []

def snapshot():
    APP_DIR.mkdir(parents=True, exist_ok=True)
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = BACKUP_DIR / f"network_backup_{stamp}.txt"
    cmds = [
        ("ipconfig_all", ["ipconfig", "/all"]),
        ("routes", ["route", "print"]),
        ("dns_cache", ["ipconfig", "/displaydns"]),
        ("proxy", ["netsh", "winhttp", "show", "proxy"]),
    ]
    with path.open("w", encoding="utf-8", errors="replace") as f:
        f.write(f"DEV NETFIX backup: {datetime.now().isoformat()}\n")
        for label, cmd in cmds:
            f.write(f"\n===== {label} =====\n")
            try:
                r = _run(cmd, timeout=40)
                f.write(r["stdout"] + "\n" + r["stderr"] + "\n")
            except Exception as e:
                f.write(f"ERROR: {e}\n")
    return str(path)

def diagnostics():
    results = {"adapters": adapters(), "ip_config": ip_config(),
               "dhcp": dhcp_status(), "tests": {}}
    tests = [
        ("gateway_ping", ["ping", "-n", "2", "-w", "1200", "1.1.1.1"]),
        ("dns_lookup", ["nslookup", "www.microsoft.com"]),
        ("internet_https", ["powershell.exe", "-NoProfile", "-Command",
                            "try { (Invoke-WebRequest -Uri 'https://www.msftconnecttest.com/connecttest.txt' -UseBasicParsing -TimeoutSec 8).StatusCode } catch { 'FAILED' }"]),
    ]
    for name, cmd in tests:
        try:
            r = _run(cmd, timeout=15)
            results["tests"][name] = {
                "ok": r["returncode"] == 0 and "FAILED" not in r["stdout"],
                "output": (r["stdout"] or r["stderr"])[:1200]
            }
        except Exception as e:
            results["tests"][name] = {"ok": False, "output": str(e)}
    return results

def _log(message):
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    with (LOG_DIR / "repair.log").open("a", encoding="utf-8") as f:
        f.write(f"{datetime.now().isoformat()}  {message}\n")

def flush_dns():
    r = _run(["ipconfig", "/flushdns"])
    _log("Flush DNS: " + str(r["returncode"]))
    return r

def renew_dhcp():
    # Renewal can briefly interrupt network access. It does not change static adapters.
    r1 = _run(["ipconfig", "/release"], timeout=30)
    r2 = _run(["ipconfig", "/renew"], timeout=45)
    _log("DHCP release/renew attempted")
    return {"release": r1, "renew": r2}

def enable_dhcp(interface_alias):
    # Explicit adapter selection; caller must confirm this action.
    safe_alias = interface_alias.replace("'", "''")
    script = (
        f"Set-NetIPInterface -InterfaceAlias '{safe_alias}' -AddressFamily IPv4 -Dhcp Enabled; "
        f"Set-DnsClientServerAddress -InterfaceAlias '{safe_alias}' -ResetServerAddresses"
    )
    r = powershell(script, timeout=30)
    _log(f"Enable DHCP/reset DNS on {interface_alias}: {r['returncode']}")
    return r

def reset_winsock():
    r = _run(["netsh", "winsock", "reset"], timeout=30)
    _log("Winsock reset requested; reboot may be required")
    return r

def reset_tcpip():
    r = _run(["netsh", "int", "ip", "reset"], timeout=30)
    _log("TCP/IP reset requested; reboot may be required")
    return r

def auto_fix():
    """Conservative fix: backup, flush DNS, then renew only if an adapter uses DHCP.
    Never changes static IP configuration automatically.
    """
    backup = snapshot()
    dhcp = dhcp_status()
    dhcp_adapters = [x for x in dhcp if str(x.get("Dhcp", "")).lower() == "enabled"]
    dns = flush_dns()
    renew = renew_dhcp() if dhcp_adapters else None
    _log("Auto Fix completed with conservative policy")
    return {"backup": backup, "dns_flush": dns, "dhcp_adapters": dhcp_adapters,
            "dhcp_renew": renew,
            "note": "Static-IP adapters were not changed. TCP/IP/Winsock reset was not run automatically."}
