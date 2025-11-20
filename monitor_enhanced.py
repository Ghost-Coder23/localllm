import time
import csv
import os
from datetime import datetime
import psutil
import platform
import subprocess
import re

# Platform-specific imports
SYSTEM = platform.system()

if SYSTEM == "Linux":
    try:
        from ewmh import EWMH
        import Xlib.display
        HAS_X11 = True
    except ImportError:
        print("Linux detected but python-xlib/ewmh not installed.")
        print("Install with: pip install python-xlib ewmh")
        HAS_X11 = False
elif SYSTEM == "Windows":
    try:
        import pygetwindow as gw
        HAS_WINDOW_TRACKING = True
    except ImportError:
        HAS_WINDOW_TRACKING = False
elif SYSTEM == "Darwin":  # macOS
    try:
        from AppKit import NSWorkspace
        from Quartz import CGWindowListCopyWindowInfo, kCGWindowListOptionOnScreenOnly, kCGNullWindowID
        HAS_MACOS = True
    except ImportError:
        print("macOS detected but PyObjC not installed.")
        print("Install with: pip install pyobjc-framework-Quartz")
        HAS_MACOS = False

LOG_FILE = "user_history/activity_log.csv"
INTERVAL = 60  # Log every 60 seconds

class ActivityMonitor:
    """Cross-platform activity monitor with content extraction."""

    def __init__(self):
        self.system = SYSTEM
        if self.system == "Linux" and HAS_X11:
            self.ewmh = EWMH()
            self.display = Xlib.display.Display()

    def extract_content_linux(self, app, window_title):
        """Extract content from active window on Linux."""
        content = ""

        try:
            # For browsers - try to get URL
            if app.lower() in ['firefox', 'chrome', 'chromium', 'opera', 'brave']:
                # Try xdotool or xprop to get URL
                try:
                    # Get window ID
                    result = subprocess.run(['xdotool', 'getactivewindow'],
                                          capture_output=True, text=True, timeout=2)
                    if result.returncode == 0:
                        window_id = result.stdout.strip()
                        # Try to get URL from browser
                        if 'chrome' in app.lower():
                            # Chrome stores URL in window title often
                            url_match = re.search(r'https?://[^\s]+', window_title)
                            if url_match:
                                content = f"URL: {url_match.group()}"
                        elif 'firefox' in app.lower():
                            # Firefox sometimes shows URL in title
                            url_match = re.search(r'https?://[^\s]+', window_title)
                            if url_match:
                                content = f"URL: {url_match.group()}"
                except (subprocess.TimeoutExpired, FileNotFoundError):
                    pass

            # For video players - try to get video title
            elif app.lower() in ['vlc', 'mpv', 'mplayer', 'totem']:
                # Video players often show filename in title
                if ' - ' in window_title:
                    parts = window_title.split(' - ')
                    if len(parts) > 1:
                        content = f"Video: {parts[0].strip()}"

            # For text editors - filename is usually in title
            elif app.lower() in ['code', 'vscode', 'gedit', 'kate', 'mousepad']:
                # Extract filename from title
                if ' - ' in window_title:
                    filename = window_title.split(' - ')[0].strip()
                    content = f"File: {filename}"
                elif window_title.endswith(('.py', '.js', '.html', '.css', '.txt', '.md')):
                    content = f"File: {window_title}"

            # For terminals - try to get current command/directory
            elif app.lower() in ['terminal', 'konsole', 'gnome-terminal', 'xfce4-terminal']:
                try:
                    # Get current working directory from terminal
                    result = subprocess.run(['pwd'], capture_output=True, text=True,
                                          cwd=os.path.expanduser('~'), timeout=1)
                    if result.returncode == 0:
                        content = f"Directory: {result.stdout.strip()}"
                except (subprocess.TimeoutExpired, FileNotFoundError):
                    pass

        except Exception as e:
            pass

        return content

    def extract_content_windows(self, app, window_title):
        """Extract content from active window on Windows."""
        content = ""

        try:
            # Similar logic for Windows browsers
            if app.lower() in ['chrome', 'firefox', 'edge', 'opera']:
                url_match = re.search(r'https?://[^\s]+', window_title)
                if url_match:
                    content = f"URL: {url_match.group()}"

            # Video players
            elif app.lower() in ['vlc', 'mpc', 'potplayer', 'wmplayer']:
                if ' - ' in window_title:
                    parts = window_title.split(' - ')
                    content = f"Video: {parts[0].strip()}"

            # Text editors
            elif app.lower() in ['code', 'notepad', 'wordpad', 'notepad++']:
                if ' - ' in window_title:
                    filename = window_title.split(' - ')[0].strip()
                    content = f"File: {filename}"

        except Exception as e:
            pass

        return content

    def extract_content_macos(self, app, window_title):
        """Extract content from active window on macOS."""
        content = ""

        try:
            # Similar logic for macOS
            if app.lower() in ['safari', 'chrome', 'firefox']:
                url_match = re.search(r'https?://[^\s]+', window_title)
                if url_match:
                    content = f"URL: {url_match.group()}"

            # Video players
            elif app.lower() in ['vlc', 'quicktime', 'iina']:
                if ' - ' in window_title:
                    parts = window_title.split(' - ')
                    content = f"Video: {parts[0].strip()}"

            # Text editors
            elif app.lower() in ['code', 'textedit', 'sublime text']:
                if ' - ' in window_title:
                    filename = window_title.split(' - ')[0].strip()
                    content = f"File: {filename}"

        except Exception as e:
            pass

        return content

    def extract_content(self, app, window_title):
        """Extract content based on platform."""
        if self.system == "Linux":
            return self.extract_content_linux(app, window_title)
        elif self.system == "Windows":
            return self.extract_content_windows(app, window_title)
        elif self.system == "Darwin":
            return self.extract_content_macos(app, window_title)
        return ""

    def get_active_window_linux(self):
        """Get active window on Linux using X11."""
        if not HAS_X11:
            return "Unknown", "Unknown", ""

        try:
            # Get active window
            window = self.ewmh.getActiveWindow()
            if window:
                # Get window title
                window_name = window.get_wm_name() or "Unknown"

                # Get window class (application name)
                wm_class = window.get_wm_class()
                app_name = wm_class[1] if wm_class and len(wm_class) > 1 else wm_class[0] if wm_class else "Unknown"

                # Extract content
                content = self.extract_content(app_name, window_name)

                return app_name, window_name, content
        except Exception as e:
            pass

        return "Unknown", "Unknown", ""

    def get_active_window_windows(self):
        """Get active window on Windows."""
        if not HAS_WINDOW_TRACKING:
            return "Unknown", "Unknown", ""

        try:
            active_window = gw.getActiveWindow()
            if active_window:
                title = active_window.title
                app_name = title.split(" - ")[-1] if " - " in title else "Unknown"
                content = self.extract_content(app_name, title)
                return app_name, title, content
        except Exception as e:
            pass

        return "Unknown", "Unknown", ""

    def get_active_window_macos(self):
        """Get active window on macOS."""
        if not HAS_MACOS:
            return "Unknown", "Unknown", ""

        try:
            # Get active application
            active_app = NSWorkspace.sharedWorkspace().activeApplication()
            app_name = active_app['NSApplicationName']

            # Get window info
            windows = CGWindowListCopyWindowInfo(kCGWindowListOptionOnScreenOnly, kCGNullWindowID)
            for window in windows:
                if window.get('kCGWindowOwnerName') == app_name:
                    window_title = window.get('kCGWindowName', 'Unknown')
                    content = self.extract_content(app_name, window_title)
                    return app_name, window_title, content

            return app_name, "Unknown", ""
        except Exception as e:
            pass

        return "Unknown", "Unknown", ""

    def get_active_window(self):
        """Get active window for current platform."""
        if self.system == "Linux":
            return self.get_active_window_linux()
        elif self.system == "Windows":
            return self.get_active_window_windows()
        elif self.system == "Darwin":
            return self.get_active_window_macos()
        else:
            app, title = self.get_fallback_process()
            content = self.extract_content(app, title)
            return app, title, content

    def get_fallback_process(self):
        """Fallback to process monitoring if window tracking unavailable."""
        try:
            # Get processes sorted by CPU usage
            processes = []
            for p in psutil.process_iter(['name', 'cpu_percent']):
                try:
                    processes.append((p.info['name'], p.info['cpu_percent']))
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass

            if processes:
                # Get process with highest CPU usage (likely active)
                processes.sort(key=lambda x: x[1], reverse=True)
                app_name = processes[0][0]
                return app_name, f"Active Process: {app_name}"
        except:
            pass

        return "Unknown", "Unknown"

