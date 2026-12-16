"""Explicit Windows commands for JARVIS. No shell commands from model output."""
import ctypes
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import quote_plus
import webbrowser

APPS={'notepad':'notepad.exe','calculator':'calc.exe','file explorer':'explorer.exe','explorer':'explorer.exe','paint':'mspaint.exe','task manager':'taskmgr.exe','settings':'ms-settings:'}
SITES={'youtube':'https://www.youtube.com/','google':'https://www.google.com/','gmail':'https://mail.google.com/','chatgpt':'https://chatgpt.com/','browser':'https://www.google.com/'}
FOLDERS={'downloads':'Downloads','documents':'Documents','desktop':'Desktop','pictures':'Pictures','videos':'Videos','music':'Music'}
KEYS={'volume up':0xAF,'increase volume':0xAF,'volume down':0xAE,'decrease volume':0xAE,'mute':0xAD,'mute volume':0xAD,'play music':0xB3,'pause music':0xB3,'play or pause':0xB3,'next track':0xB0,'previous track':0xB1}
HOTKEYS={'press enter':(0x0D,),'press escape':(0x1B,),'press space':(0x20,), 'press tab':(0x09,), 'press backspace':(0x08,), 'copy':(0x11,0x43),'paste':(0x11,0x56),'select all':(0x11,0x41)}

def parse_command(text):
    text=text.strip()
    text=re.sub(r'^(?:hey\s+)?jarvis[,\s]+','',text,flags=re.I).strip()
    cleaned=re.sub(r'[.!?]+$','',text).strip()
    lower=cleaned.lower()
    if lower in {'help controls','what can you control','show commands'}: return ('help',None)
    if lower == 'open file': return ('file_picker', None)
    if lower == 'open folder': return ('folder_picker', None)
    if lower in KEYS: return ('media',lower)
    if lower in HOTKEYS: return ('hotkey',lower)
    typed=re.fullmatch(r'type text\s+(.+)',cleaned,re.I)
    if typed: return ('type',typed.group(1))
    found=re.fullmatch(r'(?:search|google|search google for)\s+(.+)',cleaned,re.I)
    if found:
        query=found.group(1)
        query=re.sub(r'^google\s+for\s+', '',query,flags=re.I)
        return ('search',query)
    found=re.fullmatch(r'(?:open|launch)\s+(.+?)(?:\s+folder)?',lower)
    if found:
        target=found.group(1).strip()
        if target in APPS: return ('app',target)
        if target in SITES: return ('site',target)
        if target in FOLDERS: return ('folder',target)
        if target in {'chrome','google chrome','microsoft edge','edge'}: return ('browser_app',target)
        return ('unsupported',target)
    return None

def _windows():
    if sys.platform != 'win32': raise RuntimeError('PC commands require Windows.')

def send_keys(keys):
    _windows()
    user32=ctypes.windll.user32
    for key in keys: user32.keybd_event(key,0,0,0)
    for key in reversed(keys): user32.keybd_event(key,0,2,0)

def execute(command):
    kind,value=command
    if kind=='help':
        return 'Try open Notepad, open Downloads, open YouTube, search cats, volume up, mute, or pause music. Say copy or press Enter, then focus the target window.'
    if kind=='unsupported':
        return f'I cannot open {value} yet. Say show commands to see supported controls.'
    if kind=='site':
        if not webbrowser.open(SITES[value]): raise RuntimeError('Could not open your browser.')
        return f'Opening {value}.'
    if kind=='search':
        if not webbrowser.open('https://www.google.com/search?q='+quote_plus(value)): raise RuntimeError('Could not open your browser.')
        return f'Searching Google for {value}.'
    _windows()
    if kind=='folder':
        folder=Path.home()/FOLDERS[value]
        if not folder.exists(): raise RuntimeError(f'The {value} folder was not found at {folder}.')
        os.startfile(str(folder)); return f'Opening {value}.'
    if kind=='app':
        target=APPS[value]
        if target.startswith('ms-'): os.startfile(target)
        else: subprocess.Popen([target])
        return f'Opening {value}.'
    if kind=='browser_app':
        name='msedge.exe' if value in {'edge','microsoft edge'} else 'chrome.exe'
        path=shutil.which(name)
        if not path:
            import winreg
            key_name=r'SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths' + chr(92) + name
            for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
                try:
                    with winreg.OpenKey(hive,key_name) as key:
                        path=winreg.QueryValue(key,None)
                    if path: break
                except OSError:
                    continue
        if not path: raise RuntimeError(f'{value} was not found on this PC.')
        subprocess.Popen([path])
        return f'Opening {value}.'
    if kind=='media':
        send_keys((KEYS[value],)); return f'Done: {value}.'
    if kind=='hotkey':
        send_keys(HOTKEYS[value]); return f'Done: {value}.'
    raise ValueError('Unknown command')
