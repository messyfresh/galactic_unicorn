# Galactic Unicorn Sign (Pico 2W)

MicroPython script for the Pimoroni Galactic Unicorn that:
- Connects to Wi‑Fi
- Hosts a tiny HTTP server on port 80 with `GET /text?msg=Your+Message`
- Scrolls the current message across the LED matrix

## Files
- `main.py` — Wi‑Fi connect, HTTP handler, scrolling display loop
- `wifi_secrets.json` — Wi‑Fi credentials (not checked into git; auto-created if missing)

## Setup
1) Use the VS Code Pico extension to upload `main.py` to the board (root of the Pico filesystem).
2) Create `wifi_secrets.json` on the Pico filesystem with:
   ```json
   { "ssid": "YOUR_SSID", "password": "YOUR_PASSWORD" }
   ```
   - If the file is absent or invalid, `main.py` writes a placeholder on first run and logs a message to serial.
   - In VS Code you can use the **Toggle Mpy FS** button to view the Pico filesystem and create/edit the file.
3) Reset the board. Watch the serial monitor for the assigned IP address.

## Usage
- Set text: `GET http://<pico-ip>/text?msg=Hello+World`
- Root endpoint `/` returns current text and the IP address.

## Notes
- Hostname is set to `Galactic_Sign` when supported by firmware.
- Brightness, scroll speed, and port are configurable near the top of `main.py`.