def log_activity(app, window_title, duration, content=""):
    """Append activity to CSV log file."""
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

    with open(LOG_FILE, 'a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        writer.writerow([timestamp, app, window_title, duration, content])

def main():
    print("=" * 80)
    print("🔍 ADVANCED ACTIVITY MONITOR (with content extraction)")
    print("=" * 80)
    print(f"\nSystem: {SYSTEM}")
    print(f"Logging to: {LOG_FILE}")
    print(f"Interval: {INTERVAL} seconds")

    # Privacy warning
    print("\n⚠️  PRIVACY NOTICE:")
    print("This enhanced monitor attempts to extract content information from your active windows.")
    print("This may include URLs, filenames, or other window content.")
    print("Please ensure you have permission to monitor this information.")
    print("Data is stored locally only.")

    # Check monitoring capabilities
    if SYSTEM == "Linux":
        if HAS_X11:
            print("✓ Using X11 window tracking with content extraction")
        else:
            print("⚠ X11 not available - using fallback process monitoring")
            print("  For better tracking, install: pip install python-xlib ewmh")
    elif SYSTEM == "Windows":
        if HAS_WINDOW_TRACKING:
            print("✓ Using Windows window tracking with content extraction")
        else:
            print("⚠ pygetwindow not available - using fallback")
    elif SYSTEM == "Darwin":
        if HAS_MACOS:
            print("✓ Using macOS window tracking with content extraction")
        else:
            print("⚠ PyObjC not available - using fallback")

    print("\nPress Ctrl+C to stop\n")
    print("=" * 80)

    # Ensure log directory exists
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

    # Create header if file doesn't exist
    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['timestamp', 'app', 'window_title', 'duration', 'content'])

    # Initialize monitor
    monitor = ActivityMonitor()

    try:
        while True:
            # Get active window info
            app, window_title, content = monitor.get_active_window()

            # Clean up strings
            app = str(app).strip()[:100]  # Limit length
            window_title = str(window_title).strip()[:200]
            content = str(content).strip()[:300]  # Limit content length

            # Log the activity
            log_activity(app, window_title, INTERVAL, content)

            # Display
            timestamp = datetime.now().strftime('%H:%M:%S')
            content_preview = content[:40] + "..." if len(content) > 40 else content
            print(f"[{timestamp}] {app:15s} | {window_title[:35]:35s} | {content_preview}")

            # Wait for next interval
            time.sleep(INTERVAL)

    except KeyboardInterrupt:
        print("\n" + "=" * 80)
        print("✓ Monitor stopped")
        print("=" * 80)

        # Show log location
        if os.path.exists(LOG_FILE):
            file_size = os.path.getsize(LOG_FILE) / 1024
            print(f"\nLogs saved to: {LOG_FILE}")
            print(f"File size: {file_size:.1f} KB")

            # Show sample of logged data
            try:
                import pandas as pd
                df = pd.read_csv(LOG_FILE)
                if len(df) > 0:
                    print(f"\nRecent entries ({min(3, len(df))}):")
                    for _, row in df.tail(3).iterrows():
                        content = str(row.get('content', ''))[:50]
                        print(f"  {row['app']}: {row['window_title'][:40]} | {content}")
            except ImportError:
                print("  (Install pandas to see sample entries)")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nTrying fallback process monitoring...")

        # Try with fallback
        try:
            while True:
                app, window_title = monitor.get_fallback_process()
                content = monitor.extract_content(app, window_title)
                log_activity(app, window_title, INTERVAL, content)
                timestamp = datetime.now().strftime('%H:%M:%S')
                content_preview = content[:40] + "..." if len(content) > 40 else content
                print(f"[{timestamp}] {app:15s} | {window_title[:35]:35s} | {content_preview}")
                time.sleep(INTERVAL)
        except KeyboardInterrupt:
            print("\n✓ Monitor stopped")

if __name__ == "__main__":
    main()
