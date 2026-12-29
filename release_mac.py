"""Build and validate a Developer ID release for the current Mac architecture."""
import os
import platform
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def run(*args):
    subprocess.run(args, check=True)


def main():
    os.chdir(Path(__file__).resolve().parent)
    arch = {'arm64': 'Apple-Silicon', 'x86_64': 'Intel'}[platform.machine()]
    profile = os.environ.get('CLIPFIT_NOTARY_PROFILE', 'ClipFit')
    listing = subprocess.check_output(
        ['security', 'find-identity', '-v', '-p', 'codesigning'], text=True)
    ids = re.findall(r'([A-Fa-f0-9]{40}) "Developer ID Application:', listing)
    if not ids:
        sys.exit('Falta un certificado Developer ID Application válido con su clave privada.')
    identity = os.environ.get('CLIPFIT_SIGN_ID', ids[0] if len(ids) == 1 else '')
    if identity not in ids:
        sys.exit('Selecciona el SHA-1 de la identidad con CLIPFIT_SIGN_ID.')
    os.environ['CLIPFIT_SIGN_ID'] = identity
    subprocess.run(['xcrun', 'notarytool', 'history', '--keychain-profile', profile],
                   stdout=subprocess.DEVNULL, check=True)
    run(sys.executable, 'build.py')
    app = Path('dist/ClipFit.app')
    run('codesign', '--verify', '--deep', '--strict', '--verbose=2', app)
    target = app.parent / f'ClipFit-Mac-{arch}.zip'
    with tempfile.TemporaryDirectory(dir=app.parent) as tmp:
        archive = Path(tmp) / 'ClipFit.zip'
        run('ditto', '-c', '-k', '--keepParent', app, archive)
        run('xcrun', 'notarytool', 'submit', archive, '--keychain-profile', profile, '--wait')
        run('xcrun', 'stapler', 'staple', app)
        archive.unlink()
        run('ditto', '-c', '-k', '--keepParent', app, archive)
        extracted = Path(tmp) / 'check'
        run('ditto', '-x', '-k', archive, extracted)
        result = extracted / app.name
        run('xcrun', 'stapler', 'validate', result)
        run('codesign', '--verify', '--deep', '--strict', result)
        run('spctl', '--assess', '--type', 'execute', '--verbose=4', result)
        archive.replace(target)
    print('Paquete verificado:', target)


if __name__ == '__main__':
    main()
