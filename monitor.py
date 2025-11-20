import time
import csv
import os
from datetime import datetime
import psutil
import platform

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
    """Cross-platform activity monitor."""
    
    def __init__(self):
        self.system = SYSTEM
        if self.system == "Linux" and HAS_X11:
            self.ewmh = EWMH()
            self.display = Xlib.display.Display()
        
    def get_active_window_linux(self):
        """Get active window on Linux using X11."""
        if not HAS_X11:
            return "Unknown", "Unknown"
        
        try:
            # Get active window
            window = self.ewmh.getActiveWindow()
            if window:
                # Get window title
                window_name = window.get_wm_name() or "Unknown"
                
                # Get window class (application name)
                wm_class = window.get_wm_class()
                app_name = wm_class[1] if wm_class and len(wm_class) > 1 else wm_class[0] if wm_class else "Unknown"
                
                return app_name, window_name
        except Exception as e:
            pass
        
        return "Unknown", "Unknown"
    
    def get_active_window_windows(self):
        """Get active window on Windows."""
        if not HAS_WINDOW_TRACKING:
            return "Unknown", "Unknown"
        
        try:
            active_window = gw.getActiveWindow()
            if active_window:
                title = active_window.title
                app_name = title.split(" - ")[-1] if " - " in title else "Unknown"
                return app_name, title
        except Exception as e:
            pass
        
        return "Unknown", "Unknown"
    
    def get_active_window_macos(self):
        """Get active window on macOS."""
        if not HAS_MACOS:
            return "Unknown", "Unknown"
        
        try:
            # Get active application
            active_app = NSWorkspace.sharedWorkspace().activeApplication()
            app_name = active_app['NSApplicationName']
            
            # Get window info
            windows = CGWindowListCopyWindowInfo(kCGWindowListOptionOnScreenOnly, kCGNullWindowID)
            for window in windows:
                if window.get('kCGWindowOwnerName') == app_name:
                    window_title = window.get('kCGWindowName', 'Unknown')
                    return app_name, window_title
            
            return app_name, "Unknown"
        except Exception as e:
            pass
        
        return "Unknown", "Unknown"
    
    def get_active_window(self):
        """Get active window for current platform."""
        if self.system == "Linux":
            return self.get_active_window_linux()
        elif self.system == "Windows":
            return self.get_active_window_windows()
        elif self.system == "Darwin":
            return self.get_active_window_macos()
        else:
            return self.get_fallback_process()
    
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

def log_activity(app, window_title, duration):
    """Append activity to CSV log file."""
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    
    with open(LOG_FILE, 'a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        writer.writerow([timestamp, app, window_title, duration])

def main():
    print("=" * 60)
    print("🔍 ACTIVITY MONITOR")
    print("=" * 60)
    print(f"\nSystem: {SYSTEM}")
    print(f"Logging to: {LOG_FILE}")
    print(f"Interval: {INTERVAL} seconds")
    
    # Check monitoring capabilities
    if SYSTEM == "Linux":
        if HAS_X11:
            print("✓ Using X11 window tracking")
        else:
            print("⚠ X11 not available - using fallback process monitoring")
            print("  For better tracking, install: pip install python-xlib ewmh")
    elif SYSTEM == "Windows":
        if HAS_WINDOW_TRACKING:
            print("✓ Using Windows window tracking")
        else:
            print("⚠ pygetwindow not available - using fallback")
    elif SYSTEM == "Darwin":
        if HAS_MACOS:
            print("✓ Using macOS window tracking")
        else:
            print("⚠ PyObjC not available - using fallback")
    
    print("\nPress Ctrl+C to stop\n")
    print("=" * 60)
    
    # Ensure log directory exists
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    
    # Create header if file doesn't exist
    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['timestamp', 'app', 'window_title', 'duration'])
    
    # Initialize monitor
    monitor = ActivityMonitor()
    
    try:
        while True:
            # Get active window info
            app, window_title = monitor.get_active_window()
            
            # Clean up strings
            app = str(app).strip()[:100]  # Limit length
            window_title = str(window_title).strip()[:200]
            
            # Log the activity
            log_activity(app, window_title, INTERVAL)
            
            # Display
            timestamp = datetime.now().strftime('%H:%M:%S')
            print(f"[{timestamp}] {app:20s} | {window_title[:50]}")
            
            # Wait for next interval
            time.sleep(INTERVAL)
            
    except KeyboardInterrupt:
        print("\n" + "=" * 60)
        print("✓ Monitor stopped")
        print("=" * 60)
        
        # Show log location
        if os.path.exists(LOG_FILE):
            file_size = os.path.getsize(LOG_FILE) / 1024
            print(f"\nLogs saved to: {LOG_FILE}")
            print(f"File size: {file_size:.1f} KB")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nTrying fallback process monitoring...")
        
        # Try with fallback
        try:
            while True:
                app, window_title = monitor.get_fallback_process()
                log_activity(app, window_title, INTERVAL)
                timestamp = datetime.now().strftime('%H:%M:%S')
                print(f"[{timestamp}] {app:20s} | {window_title[:50]}")
                time.sleep(INTERVAL)
        except KeyboardInterrupt:
            print("\n✓ Monitor stopped")

if __name__ == "__main__":
    main()