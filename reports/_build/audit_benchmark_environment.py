from pathlib import Path
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
import platform
import winreg

ROOT=Path(__file__).resolve().parents[2]
class MemoryStatus(ctypes.Structure):
    _fields_=[('dwLength',wintypes.DWORD),('dwMemoryLoad',wintypes.DWORD),('ullTotalPhys',ctypes.c_ulonglong),('ullAvailPhys',ctypes.c_ulonglong),('ullTotalPageFile',ctypes.c_ulonglong),('ullAvailPageFile',ctypes.c_ulonglong),('ullTotalVirtual',ctypes.c_ulonglong),('ullAvailVirtual',ctypes.c_ulonglong),('ullAvailExtendedVirtual',ctypes.c_ulonglong)]
s=MemoryStatus();s.dwLength=ctypes.sizeof(s)
if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)):raise ctypes.WinError()
key_path=r'HARDWARE\DESCRIPTION\System\CentralProcessor\0'
with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,key_path) as key:
    cpu={name:winreg.QueryValueEx(key,name)[0].strip() for name in ['ProcessorNameString','Identifier','VendorIdentifier']}
evidence=ROOT/'reports/_build/database_fusion_evidence.json'
payload=dict(platform=platform.platform(),python=platform.python_version(),logical_cpus=os.cpu_count(),cpu_registry=cpu,
             cpu_source='HKLM\\'+key_path,ram_physical_bytes=s.ullTotalPhys,ram_source='kernel32.GlobalMemoryStatusEx.ullTotalPhys',
             ram_physical_GiB=s.ullTotalPhys/(1024**3),benchmark_artifact='reports/_build/database_fusion_evidence.json',
             benchmark_artifact_sha256=hashlib.sha256(evidence.read_bytes()).hexdigest(),
             scope='Read-only hardware inventory on the same execution host; benchmark timing source remains database_fusion_evidence.benchmark; concurrent report work was active.')
(ROOT/'reports/_build/benchmark_environment.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(payload,ensure_ascii=False))
