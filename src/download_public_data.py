"""Fetch the fixed source vintages into the ignored data/raw directory."""
import argparse
import hashlib
from pathlib import Path
import shutil
import tempfile
from urllib.request import Request, urlopen
from zipfile import ZipFile


SOURCES = {
    "PredictorLSretWide.csv": (
        "https://drive.usercontent.google.com/download?id=1ufpH-jAQL1OjqKblnsyU5-ozz_BVk99m&export=download&confirm=t",
        "5d4d5bf71b4856ceb979e88014f07b3964cf95244c73bd96539f2fa05f5c0fd2",
    ),
    "PredictorPortsFull.csv": (
        "https://drive.usercontent.google.com/download?id=1ukIv9tQ1yJLNSvI9blmiq0bJlPjHj5C3&export=download&confirm=t",
        "9a61c69bcd16e8745b305e7f40edc615674012b4289bcb5bb0fe1621f41691ca",
    ),
    "SignalDoc.csv": (
        "https://huggingface.co/datasets/OpenSourceAP/CrossSection/resolve/2022.03/SignalDoc.csv?download=true",
        "2cd2e6720b4956e7be2391b47fc5cffd80e68d2829aa3be86a3aa007ed6f1697",
    ),
    "JKP-replication.zip": (
        "https://www.dropbox.com/sh/wcrjok1qyxtrasi/AABZ90GDCUvIzDzijt8Qoo3ha?dl=1",
        None,
    ),
    "F-F_Research_Data_Factors_CSV.zip": (
        "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/Historical_Archives/08%202022%20Update/ftp/F-F_Research_Data_Factors_CSV.zip",
        "846a6d2330504803faf710c608ca17ea0d71abb51a3859595f7fa95d2874dfb0",
    ),
}
JKP_MEMBERS = {
    "Data/hml.csv": "f6b671a8b2a301db26b089bbad8e6d8682bb7ad6f491501b6dabb2537856a4f1",
    "Factor Details.xlsx": "21d313570153b9f6bff3417e9134cf22bf873c94e529ace381770ad194745ce7",
    "Data/market_returns.csv": "a15f849a920dfc4082d74bff862b0dd4f60b53560308f25a1fdc952382ad57e3",
}


def verify(path, name):
    _, expected = SOURCES[name]
    if expected:
        with path.open("rb") as handle:
            actual = hashlib.file_digest(handle, "sha256").hexdigest()
        if actual != expected:
            raise ValueError(f"{name}: SHA-256 was {actual}; expected {expected}")
    else:
        # Dropbox can repackage a folder. Pin data members instead of ZIP metadata.
        with ZipFile(path) as archive:
            for member, digest in JKP_MEMBERS.items():
                with archive.open(member) as handle:
                    if hashlib.file_digest(handle, "sha256").hexdigest() != digest:
                        raise ValueError(f"{name}: SHA-256 mismatch for {member}")


def download(directory):
    directory.mkdir(parents=True, exist_ok=True)
    for name, (url, _) in SOURCES.items():
        destination = directory / name
        if destination.exists():
            verify(destination, name)
            print(f"Verified cached {destination}")
            continue
        with tempfile.TemporaryDirectory(dir=directory) as temporary:
            candidate = Path(temporary) / name
            request = Request(url, headers={"User-Agent": "SOF-Case-Study/1.0"})
            with urlopen(request, timeout=90) as response, candidate.open("wb") as handle:
                shutil.copyfileobj(response, handle)
            verify(candidate, name)
            candidate.replace(destination)
        print(f"Downloaded and verified {destination}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    download(parser.parse_args().raw_dir)
