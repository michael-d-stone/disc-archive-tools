# DVD ISO browser connection prototype

This experimental prototype checks whether a browser can read selected sectors
from a readable ISO on your computer. It uses Python 3 and has been exercised
on Debian 12. It serves the original bytes. DVD navigation and playback are
[planned](../../ROADMAP.md#sluttv-iso-playback--planned).

Run from the repository root, substituting the LAN IP of your computer:

```sh
python3 prototypes/dvd-browser/serve.py "/path/to/disc.iso" --bind 192.168.1.10
```

On an iPhone on the same network, open `http://192.168.1.10:8000/` in Safari
and tap **Test ISO connection**. The page requests two 2,048-byte sectors.
A successful result verifies byte-range access. The ISO 9660 signature is
reported when present. Use a trusted local network since the test endpoint
allows anyone who can reach it to read the selected ISO. Omit `--bind` to
test from the same computer at `http://127.0.0.1:8000/`.

Use `--port PORT` if port 8000 is already in use. The terminal shows the
running URL and HTTP request log. The source must be a readable regular file
with at least 17 sectors. Stop the foreground server with Ctrl-C. A connection
error calls for checking the printed bind address, port, and client network
access. A range failure calls for checking that the selected file is a complete
readable ISO. The server is a local experiment and allows reachable clients to
read the whole ISO.
