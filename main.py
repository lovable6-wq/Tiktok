import sys
import os
import time
import random
import string
import re
import threading
import json
import subprocess
import webbrowser
from pathlib import Path

if os.name == "nt":
    os.system("")

DISCORD_URL = "https://discord.gg/ftXDZU9e8q"


def _ensure(mod, pkg):
    try:
        __import__(mod)
        return True
    except ImportError:
        pass
    for extra in (["--user"], []):
        try:
            r = subprocess.run(
                [sys.executable, "-m", "pip", "install", "--quiet", *extra, pkg],
                capture_output=True, text=True, timeout=240,
            )
            if r.returncode == 0:
                break
        except Exception:
            pass
    try:
        __import__(mod)
        return True
    except ImportError:
        return False


_ensure("requests", "requests")
_ensure("tiktokforge", "tiktok-forge")

import requests
from requests.adapters import HTTPAdapter

try:
    from tiktokforge import TikTokSigner, DeviceProfile, version_code_for
    HAS_FORGE = True
except ImportError:
    HAS_FORGE = False

HOST = "api19.tiktokv.com"
ENDPOINT = f"https://{HOST}/aweme/v1/aweme/stats"
VIDEO_RE = re.compile(r"(?:/video/|v=)(\d{10,30})")
VERSION_NAME = "47.5.3"
DEADLINE = 5.0


class C:
    RESET = "\033[0m"
    PURPLE = "\033[38;2;168;85;255m"
    PINK = "\033[38;2;232;63;208m"
    RED = "\033[38;2;255;26;78m"
    GREEN = "\033[38;2;0;255;136m"
    YELLOW = "\033[38;2;255;204;0m"
    DIM = "\033[38;2;166;143;208m"
    WHT = "\033[38;2;240;234;250m"


BANNER = r"""
▄▄▄█████▓ ██ ▄█▀      ██▒   █▓ ██▓▓█████  █     █░ ▄▄▄▄    ▒█████  ▄▄▄█████▓
▓  ██▒ ▓▒ ██▄█▒      ▓██░   █▒▓██▒▓█   ▀ ▓█░ █ ░█░▓█████▄ ▒██▒  ██▒▓  ██▒ ▓▒
▒ ▓██░ ▒░▓███▄░       ▓██  █▒░▒██▒▒███   ▒█░ █ ░█ ▒██▒ ▄██▒██░  ██▒▒ ▓██░ ▒░
░ ▓██▓ ░ ▓██ █▄        ▒██ █░░░██░▒▓█  ▄ ░█░ █ ░█ ▒██░█▀  ▒██   ██░░ ▓██▓ ░
  ▒██▒ ░ ▒██▒ █▄ ██▓    ▒▀█░  ░██░░▒████▒░░██▒██▓ ░▓█  ▀█▓░ ████▓▒░  ▒██▒ ░
  ▒ ░░   ▒ ▒▒ ▓▒ ▒▓▒    ░ ▐░  ░▓  ░░ ▒░ ░░ ▓░▒ ▒  ░▒▓███▀▒░ ▒░▒░▒░   ▒ ░░
    ░    ░ ░▒ ▒░ ░▒     ░ ░░   ▒ ░ ░ ░  ░  ▒ ░ ░  ▒░▒   ░   ░ ▒ ▒░     ░
  ░      ░ ░░ ░  ░        ░░   ▒ ░   ░     ░   ░   ░    ░ ░ ░ ░ ▒    ░
         ░  ░     ░        ░   ░     ░  ░    ░     ░          ░ ░
                  ░       ░                             ░
"""

GRADIENT = [
    (168, 85, 255), (200, 75, 235), (225, 65, 200),
    (245, 50, 155), (255, 40, 110), (255, 30, 85), (255, 26, 78),
]


def grad_at(t):
    t = max(0.0, min(1.0, t))
    n = len(GRADIENT) - 1
    pos = t * n
    lo = int(pos)
    hi = min(lo + 1, n)
    f = pos - lo
    a, b = GRADIENT[lo], GRADIENT[hi]
    return (
        int(a[0] + (b[0] - a[0]) * f),
        int(a[1] + (b[1] - a[1]) * f),
        int(a[2] + (b[2] - a[2]) * f),
    )


