"""Install a local copy of the skill. Standard-library charting is available offline."""
import argparse
import datetime
import os
from pathlib import Path
import shutil
import subprocess
import sys
import venv

NAME = 'tennis-match-analysis'
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--root',type=Path,default=Path.home()/'.agents'/'skills')
p.add_argument('--upgrade',action='store_true',help='Back up and replace an installed skill')
p.add_argument('--video',action='store_true',help='Install optional video dependencies in a private environment')
p.add_argument('--offline',type=Path,help='Local wheel directory for --video')
args = p.parse_args()
if sys.version_info < (3,10):
    sys.exit('Python 3.10 or later required.')
src = Path(__file__).resolve().parent/NAME
root = args.root.expanduser().resolve()
dest = root/NAME
if dest.is_symlink() or src == dest.resolve() or dest.resolve().is_relative_to(src):
    sys.exit('Choose a separate installation directory.')
if dest.exists() and (not args.upgrade or not (dest/'SKILL.md').is_file()):
    sys.exit('Already exists. Review first, then run --upgrade to back up and replace.')
if root == Path.home()/'.agents'/'skills':
    legacy = Path(os.getenv('CODEX_HOME',Path.home()/'.codex'))/'skills'/NAME
    if (legacy/'SKILL.md').exists() and legacy.resolve()!=dest.resolve():
        sys.exit(f'Found {legacy}. Choose --root "{legacy.parent}" and --upgrade after review.')
if not (src/'SKILL.md').is_file() or src.is_symlink() or any(f.is_symlink() for f in src.rglob('*')):
    sys.exit('Extract the complete release archive before installing.')
root.mkdir(exist_ok=True,parents=True)
backup = None
if dest.exists():
    backup = root.parent/'skill-backups'/(NAME+'-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    backup.parent.mkdir(exist_ok=True,parents=True)
    dest.rename(backup)
    print('Backup',backup)
try:
    shutil.copytree(src,dest,ignore=shutil.ignore_patterns('.venv','__pycache__','*.pyc','.DS_Store'))
    py = sys.executable
    env = os.environ.copy()
    for k in ['PYTHONHOME','PYTHONPATH','VIRTUAL_ENV']:
        env.pop(k,None)
    if args.video:
        v = dest/'.venv'
        venv.EnvBuilder(with_pip=True).create(v)
        py = str(v/('Scripts/python.exe' if os.name=='nt' else 'bin/python'))
        cmd = [py,'-m','pip','install','--only-binary=:all:']
        if args.offline:
            cmd.extend(['--no-index','--find-links',str(args.offline.resolve())])
        subprocess.run(cmd+['-r',str(dest/'requirements.txt')],env=env,check=True)
        subprocess.run([py,'-c','import cv2,numpy'],env=env,check=True)
    subprocess.run([py,'-B','-m','unittest','discover','-s',str(dest/'scripts'),'-p','test_*.py'],env=env,check=True)
except BaseException:
    if dest.exists():
        shutil.rmtree(dest)
    if backup:
        backup.rename(dest)
    raise
print('Installed',dest)
