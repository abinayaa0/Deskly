import os
import subprocess
import psutil
import platform
from typing import Dict, Any, List
import pyautogui
import time

class SystemTool:
    def __init__(self):
        self.safe_commands = [
            'echo', 'ls', 'dir', 'pwd', 'date', 'time', 'whoami',
            'uptime', 'df', 'free', 'ps', 'top', 'netstat', 'ifconfig',
            'ipconfig', 'ping', 'nslookup', 'traceroute', 'curl', 'wget'
        ]

    async def open_application(self, app_name: str = None, **kwargs) -> bool:
        """Open an application by name with robust alias handling"""
        # Normalize input
        name = app_name or kwargs.get('app') or kwargs.get('application') or kwargs.get('name')
        
        if not name:
            return False
            
        name = name.lower().strip()
        
        # Alias mapping
        ALIASES = {
            "paint": "mspaint",
            "calculator": "calc",
            "notepad": "notepad",
            "explorer": "explorer",
            "cmd": "cmd",
            "terminal": "wt", # Windows Terminal
            "spotify": "spotify",
            "discord": "discord",
            "code": "code",
            "vscode": "code",
            "chrome": "chrome"
        }
        
        target_app = ALIASES.get(name, name)

        try:
            system = platform.system().lower()

            if system == 'windows':
                # method 1: os.startfile (most robust for registered apps/shims)
                try:
                    os.startfile(target_app)
                    return True
                except OSError:
                    pass
                    
                # method 2: search in common directories
                search_dirs = [
                    os.environ.get('PROGRAMFILES', 'C:\\Program Files'),
                    os.environ.get('PROGRAMFILES(X86)', 'C:\\Program Files (x86)'),
                    os.environ.get('APPDATA'), # User AppData/Roaming
                    os.environ.get('LOCALAPPDATA') # User AppData/Local
                ]
                
                # Filter out None values
                search_dirs = [d for d in search_dirs if d and os.path.exists(d)]
                
                for search_dir in search_dirs:
                    for root, dirs, files in os.walk(search_dir):
                        # Optimization: Skip deep nested folders to save time? 
                        # For now, let's just walk.
                        for file in files:
                            if file.lower() == f"{target_app}.exe" or \
                               (target_app.lower() in file.lower() and file.endswith('.exe')):
                                
                                full_path = os.path.join(root, file)
                                try:
                                    os.startfile(full_path)
                                    return True
                                except OSError:
                                    continue
                                    
                # method 3: subprocess fallback (last resort)
                try:
                    subprocess.run(['start', target_app], shell=True, check=True)
                    return True
                except subprocess.CalledProcessError:
                    pass

            elif system == 'darwin':  # macOS
                subprocess.run(['open', '-a', target_app], check=True)
                return True

            elif system == 'linux':
                # Try to find in PATH
                try:
                    subprocess.run([target_app], check=True)
                    return True
                except FileNotFoundError:
                    # Try common locations
                    common_paths = ['/usr/bin', '/usr/local/bin', '/opt']
                    for path in common_paths:
                        for root, dirs, files in os.walk(path):
                            for file in files:
                                if target_app.lower() in file.lower():
                                    subprocess.run([os.path.join(root, file)], check=True)
                                    return True

            return False
        except Exception as e:
            print(f"Failed to open application {name}: {e}")
            return False

    async def get_system_info(self) -> Dict[str, Any]:
        """Get basic system information"""
        try:
            system = platform.system()
            info = {
                'system': system,
                'platform': platform.platform(),
                'processor': platform.processor(),
                'python_version': platform.python_version(),
            }

            # CPU and memory info
            info['cpu_percent'] = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            info['memory_percent'] = memory.percent
            info['memory_used_gb'] = round(memory.used / (1024**3), 2)
            info['memory_total_gb'] = round(memory.total / (1024**3), 2)

            # Battery info (if available)
            try:
                battery = psutil.sensors_battery()
                if battery:
                    info['battery_percent'] = battery.percent
                    info['battery_plugged'] = battery.power_plugged
            except:
                pass

            return info
        except Exception as e:
            return {'error': str(e)}

    async def execute_command(self, command: str) -> Dict[str, Any]:
        """Execute a safe system command"""
        try:
            # Basic safety check
            cmd_parts = command.split()
            if not cmd_parts:
                return {'error': 'Empty command'}

            base_cmd = cmd_parts[0].lower()

            # Check if command is in safe list
            if base_cmd not in self.safe_commands:
                return {'error': f'Command {base_cmd} is not allowed'}

            # Execute command with timeout
            result = subprocess.run(
                cmd_parts,
                capture_output=True,
                text=True,
                timeout=30,
                shell=False  # Prevent shell injection
            )

            return {
                'stdout': result.stdout,
                'stderr': result.stderr,
                'returncode': result.returncode,
                'success': result.returncode == 0
            }
        except subprocess.TimeoutExpired:
            return {'error': 'Command timed out'}
        except Exception as e:
            return {'error': str(e)}

    async def take_screenshot(self, filename: str = None) -> str:
        """Take a screenshot (requires pyautogui)"""
        try:
            if filename is None:
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                filename = f"screenshot_{timestamp}.png"

            screenshot = pyautogui.screenshot()
            screenshot.save(filename)

            return f"Screenshot saved as {filename}"
        except Exception as e:
            return f"Failed to take screenshot: {e}"

    async def get_running_processes(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get list of running processes"""
        try:
            processes = []
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                try:
                    info = proc.info
                    processes.append({
                        'pid': info['pid'],
                        'name': info['name'],
                        'cpu_percent': info['cpu_percent'],
                        'memory_percent': info['memory_percent']
                    })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue

            # Sort by CPU usage and limit
            processes.sort(key=lambda x: x['cpu_percent'], reverse=True)
            return processes[:limit]
        except Exception as e:
            return [{'error': str(e)}]

    async def kill_process(self, pid: int) -> bool:
        """Kill a process by PID (dangerous, use with caution)"""
        try:
            proc = psutil.Process(pid)
            proc.terminate()
            proc.wait(timeout=5)
            return True
        except Exception as e:
            print(f"Failed to kill process {pid}: {e}")
            return False