def draw_banner():
    lines = BANNER.strip("\n").splitlines()
    n = len(lines)
    for i, line in enumerate(lines):
        t = i / max(1, n - 1)
        r, g, b = grad_at(t)
        print(f"\033[38;2;{r};{g};{b}m{line}\033[0m")
    return n


def shimmer_loop(text, stop_event, row, col):
    w = len(text)
    pos = -8
    base = (168, 85, 255)
    hi = (255, 220, 255)
    while not stop_event.is_set():
        line = ""
        for i, c in enumerate(text):
            d = abs(i - pos)
            bright = 0.0 if d >= 6 else 1.0 - d / 6.0
            r = int(base[0] + (hi[0] - base[0]) * bright)
            g = int(base[1] + (hi[1] - base[1]) * bright)
            b = int(base[2] + (hi[2] - base[2]) * bright)
            line += f"\033[38;2;{r};{g};{b}m{c}"
        line += "\033[0m"
        sys.stdout.write("\033[s")
        sys.stdout.write(f"\033[{row};{col}H\033[K{line}")
        sys.stdout.write("\033[u")
        sys.stdout.flush()
        pos += 1
        if pos > w + 8:
            pos = -8
        time.sleep(0.04)


ANDROID_MODELS = [
    ("SM-S928B", "samsung", "14", 34),
    ("Pixel 8", "google", "14", 34),
    ("Pixel 8 Pro", "google", "15", 35),
    ("Redmi Note 13", "xiaomi", "14", 34),
    ("POCO F5", "xiaomi", "13", 33),
    ("OnePlus 12", "oneplus", "14", 34),
    ("OPPO Find X6", "oppo", "13", 33),
    ("vivo X90", "vivo", "13", 33),
    ("Nothing Phone (2)", "nothing", "13", 33),
    ("Honor 90", "honor", "13", 33),
]

IOS_MODELS = [
    ("iPhone15,3", "apple", "17.2", 170200),
    ("iPhone15,2", "apple", "17.0", 170000),
    ("iPhone14,8", "apple", "16.6", 160600),
    ("iPhone14,5", "apple", "17.0", 170000),
]


def rand_digits(n):
    return "".join(random.choice(string.digits) for _ in range(n))


def rand_hex(n):
    return "".join(random.choice("0123456789abcdef") for _ in range(n))


def rand_uuid():
    return f"{rand_hex(8)}-{rand_hex(4)}-{rand_hex(4)}-{rand_hex(4)}-{rand_hex(12)}"


class Device:
    def __init__(self):
        if random.randint(0, 3) == 0:
            m, b, osv, osapi = random.choice(IOS_MODELS)
            self.platform = "ios"
            self.channel = "appstore"
            self.ua = f"Trill/300804 (iOS {osv})"
        else:
            m, b, osv, osapi = random.choice(ANDROID_MODELS)
            self.platform = "android"
            self.channel = "googleplay"
            self.ua = (
                f"com.ss.android.ugc.trill/300804 "
                f"(Linux; U; Android {osv}; en_US; {m}; "
                f"Build/RP1A.200720.012; Cronet/58.0.2991.0)"
            )
        self.device_id = rand_digits(19)
        self.install_id = rand_digits(19)
        self.device_type = m
        self.device_brand = b
        self.os_version = osv
        self.os_api = osapi
        self.cdid = rand_uuid() + rand_digits(6)
        self.openudid = rand_hex(20)


class Stats:
    def __init__(self):
        self.sent = 0
        self.failed = 0
        self.errors = 0
        self.lock = threading.Lock()

    def inc(self, field):
        with self.lock:
            setattr(self, field, getattr(self, field) + 1)

    def snap(self):
        with self.lock:
            return self.sent, self.failed, self.errors


