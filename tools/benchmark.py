"""Loopback HTTP benchmark in a disposable database using the original bank."""
import concurrent.futures
import ctypes
import http.cookiejar
import json
import os
import platform
import socket
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from bank import normalize_source,audit_bank
from exam import install_bank

def memory(pid):
    if os.name!='nt':return None
    from ctypes import wintypes
    class Counters(ctypes.Structure):
        _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(n,ctypes.c_size_t) for n in ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage','PrivateUsage')]
    kernel=ctypes.WinDLL('kernel32',use_last_error=True);psapi=ctypes.WinDLL('psapi',use_last_error=True)
    kernel.OpenProcess.restype=wintypes.HANDLE;kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
    kernel.CloseHandle.argtypes=[wintypes.HANDLE]
    psapi.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD]
    handle=kernel.OpenProcess(0x1000|0x10,False,pid)
    if not handle:return None
    try:
        values=Counters();values.cb=ctypes.sizeof(values)
        if not psapi.GetProcessMemoryInfo(handle,ctypes.byref(values),values.cb):return None
        return dict(working_set_mb=round(values.WorkingSetSize/1048576,2),private_mb=round(values.PrivateUsage/1048576,2))
    finally:kernel.CloseHandle(handle)

def memory_tree(pid):
    """Include the real interpreter child of Windows' venv redirector."""
    if os.name!='nt':return None
    from ctypes import wintypes
    class Entry(ctypes.Structure):
        _fields_=[('dwSize',wintypes.DWORD),('cntUsage',wintypes.DWORD),('th32ProcessID',wintypes.DWORD),
            ('th32DefaultHeapID',ctypes.c_size_t),('th32ModuleID',wintypes.DWORD),('cntThreads',wintypes.DWORD),
            ('th32ParentProcessID',wintypes.DWORD),('pcPriClassBase',wintypes.LONG),('dwFlags',wintypes.DWORD),('szExeFile',wintypes.WCHAR*260)]
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.CreateToolhelp32Snapshot.restype=wintypes.HANDLE
    kernel.Process32FirstW.argtypes=[wintypes.HANDLE,ctypes.POINTER(Entry)]
    kernel.Process32NextW.argtypes=[wintypes.HANDLE,ctypes.POINTER(Entry)]
    kernel.CloseHandle.argtypes=[wintypes.HANDLE]
    snapshot=kernel.CreateToolhelp32Snapshot(2,0);entry=Entry();entry.dwSize=ctypes.sizeof(entry);parents={}
    try:
        ok=kernel.Process32FirstW(snapshot,ctypes.byref(entry))
        while ok:
            parents[entry.th32ProcessID]=entry.th32ParentProcessID
            ok=kernel.Process32NextW(snapshot,ctypes.byref(entry))
    finally:kernel.CloseHandle(snapshot)
    selected={pid}
    while True:
        expanded=selected|{child for child,parent in parents.items() if parent in selected}
        if expanded==selected:break
        selected=expanded
    values=[memory(p) for p in selected];values=[v for v in values if v]
    return dict(processes=len(values),working_set_mb=round(sum(v['working_set_mb'] for v in values),2),private_mb=round(sum(v['private_mb'] for v in values),2))

def run():
    source=ROOT/'private/sources/Bank_Latihan_SKD_450.json'
    questions,_=audit_bank(normalize_source(json.loads(source.read_text(encoding='utf-8-sig'))))
    with tempfile.TemporaryDirectory() as temporary:
        private=Path(temporary);install_bank(private/'skd.sqlite3','original-benchmark',questions,{})
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        process=subprocess.Popen([sys.executable,str(ROOT/'app.py'),'--port',str(port),'--private-dir',str(private)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        base=f'http://127.0.0.1:{port}'
        def client():
            opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
            auth=json.load(opener.open(base+'/api/auth',timeout=5))
            def request(path,method='GET',data=None):
                headers={'X-CSRF-Token':auth['csrf'],'Origin':base,'Content-Type':'application/json'}
                req=urllib.request.Request(base+path,data=json.dumps(data).encode() if data is not None else None,method=method,headers=headers)
                start=time.perf_counter()
                with opener.open(req,timeout=10) as response:value=json.load(response)
                return value,(time.perf_counter()-start)*1000
            return request
        try:
            for _ in range(100):
                try:first=client();break
                except (OSError,urllib.error.URLError):
                    if process.poll() is not None:raise RuntimeError('Server berhenti sebelum uji dimulai.')
                    time.sleep(.05)
            else:raise RuntimeError('Server tidak siap.')
            idle=memory_tree(process.pid)
            def worker(number):
                request=client();gets=[];saves=[]
                request('/api/participant','POST',dict(name=f'Peserta {number+1}'))
                session,_=request('/api/sessions','POST',dict(mode='short',timer_enabled=False));sid=session['id']
                for i in range(60):
                    ordinal=number*20+i%20;revision=i//20
                    _,elapsed=request(f'/api/sessions/{sid}');gets.append(elapsed)
                    _,elapsed=request(f'/api/sessions/{sid}/answers/{ordinal}','PATCH',dict(selected_option_id=session['questions'][ordinal]['options'][0]['id'],flagged=False,expected_revision=revision,mutation_id=f'bench-{number}-{i}'))
                    saves.append(elapsed)
                return gets,saves
            with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:runs=list(pool.map(worker,range(3)))
            def stats(values):
                values=sorted(values);return dict(n=len(values),p50_ms=round(statistics.median(values),2),p95_ms=round(values[int(.95*(len(values)-1))],2),maximum_ms=round(max(values),2))
            return dict(environment=platform.platform(),python=platform.python_version(),processor=platform.processor(),users=3,network='loopback HTTP, same PC; NOT physical LAN',
                idle_memory=idle,loaded_memory=memory_tree(process.pid),get_session=stats([v for run in runs for v in run[0]]),save=stats([v for run in runs for v in run[1]]),
                frontend_bytes=sum(p.stat().st_size for p in (ROOT/'static').iterdir() if p.is_file()))
        finally:
            process.terminate();process.wait(timeout=10)

if __name__=='__main__':
    result=run();output=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'docs/benchmark.json'
    output.write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2))
