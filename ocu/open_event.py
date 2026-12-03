#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
import subprocess
import sys
from typing import Optional

from ocu.prefs import prefs


def should_open_google_meet_app(url: Optional[str]) -> bool:
    """
    Return True if the given URL is a Google Meet URL,
    and the user prefers to open it in the native app;
    return False otherwise
    """
    if not url:
        return False

    is_google_url = bool(re.search(r"https://(meet\.google\.com)", url))
    if not is_google_url:
        return False

    # Check if the user prefers to open Google Meet URLs in the native app
    return prefs["use_direct_gmeet"]


def get_chrome_app_id(app_name: str) -> Optional[str]:
    """
    Return the Chrome web app ID if the given application is a Chrome-installed
    web app (bundle ID com.google.Chrome.app.<id>); return None otherwise
    """
    try:
        bundle_id = subprocess.run(
            ["osascript", "-e", f'id of app "{app_name}"'],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    prefix = "com.google.Chrome.app."
    if bundle_id.startswith(prefix):
        return bundle_id[len(prefix) :]
    return None


def open_url_with_native_app(url: str, app_name: str) -> None:
    """
    Open the given URL with the specified native application using macOS open command
    """
    # Chrome-installed web apps ignore URLs passed via `open -a` and load their
    # start page instead, so launch the web app through Chrome with the URL as
    # the launch target
    chrome_app_id = get_chrome_app_id(app_name)
    if chrome_app_id:
        try:
            subprocess.run(
                [
                    "open",
                    "-na",
                    "Google Chrome",
                    "--args",
                    f"--app-id={chrome_app_id}",
                    f"--app-launch-url-for-shortcuts-menu-item={url}",
                ],
                check=True,
            )
            return
        except subprocess.CalledProcessError as e:
            print(f"Failed to open URL in Chrome web app: {e}", file=sys.stderr)
    try:
        subprocess.run(["open", "-a", app_name, url], check=True)
    except subprocess.CalledProcessError as e:
        print(f"Failed to open URL with {app_name}: {e}", file=sys.stderr)
        # Fallback to default browser
        open_url_no_app(url)
    except FileNotFoundError:
        print(
            f"Application {app_name} not found, opening with default browser",
            file=sys.stderr,
        )
        # Fallback to default browser
        open_url_no_app(url)


def open_url_no_app(url: str) -> None:
    """
    Open the given URL with the default browser/application
    """
    try:
        subprocess.run(["open", url], check=True)
    except subprocess.CalledProcessError as e:
        print(f"Failed to open URL: {e}", file=sys.stderr)
        sys.exit(1)


def main() -> None:
    # Get the conference URL from command line arguments
    if len(sys.argv) < 2:
        print("Usage: open-event.py <conference_url>", file=sys.stderr)
        sys.exit(1)

    conference_url = sys.argv[1]

    try:
        # Check if this is a Google Meet URL and user prefers native app
        # Note: Zoom and Teams URLs are already converted to native protocols
        # (zoommtg:// and msteams://) by the Event class when preferences are enabled,
        # so they automatically open in native apps. Google Meet doesn't have a
        # custom protocol, so we need special handling with the -a flag.

        open_google_meet = should_open_google_meet_app(conference_url)
        if open_google_meet:
            print(
                f"Opening Google Meet URL in Desktop app: {conference_url}",
                file=sys.stderr,
            )

            # Get the configured Google Meet app name (default: "Google Meet")
            gmeet_app_name = prefs["gmeet_app_name"] or "Google Meet"
            open_url_with_native_app(conference_url, gmeet_app_name)
        else:
            print(
                f"Opening conference URL: {conference_url}",
                file=sys.stderr,
            )
            # For all other URLs (including Zoom/Teams with native protocols,
            # or when native app preference is disabled), open with default handler
            open_url_no_app(conference_url)

    except Exception as error:
        print(f"Error processing conference URL: {error}", file=sys.stderr)
        # Fallback to default browser
        open_url_no_app(conference_url)


if __name__ == "__main__":
    main()
