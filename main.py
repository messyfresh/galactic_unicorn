import network
import time
import uasyncio as asyncio
import ujson
from galactic import GalacticUnicorn
from picographics import PicoGraphics, DISPLAY_GALACTIC_UNICORN

WIFI_SSID = None
WIFI_PASSWORD = None
SECRETS_FILE = "wifi_secrets.json"
HOSTNAME = "Galactic_Sign"
HTTP_PORT = 80
BRIGHTNESS = 0.5
SCROLL_DELAY = 0.05  # seconds between scroll steps

galactic = GalacticUnicorn()
graphics = PicoGraphics(display=DISPLAY_GALACTIC_UNICORN)
graphics.set_font("bitmap8")
galactic.set_brightness(BRIGHTNESS)

WIDTH = GalacticUnicorn.WIDTH
HEIGHT = GalacticUnicorn.HEIGHT

message = "Dad's Man Cave"
message_width = graphics.measure_text(message, scale=1)
text_x = WIDTH

WHITE = graphics.create_pen(255, 255, 255)
BLACK = graphics.create_pen(0, 0, 0)

wlan = None


def percent_decode(value):
    """Tiny URL decoder that handles %XX and + for spaces."""
    result = ""
    i = 0
    while i < len(value):
        char = value[i]
        if char == "%" and i + 2 < len(value):
            try:
                result += chr(int(value[i + 1:i + 3], 16))
                i += 3
                continue
            except ValueError:
                pass
        elif char == "+":
            result += " "
            i += 1
            continue
        result += char
        i += 1
    return result


def parse_query(query):
    params = {}
    if not query:
        return params
    for part in query.split("&"):
        if "=" in part:
            key, value = part.split("=", 1)
        else:
            key, value = part, ""
        params[percent_decode(key)] = percent_decode(value)
    return params


def set_message(new_text):
    global message, message_width, text_x
    message = new_text if new_text else message
    message_width = graphics.measure_text(message, scale=1)
    text_x = WIDTH


def load_wifi_secrets():
    """Return (ssid, password); create template file if missing/invalid."""
    try:
        with open(SECRETS_FILE, "r") as f:
            data = ujson.load(f)
        ssid = data.get("ssid")
        password = data.get("password")
        if isinstance(ssid, str) and isinstance(password, str) and ssid and password:
            return ssid, password
        print("ssid/password missing or not strings in {}.".format(SECRETS_FILE))
    except (OSError, ValueError) as e:
        print("Problem reading {}: {}".format(SECRETS_FILE, e))
    except Exception as e:
        print("Unexpected error reading {}: {}".format(SECRETS_FILE, e))

    template = {"ssid": "CHANGE_ME", "password": "CHANGE_ME"}
    try:
        with open(SECRETS_FILE, "w") as f:
            ujson.dump(template, f)
    except OSError:
        print("Could not write {} for Wi-Fi secrets.".format(SECRETS_FILE))
    print("Edit {} to set ssid/password (keep them quoted), then reset.".format(SECRETS_FILE))
    return None, None


def connect_wifi():
    if not WIFI_SSID or not WIFI_PASSWORD:
        print("Wi-Fi credentials missing. Edit {} and reset.".format(SECRETS_FILE))
        return None

    # Set hostname where supported (before connect).
    if hasattr(network, "hostname"):
        try:
            network.hostname(HOSTNAME)
        except Exception as e:
            print("Could not set hostname via network.hostname: {}".format(e))

    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if hasattr(wlan, "config"):
        try:
            wlan.config(hostname=HOSTNAME)
        except Exception:
            # Ignore if not supported on this firmware.
            pass
    if not wlan.isconnected():
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        for _ in range(30):
            if wlan.isconnected():
                break
            time.sleep(1)
    return wlan


async def handle_client(reader, writer):
    global wlan
    try:
        request_line = await reader.readline()
        if not request_line:
            await writer.wait_closed()
            return

        parts = request_line.decode().strip().split()
        if len(parts) < 2:
            await writer.wait_closed()
            return

        method, path = parts[0], parts[1]

        # Discard headers
        while True:
            header = await reader.readline()
            if not header or header == b"\r\n":
                break

        status = "200 OK"
        body = ""

        if method != "GET":
            status = "405 Method Not Allowed"
            body = "Only GET is supported.\n"
        elif path.startswith("/text"):
            _, _, query = path.partition("?")
            params = parse_query(query)
            new_text = params.get("msg") or params.get("text")
            if new_text:
                set_message(new_text)
                body = "Text updated.\n"
            else:
                body = "Send GET /text?msg=Your+Message\n"
        else:
            ip = wlan.ifconfig()[0] if wlan and wlan.isconnected() else "disconnected"
            body = "Galactic Unicorn text server.\n"
            body += "Current: {}\n".format(message)
            body += "Set text: GET /text?msg=Your+Message\n"
            body += "IP: {}\n".format(ip)

        response = "HTTP/1.1 {}\r\nContent-Type: text/plain\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}".format(
            status, len(body), body
        )
        writer.write(response.encode())
        await writer.drain()
    finally:
        await writer.wait_closed()


async def scroll_text():
    global text_x
    y = (HEIGHT // 2) - 3  # shift text down one row
    while True:
        graphics.set_pen(BLACK)
        graphics.clear()
        graphics.set_pen(WHITE)
        graphics.text(message, int(text_x), y, -1, scale=1)
        galactic.update(graphics)

        text_x -= 1
        if text_x < -message_width:
            text_x = WIDTH

        await asyncio.sleep(SCROLL_DELAY)


async def main():
    global wlan, WIFI_SSID, WIFI_PASSWORD
    WIFI_SSID, WIFI_PASSWORD = load_wifi_secrets()

    if WIFI_SSID and WIFI_PASSWORD:
        wlan = connect_wifi()
        if wlan and wlan.isconnected():
            print("Connected to Wi-Fi. IP:", wlan.ifconfig()[0])
        else:
            print("Failed to connect to Wi-Fi. Check {}.".format(SECRETS_FILE))
    else:
        wlan = None

    asyncio.create_task(scroll_text())

    if wlan and wlan.isconnected():
        server = await asyncio.start_server(handle_client, "0.0.0.0", HTTP_PORT)
        print("HTTP server listening on port {}".format(HTTP_PORT))
    else:
        print("HTTP server not started (no Wi-Fi connection).")

    # Keep the event loop alive.
    while True:
        await asyncio.sleep(3600)


asyncio.run(main())
