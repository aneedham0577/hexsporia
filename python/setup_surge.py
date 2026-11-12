"""Download the pinned official portable Surge XT release into the project."""
import hashlib
from pathlib import Path
import urllib.request
import zipfile

ROOT=Path(__file__).resolve().parents[1]
DIRECTORY=ROOT/'temp/audio/surge_xt'
FILENAME='surge-xt-win64-1.3.4-portable-install.zip'
URL='https://github.com/surge-synthesizer/releases-xt/releases/download/1.3.4/'+FILENAME
SHA256='a5f2376702ad218c0382640ed0c7b9ebb222ba2410a210879899c0f726859d8e'


def main():
    DIRECTORY.mkdir(parents=True,exist_ok=True)
    archive=DIRECTORY/FILENAME
    if not archive.exists():
        print('Downloading official Surge XT portable release (about 302 MB)',flush=True)
        urllib.request.urlretrieve(URL,archive)
    with archive.open('rb') as stream:actual=hashlib.file_digest(stream,'sha256').hexdigest()
    if actual!=SHA256:raise ValueError('Surge archive checksum does not match the pinned release')
    with zipfile.ZipFile(archive) as z:
        for member in z.infolist():
            if not (DIRECTORY/member.filename).resolve().is_relative_to(DIRECTORY.resolve()):
                raise ValueError('Unsafe archive path')
        z.extractall(DIRECTORY)
    (DIRECTORY/'Surge Synth Team/SurgeXTUserData').mkdir(exist_ok=True)
    print('Surge XT 1.3.4 ready; no system-wide installation required',flush=True)


if __name__=='__main__':main()