class Sender:
    def __init__(self, conc=50):
        self.session = requests.Session()
        adapter = HTTPAdapter(
            pool_connections=max(10, conc * 2),
            pool_maxsize=max(20, conc * 2),
        )
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        self.version_code = "2023705030"
        if HAS_FORGE:
            try:
                self.version_code = str(version_code_for(VERSION_NAME))
            except Exception:
                pass
        self.last_status = None
        self.last_body = None
        self.last_url = None
        self.last_headers_sent = None

    def _params(self, d):
        return (
            f"aid=1180&app_name=trill&device_platform=android"
            f"&device_id={d.device_id}&iid={d.install_id}"
            f"&device_type={d.device_type}&device_brand={d.device_brand}"
            f"&os_version={d.os_version}&os_api={d.os_api}"
            f"&channel={d.channel}"
            f"&version_code={self.version_code}&version_name={VERSION_NAME}"
            f"&manifest_version_code={self.version_code}"
            f"&update_version_code={self.version_code}0"
        )

    def _body(self, vid, delta_field):
        return (
            f"item_id={vid}&{delta_field}=1&digg_delta=0"
            f"&share_delta=0&aweme_type=0"
        )

    def send(self, vid, d, stats, delta_field="play_delta"):
        params = self._params(d)
        body = self._body(vid, delta_field)

        headers = {
            "User-Agent": d.ua,
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "X-SS-REQ-TICKET": str(int(time.time() * 1000)),
        }

        if HAS_FORGE:
            try:
                profile = DeviceProfile(
                    device_id=d.device_id,
                    install_id=d.install_id,
                    device_type=d.device_type,
                    device_brand=d.device_brand,
                    os_version=d.os_version,
                    os_api=d.os_api,
                    channel=d.channel,
                    app_name="trill",
                    aid=1180,
                )
                forged = TikTokSigner.generate_headers(
                    params=params, data=body, profile=profile,
                )
                headers.update(forged)
            except Exception:
                headers["X-Gorgon"] = "0404c00b0405f78c0f72957ee83f764555c0e375c2c04b1d570f"
                headers["X-Khronos"] = str(int(time.time()))
        else:
            headers["X-Gorgon"] = "0404c00b0405f78c0f72957ee83f764555c0e375c2c04b1d570f"
            headers["X-Khronos"] = str(int(time.time()))

        url = f"{ENDPOINT}?{params}"

        try:
            r = self.session.post(url, data=body, headers=headers, timeout=DEADLINE)
            self.last_status = r.status_code
            self.last_body = r.text[:2000]
            self.last_url = url
            self.last_headers_sent = headers
            if r.status_code == 200:
                stats.inc("sent")
            elif r.status_code == 429:
                stats.inc("failed")
                time.sleep(0.5)
            else:
                stats.inc("failed")
        except requests.Timeout:
            self.last_status = -1
            self.last_body = "TIMEOUT"
            stats.inc("failed")
        except Exception as e:
            self.last_status = -2
            self.last_body = f"EXCEPTION: {e}"
            stats.inc("errors")


