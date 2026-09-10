import os
import winreg
import psutil
from collections import namedtuple

def get_drives():
    return [p.device for p in psutil.disk_partitions() if p.fstype]

def get_uninstall_records():
    records = []
    hives_keys = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall")
    ]
    
    for hive, subkey in hives_keys:
        try:
            with winreg.OpenKey(hive, subkey, 0, winreg.KEY_READ) as key:
                num_subkeys, _, _ = winreg.QueryInfoKey(key)
                for i in range(num_subkeys):
                    try:
                        app_key_name = winreg.EnumKey(key, i)
                        with winreg.OpenKey(key, app_key_name) as app_key:
                            try:
                                display_name, _ = winreg.QueryValueEx(app_key, "DisplayName")
                                try:
                                    install_location, _ = winreg.QueryValueEx(app_key, "InstallLocation")
                                except OSError:
                                    install_location = ""
                                try:
                                    publisher, _ = winreg.QueryValueEx(app_key, "Publisher")
                                except OSError:
                                    publisher = ""
                                try:
                                    display_icon, _ = winreg.QueryValueEx(app_key, "DisplayIcon")
                                except OSError:
                                    display_icon = ""
                                    
                                records.append({
                                    "display_name": display_name,
                                    "install_location": install_location,
                                    "publisher": publisher,
                                    "display_icon": display_icon
                                })
                            except OSError:
                                pass
                    except OSError:
                        pass
        except OSError:
            pass
    return records

def test():
    records = get_uninstall_records()
    print(f"Uninstall records: {len(records)}")
    
if __name__ == "__main__":
    test()
    print("Drives:", get_drives())
