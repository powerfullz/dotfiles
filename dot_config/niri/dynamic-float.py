"""Float Zen windows that receive their identifying title after opening."""

import json
import os
import re
import sys
from socket import AF_UNIX, SHUT_WR, socket


ZEN_WINDOW_TITLES = (
    re.compile(r"(?:^| — )(?:Zen 小窗|Little Zen)$"),
    re.compile(r"^(?:Extension:|扩展：) \(Bitwarden Password Manager\) - "),
)


def move_to_floating(socket_path, window_id):
    request = {"Action": {"MoveWindowToFloating": {"id": window_id}}}
    with socket(AF_UNIX) as connection, connection.makefile("rb") as replies:
        connection.connect(socket_path)
        connection.sendall(json.dumps(request).encode("utf-8") + b"\n")
        line = replies.readline()
        if not line:
            return False
        reply = json.loads(line)
        if reply.get("Ok") == "Handled":
            return True
        print(f"Could not float niri window {window_id}: {reply}", file=sys.stderr)
        return False


def watch_windows(socket_path):
    handled = set()
    with socket(AF_UNIX) as connection, connection.makefile("rb") as events:
        connection.connect(socket_path)
        connection.sendall(b'"EventStream"\n')
        reply = events.readline()
        if not reply or json.loads(reply).get("Ok") != "Handled":
            raise RuntimeError(f"Could not subscribe to niri events: {reply!r}")
        connection.shutdown(SHUT_WR)

        for line in events:
            event = json.loads(line)
            if changed := event.get("WindowOpenedOrChanged"):
                windows = (changed["window"],)
            elif changed := event.get("WindowsChanged"):
                windows = changed["windows"]
                handled.intersection_update(window["id"] for window in windows)
            elif closed := event.get("WindowClosed"):
                handled.discard(closed["id"])
                continue
            else:
                continue

            for window in windows:
                window_id = window["id"]
                if window_id in handled or window["app_id"] != "zen":
                    continue
                title = window["title"] or ""
                if not any(pattern.search(title) for pattern in ZEN_WINDOW_TITLES):
                    continue
                # Remember successful matches so manual tiling still works.
                if window["is_floating"] or move_to_floating(socket_path, window_id):
                    handled.add(window_id)


if __name__ == "__main__":
    watch_windows(os.environ["NIRI_SOCKET"])