def resolve_vid(link):
    link = link.strip()
    if re.fullmatch(r"\d{10,30}", link):
        return link
    if "tiktok.com/" not in link:
        raise ValueError("not a tiktok link")
    m = VIDEO_RE.search(link)
    if m:
        return m.group(1)
    r = requests.get(
        link, allow_redirects=True, timeout=10,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    m = VIDEO_RE.search(str(r.url))
    if m:
        return m.group(1)
    raise ValueError("couldnt find id")


def run_bot(vid, target, conc, delta_field):
    stop = threading.Event()
    stats = Stats()
    sender = Sender(conc)
    start = time.time()
    threads = []

    def worker():
        while not stop.is_set():
            if stats.sent >= target:
                return
            d = Device()
            sender.send(vid, d, stats, delta_field)

    for _ in range(conc):
        t = threading.Thread(target=worker, daemon=True)
        t.start()
        threads.append(t)

    last_print = time.time()
    try:
        while stats.sent < target and not stop.is_set():
            time.sleep(0.1)
            if time.time() - last_print >= 0.3:
                last_print = time.time()
                s, f, e = stats.snap()
                elapsed = time.time() - start
                rate = s / elapsed if elapsed else 0
                print(
                    f"\r  {C.GREEN}sent: {s}/{target}{C.RESET} "
                    f"{C.PURPLE}rate: {rate:.0f}/s{C.RESET} "
                    f"{C.RED}fail: {f}{C.RESET} "
                    f"{C.DIM}err: {e}{C.RESET}  ",
                    end="", flush=True,
                )
                if all(not t.is_alive() for t in threads):
                    break
    except KeyboardInterrupt:
        pass

    stop.set()
    for t in threads:
        t.join(timeout=0.5)

    s, f, e = stats.snap()
    elapsed = time.time() - start
    rate = s / elapsed if elapsed else 0
    print(
        f"\r  {C.GREEN}sent: {s}/{target}{C.RESET} "
        f"{C.PURPLE}rate: {rate:.0f}/s{C.RESET} "
        f"{C.RED}fail: {f}{C.RESET} "
        f"{C.DIM}err: {e}{C.RESET}  "
    )
    return s


def show_menu_and_wait():
    n = draw_banner()
    print()
    shimmer_row = n + 2
    print(" " * 20 + "\033[38;2;168;85;255m@downasher\033[0m")
    print()
    print(f"  {C.WHT}[1]{C.RESET} {C.PURPLE}TikTok Viewer{C.RESET}")
    print(f"  {C.WHT}[2]{C.RESET} {C.PURPLE}TikTok Sharer{C.RESET}")
    print(f"  {C.WHT}[3]{C.RESET} {C.PURPLE}Exit{C.RESET}")
    print()
    sys.stdout.write(f"  {C.PINK}[?]{C.RESET} {C.WHT}select:{C.RESET} ")
    sys.stdout.flush()

    stop = threading.Event()
    t = threading.Thread(
        target=shimmer_loop,
        args=("@downasher", stop, shimmer_row, 21),
        daemon=True,
    )
    t.start()
    try:
        choice = input().strip()
    finally:
        stop.set()
        t.join(timeout=1)
    return choice


def run_device_gen():
    fn = input("  [?] file name: ").strip()
    if not fn:
        print(f"  {C.RED}[!] empty{C.RESET}")
        return
    try:
        amount = int(input("  [?] how many: ").strip())
    except ValueError:
        print(f"  {C.RED}[!] invalid number{C.RESET}")
        return

    out_dir = Path("saved devices")
    out_dir.mkdir(exist_ok=True)
    fp = out_dir / fn
    print(f"  [*] saving -> {fp}")

    with fp.open("w", encoding="utf-8") as f:
        for i in range(amount):
            d = Device()
            f.write(json.dumps({
                "device_id": d.device_id,
                "iid": d.install_id,
                "device_type": d.device_type,
                "device_brand": d.device_brand,
                "cdid": d.cdid,
                "openudid": d.openudid,
                "os_version": d.os_version,
                "version_code": "300804",
                "version_name": "3.0.1.0",
                "update_version_code": "300804",
                "manifest_version_code": "3008040",
                "aid": "1180",
                "channel": d.channel,
                "app_name": "trill",
                "user_agent": d.ua,
                "platform": d.platform,
            }) + "\n")
            if (i + 1) % 50 == 0 or i + 1 == amount:
                print(f"\r  generating: {i + 1}/{amount}", end="")

    print(f"\n  {C.GREEN}[+] done — {amount} devices{C.RESET}")


def clear():
    os.system("cls" if os.name == "nt" else "clear")


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "gen":
        run_device_gen()
        return

    threading.Timer(0.4, lambda: webbrowser.open(DISCORD_URL)).start()

    while True:
        clear()
        try:
            choice = show_menu_and_wait()
        except KeyboardInterrupt:
            print(f"\n  {C.RED}bye{C.RESET}")
            return

        if choice == "1":
            u = input(f"  {C.PINK}[?]{C.RESET} url/id: ").strip()
            try:
                vid = resolve_vid(u)
                print(f"  {C.GREEN}[+]{C.RESET} id: {vid}")
            except Exception as e:
                print(f"  {C.RED}[!]{C.RESET} {e}")
                input("  enter...")
                continue

            v = input(f"  {C.PINK}[?]{C.RESET} views: ").strip()
            try:
                target = int(v)
            except ValueError:
                print(f"  {C.RED}[!] invalid number{C.RESET}")
                input("  enter...")
                continue

            c = input(f"  {C.PINK}[?]{C.RESET} concurrency (50): ").strip() or "50"
            try:
                conc = max(1, min(500, int(c)))
            except ValueError:
                conc = 50

            mode = "forge" if HAS_FORGE else "legacy"
            print(f"  {C.DIM}[*] mode: {mode}{C.RESET}")
            print(f"  {C.DIM}[*] views pueden tardar hasta 48h{C.RESET}\n")

            sent = run_bot(vid, target, conc, "play_delta")
            print(f"\n  {C.GREEN}[+]{C.RESET} done — {sent} sent")
            input("  enter...")

        elif choice == "2":
            u = input(f"  {C.PINK}[?]{C.RESET} url/id: ").strip()
            try:
                vid = resolve_vid(u)
                print(f"  {C.GREEN}[+]{C.RESET} id: {vid}")
            except Exception as e:
                print(f"  {C.RED}[!]{C.RESET} {e}")
                input("  enter...")
                continue

            c = input(f"  {C.PINK}[?]{C.RESET} concurrency (50): ").strip() or "50"
            try:
                conc = max(1, min(500, int(c)))
            except ValueError:
                conc = 50

            mode = "forge" if HAS_FORGE else "legacy"
            print(f"  {C.DIM}[*] mode: {mode} — ctrl+c to stop{C.RESET}")
            try:
                run_bot(vid, 10**9, conc, "share_delta")
            except KeyboardInterrupt:
                print(f"\n  {C.GREEN}[+]{C.RESET} stopped")

        elif choice == "3":
            print(f"  {C.DIM}bye{C.RESET}")
            return
        else:
            print(f"  {C.RED}[!] invalid option{C.RESET}")
            time.sleep(1)


# ─────────────────────────────────────────────────────────────
#  Web bridge — lo que server.py importa. El CLI de arriba sigue igual.
# ─────────────────────────────────────────────────────────────

def get_banner() -> str:
    return BANNER.strip("\n")


def generate_devices(amount: int) -> list:
    amount = max(1, min(5000, int(amount)))
    out = []
    for _ in range(amount):
        d = Device()
        out.append({
            "device_id": d.device_id,
            "iid": d.install_id,
            "device_type": d.device_type,
            "device_brand": d.device_brand,
            "cdid": d.cdid,
            "openudid": d.openudid,
            "os_version": d.os_version,
            "version_code": "300804",
            "version_name": "3.0.1.0",
            "update_version_code": "300804",
            "manifest_version_code": "3008040",
            "aid": "1180",
            "channel": d.channel,
            "app_name": "trill",
            "user_agent": d.ua,
            "platform": d.platform,
        })
    return out


def probe_request(vid: str, delta_field: str = "play_delta") -> dict:
    sender = Sender(1)
    d = Device()
    stats = Stats()
    sender.send(vid, d, stats, delta_field)

    body = sender.last_body or ""
    ok = False
    try:
        import json as _json
        data = _json.loads(body)
        ok = data.get("status_code") == 0
    except Exception:
        ok = ('"status_code":0' in body) or ('"status_code": 0' in body)

    return {
        "vid": vid,
        "delta_field": delta_field,
        "status": sender.last_status,
        "ok_status_code_0": ok,
        "body_preview": body,
        "url": sender.last_url,
        "headers_sent": sender.last_headers_sent,
        "forge": HAS_FORGE,
        "device": {
            "device_id": d.device_id,
            "iid": d.install_id,
            "device_type": d.device_type,
            "os_version": d.os_version,
            "ua": d.ua,
            "channel": d.channel,
        },
    }


class Job:
    def __init__(self, vid, target, conc, delta_field):
        self.vid = vid
        self.target = target
        self.conc = conc
        self.delta_field = delta_field
        self.stats = Stats()
        self.stop = threading.Event()
        self.started = time.time()
        self.finished = False
        self.error = None
        self._threads = []

    def snapshot(self):
        s, f, e = self.stats.snap()
        elapsed = time.time() - self.started
        return {
            "vid": self.vid,
            "target": self.target,
            "sent": s,
            "failed": f,
            "errors": e,
            "elapsed": round(elapsed, 1),
            "rate": round(s / elapsed, 1) if elapsed else 0,
            "mode": "forge" if HAS_FORGE else "legacy",
            "finished": self.finished,
            "error": self.error,
        }


def start_job(vid, target, conc, delta_field):
    job = Job(vid, target, conc, delta_field)
    sender = Sender(conc)

    def worker():
        while not job.stop.is_set():
            if job.stats.sent >= target:
                return
            d = Device()
            sender.send(vid, d, job.stats, delta_field)

    for _ in range(conc):
        t = threading.Thread(target=worker, daemon=True)
        t.start()
        job._threads.append(t)

    def monitor():
        while not job.stop.is_set():
            s, _, _ = job.stats.snap()
            if s >= target:
                break
            if all(not t.is_alive() for t in job._threads):
                break
            time.sleep(0.2)
        job.stop.set()
        for t in job._threads:
            t.join(timeout=0.5)
        job.finished = True

    threading.Thread(target=monitor, daemon=True).start()
    return job


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n  {C.RED}stopped{C.RESET}")
