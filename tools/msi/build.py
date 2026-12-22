#!/usr/bin/env python3
"""把 electron-builder 的程式資料夾包成「只裝給目前使用者」的 MSI。
用法：python3 build.py spec.json APP資料夾 版本(例如 1.8.1) 輸出.msi
需要：wixl、msibuild、msidump（Ubuntu 套件 wixl、msitools）"""
import sys, os, json, subprocess, shutil
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import gen, post
from gen import T, qa, short
spec_path, app, ver, out = sys.argv[1:5]
S = json.load(open(spec_path, encoding='utf-8'))
repo_root = os.path.dirname(os.path.dirname(here))
UNINST = 'Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\'
def sc(id_, dir_, name, target, desc=''):
    return f'<Shortcut Id="{id_}" Directory="{dir_}" Name={qa(T(short("sc:"+dir_, name)))} Target={qa(T("[INSTALLDIR]" + target))} WorkingDirectory="INSTALLDIR" Description={qa(T(desc))}/>'
def rv(key, name, val):
    return f'<RegistryValue Root="HKCU" Key={qa(T(key))} Name={qa(T(name))} Type="string" Value={qa(T(val))}/>'
exe = S['exe']; g = S['old_guid']
spec = dict(id=S['id'], msi=os.path.basename(out), name=S['name'], en=S['en'], version=ver, src=app,
    dirname=S['dirname'], regroot=S['regroot'], startdir=None, icon=os.path.join(repo_root, S['icon']), url=S['url'], kill=[exe],
    main_extra=lambda: [sc('ShDesk','DesktopFolder',S['name'],exe,S['desc']), sc('ShStart','ProgramMenuFolder',S['name'],exe,S['desc']),
                        rv('Software\\' + S['regroot'], 'InstallDir', '[INSTALLDIR]')])
sql = ["INSERT INTO `RemoveFile` (`FileKey`,`Component_`,`FileName`,`DirProperty`,`InstallMode`) VALUES ('OldUninst','C001','UNINST~1.EXE|Uninstall " + S['name'] + ".exe','INSTALLDIR',1)",
  "CREATE TABLE `RemoveRegistry` (`RemoveRegistry` CHAR(72) NOT NULL, `Root` SHORT NOT NULL, `Key` CHAR(255) NOT NULL LOCALIZABLE, `Name` CHAR(255) LOCALIZABLE, `Component_` CHAR(72) NOT NULL PRIMARY KEY `RemoveRegistry`)",
  f"INSERT INTO `RemoveRegistry` (`RemoveRegistry`,`Root`,`Key`,`Name`,`Component_`) VALUES ('OldArp',1,'{UNINST}{g}','-','C001')",
  f"INSERT INTO `RemoveRegistry` (`RemoveRegistry`,`Root`,`Key`,`Name`,`Component_`) VALUES ('OldKey',1,'Software\\{g}','-','C001')",
  "CREATE TABLE `MsiShortcutProperty` (`MsiShortcutProperty` CHAR(72) NOT NULL, `Shortcut_` CHAR(72) NOT NULL, `PropertyKey` CHAR(0) NOT NULL, `PropVariantValue` CHAR(0) NOT NULL PRIMARY KEY `MsiShortcutProperty`)",
  f"INSERT INTO `MsiShortcutProperty` (`MsiShortcutProperty`,`Shortcut_`,`PropertyKey`,`PropVariantValue`) VALUES ('AumDesk','ShDesk','System.AppUserModel.ID','{S['aumid']}')",
  f"INSERT INTO `MsiShortcutProperty` (`MsiShortcutProperty`,`Shortcut_`,`PropertyKey`,`PropVariantValue`) VALUES ('AumStart','ShStart','System.AppUserModel.ID','{S['aumid']}')",
  "UPDATE `Property` SET `Value`='屏東縣復興國小 張育宏' WHERE `Property`='Manufacturer'",
  f"INSERT INTO `CustomAction` (`Action`,`Type`,`Source`,`Target`) VALUES ('CloseApp',98,'SystemFolder','\"[SystemFolder]taskkill.exe\" /F /IM \"{exe}\"')"]
tmp = os.path.join(os.path.dirname(os.path.abspath(out)), '_msi_build'); os.makedirs(tmp, exist_ok=True)
wx, tok = gen.build(spec, tmp)
if os.path.exists(out): os.remove(out)
r = subprocess.run(['wixl', '-a', 'x64', '-o', out, wx], capture_output=True, text=True)
if r.returncode: sys.exit('wixl 失敗：' + r.stderr)
post.post(out, tok, sql)
print('完成', out, os.path.getsize(out))
