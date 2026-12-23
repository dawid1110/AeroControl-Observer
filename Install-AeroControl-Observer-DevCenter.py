#!/usr/bin/env python3
"""One-time trusted bootstrap for AeroControl Observer Dev Center preview.2.
Download this exact installer with its matching ZIP. It embeds the ZIP digest.
Usage: python3 Install-AeroControl-Observer-DevCenter.py [--check | --rollback]
"""
import argparse, hashlib, json, os, subprocess, sys, tempfile, zipfile
from pathlib import Path
PACKAGE='AeroControl-Observer-DevCenter-preview.2.zip'
EXPECTED_SHA256='6689df13920ff9c397701573a3aaca61472e48b60281a8924bb491a09b6ea6d7'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path('/workspaces/observer-demo'))
    p.add_argument('--zip',type=Path,default=Path(__file__).resolve().with_name(PACKAGE))
    mode=p.add_mutually_exclusive_group();mode.add_argument('--check',action='store_true');mode.add_argument('--rollback',action='store_true')
    a=p.parse_args();os.umask(0o077);root=a.root.resolve();z=a.zip.resolve()
    if not z.is_file() or z.stat().st_size>64*1024**2:raise RuntimeError('Brak prawidłowej paczki ZIP obok instalatora.')
    with z.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
    if actual!=EXPECTED_SHA256:raise RuntimeError('SHA-256 ZIP nie odpowiada temu instalatorowi. Nic nie wdrożono.')
    if not root.is_dir() or not (root/'SHA256SUMS').is_file():raise RuntimeError('Brak instalacji bazowej Workspace Preview w katalogu '+str(root))
    if not a.check and (os.getenv('CODESPACES')!='true' or os.getenv('OBSERVER_ENV','development')=='production'):raise RuntimeError('Instalacja tylko w środowisku developerskim GitHub Codespaces.')
    print('SHA-256 zewnętrzny: OK',flush=True)
    with tempfile.TemporaryDirectory(prefix='observer-bootstrap-') as d:
        staging=Path(d)/'devkit';staging.mkdir()
        # Archive is already matched to the digest embedded in this separately delivered installer.
        with zipfile.ZipFile(z) as archive:
            for name in ('__init__.py','engine.py'):(staging/name).write_bytes(archive.read('devkit/'+name))
        sys.path.insert(0,d)
        from devkit.engine import Engine, Error, require, readj
        e=Engine(root)
        with e.lock():
            if a.rollback:
                require(input('Przywrócić kod i dane z kopii rollbacku? [tak/N]: ').strip().lower()=='tak','Anulowano');e.rollback();return
            info=e.inspect(z)
            print('Instalacja:',root,'\nWersja docelowa:',info['release']['version'],'\nZmieniane pliki:',len(info['changes']),'\nKonflikty:',json.dumps(info['conflicts'],ensure_ascii=False),flush=True)
            if a.check:return
            require(not info['conflicts'],'Konflikty lokalne; nic nie nadpisano')
            require(not e.port_busy() or bool(e.proc()),'Port 8092 jest zajęty przez stary launcher. Zatrzymaj radar Ctrl+C, nie zatrzymuj Codespace.')
            require(input('Wdrożyć tę zaufaną aktualizację z kopią, testami i rollbackiem? [tak/N]: ').strip().lower()=='tak','Anulowano')
            try:
                py=e.python();code,_=e.run([py,'-c','import fastapi, pydantic, uvicorn, httpx, pyproj, pywebpush'],log=False,timeout=30)
                if code:e.setup()
            except Error:e.setup()
            e.update(z,actual)
        if not (e.state/'auth.json').is_file():
            subprocess.run([sys.executable,'-m','devkit.cli','password'],cwd=root,check=True)
        subprocess.run([sys.executable,'-m','devkit.cli','center-start'],cwd=root,check=True)
        print('\nGotowe. W zakładce PORTS otwórz 8093 (Dev Center) oraz 8092 (radar), oba jako PRIVATE.\nJeśli hasło nie zostało zapisane, użyj /workspaces/observer-demo/dev password, a potem /workspaces/observer-demo/dev center-start.',flush=True)
if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as exc:print('BŁĄD:',str(exc),file=sys.stderr);sys.exit(1)
