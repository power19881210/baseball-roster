import os, sys, uuid, json, re, subprocess, shutil
from xml.sax.saxutils import quoteattr as qa

NS = uuid.UUID('6b1d5a7e-3c2f-4f44-9d1e-5a0c9e2b7f31')   # fixed namespace for this toolbox
tokens = {}
def T(s):
    """ascii placeholder for any string; real value restored after wixl"""
    if all(ord(c) < 128 for c in s): return s
    k = 'QZ%04dQZ' % (len(tokens) + 1); tokens[k] = s; return k

def is83(n):
    if n.upper() != n and False: pass
    m = re.fullmatch(r'[A-Za-z0-9_\-$~!#%&@^]{1,8}(\.[A-Za-z0-9_\-$~!#%&@^]{1,3})?', n)
    return bool(m)

class Short:
    def __init__(s): s.used = {}
    def __call__(s, scope, name, ext_keep=True):
        if is83(name): return name
        base, ext = os.path.splitext(name)
        b = re.sub(r'[^A-Za-z0-9]', '', base).upper()[:6] or 'F'
        e = re.sub(r'[^A-Za-z0-9]', '', ext).upper()[:3]
        u = s.used.setdefault(scope, set()); i = 1
        while True:
            cand = (b[:8 - len(str(i)) - 1] + '~' + str(i)) + ('.' + e if e else '')
            if cand not in u: u.add(cand); return cand + '|' + name
            i += 1
short = Short()

def guid(prog, what): return '{' + str(uuid.uuid5(NS, prog + '/' + what)).upper() + '}'

def build(spec, outdir):
    tokens.clear(); short.used.clear()
    P = spec['id']; reg = spec['regroot']
    cid = [0]
    comps = []; post = []
    def comp_id(): cid[0] += 1; return 'C%03d' % cid[0]
    # walk source dir
    src = spec['src']
    files_by_dir = {}
    for root, ds, fs in os.walk(src):
        ds.sort(); rel = os.path.relpath(root, src); rel = '' if rel == '.' else rel
        files_by_dir[rel] = sorted(f for f in fs if f not in spec.get('exclude', []))
    fid = [0]
    def dir_xml(rel, depth):
        out = []
        ind = '  ' * depth
        c = comp_id(); comps.append(c)
        out.append(f'{ind}<Component Id="{c}" Guid="{guid(P, "dir:" + rel)}">')
        for f in files_by_dir[rel]:
            fid[0] += 1; fk = 'F%04d' % fid[0]
            nm = short('d:' + rel, f)
            out.append(f'{ind}  <File Id={qa(spec.get("fileids", {}).get(os.path.join(rel, f), fk))} Name={qa(T(nm))} Source={qa(os.path.join(src, rel, f))}/>')
        out.append(f'{ind}  <RegistryValue Root="HKCU" Key={qa(T("Software\\" + reg + "\\Components"))} Name="{c}" Type="integer" Value="1" KeyPath="yes"/>')
        out.append(f'{ind}  <RemoveFolder Id="RF{c}" On="uninstall"/>')
        if rel == '':
            out += [ind + '  ' + l for l in spec['main_extra']()]
        out.append(f'{ind}</Component>')
        subs = sorted(d for d in files_by_dir if d and os.path.dirname(d) == rel)
        for i, d in enumerate(subs):
            did = 'D%03d' % (len(comps) + 100 + i)
            did = 'D' + uuid.uuid5(NS, P + '/d/' + d).hex[:12].upper()
            out.append(f'{ind}<Directory Id="{did}" Name={qa(T(short("dir:" + rel, os.path.basename(d))))}>')
            out += dir_xml(d, depth + 1)
            out.append(f'{ind}</Directory>')
        return out
    body = dir_xml('', 5)
    start = []
    if spec.get('startdir'):
        c = comp_id(); comps.append(c)
        start = [f'<Directory Id="StartDir" Name={qa(T(short("start", spec["startdir"])))}>',
                 f'  <Component Id="{c}" Guid="{guid(P, "startdir")}">',
                 f'    <RegistryValue Root="HKCU" Key={qa(T("Software\\" + reg + "\\Components"))} Name="{c}" Type="integer" Value="1" KeyPath="yes"/>',
                 f'    <RemoveFolder Id="RFStart" On="uninstall"/>',
                 '  </Component>', '</Directory>']
        spec['_startcomp'] = c
    props = {'ARPPRODUCTICON': 'AppIcon', 'ARPURLINFOABOUT': spec['url'], 'ARPHELPLINK': spec['url'],
             'ARPCONTACT': 'yuhungcareu@gmail.com', 'ARPNOMODIFY': '1', 'ARPNOREPAIR': '1',
             'ALLUSERS': '2', 'MSIINSTALLPERUSER': '1'}
    prop_xml = '\n    '.join(f'<Property Id="{k}" Value={qa(T(v))}/>' for k, v in props.items())
    kill = ' '.join(f'/IM {qa(T(x))[1:-1]}' if False else '' for x in [])
    killcmd = '"[SystemFolder]taskkill.exe" /F ' + ' '.join('/IM "%s"' % e for e in spec['kill'])
    wxs = f'''<?xml version="1.0" encoding="utf-8"?>
<Wix xmlns="http://schemas.microsoft.com/wix/2006/wi">
  <Product Id="*" Name={qa(T(spec["name"]))} Language="1028" Version="{spec["version"]}"
           Manufacturer="Fuxing Elementary School, Pingtung" UpgradeCode="{guid(P, "upgrade")}">
    <Package InstallerVersion="500" Compressed="yes" InstallScope="perUser"
             Description="{spec["en"]} Setup" Manufacturer="ZH_MAKER" Comments="Free for teachers, non-profit"/>
    <MajorUpgrade AllowSameVersionUpgrades="yes" DowngradeErrorMessage={qa(T("已經安裝了更新的版本。"))}/>
    <Media Id="1" Cabinet="app.cab" EmbedCab="yes" CompressionLevel="high"/>
    <Icon Id="AppIcon" SourceFile={qa(spec["icon"])}/>
    {prop_xml}
    <CustomAction Id="CloseApp" Directory="SystemFolder" ExeCommand={qa(T(killcmd))} Execute="immediate" Return="ignore"/>
    <InstallExecuteSequence><Custom Action="CloseApp" Before="InstallValidate"/></InstallExecuteSequence>
    <Directory Id="TARGETDIR" Name="SourceDir">
      <Directory Id="SystemFolder"/>
      <Directory Id="DesktopFolder"/>
      <Directory Id="ProgramMenuFolder">
{chr(10).join("        " + l for l in start)}
      </Directory>
      <Directory Id="LocalAppDataFolder">
        <Directory Id="ProgramsDir" Name="Programs">
          <Directory Id="INSTALLDIR" Name={qa(T(short("progs", spec["dirname"])))}>
{chr(10).join(body)}
          </Directory>
        </Directory>
      </Directory>
    </Directory>
    <Feature Id="Main" Title={qa(T(spec["name"]))} Level="1">
{chr(10).join(f'      <ComponentRef Id="{c}"/>' for c in comps)}
    </Feature>
  </Product>
</Wix>
'''
    os.makedirs(outdir, exist_ok=True)
    wx = os.path.join(outdir, spec['msi'].replace('.msi', '.wxs'))
    open(wx, 'w', encoding='utf-8').write(wxs)
    json.dump(tokens, open(wx + '.tokens.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return wx, dict(tokens)
