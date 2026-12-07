#!/usr/bin/env python3
"""Deploy kurs-rbf frontend to nakiasuryanto.com/kurs-rbf/ via FTP."""
import ftplib
import os
import sys

HOST, USER = "145.79.14.194", "u705828172"
PASS_FILE = os.path.expanduser("~/.ssh/hostinger_ftp_pass")
WEB = "/domains/nakiasuryanto.com/public_html/kurs-rbf"


def connect():
    ftp = ftplib.FTP(HOST, timeout=60)
    ftp.login(USER, open(PASS_FILE).read().strip())
    return ftp


def rmtree(ftp, path):
    """Recursively delete an FTP directory."""
    pwd = ftp.pwd()
    try:
        ftp.cwd(path)
    except ftplib.error_perm:
        return
    for entry in ftp.nlst():
        name = entry.rstrip("/").rsplit("/", 1)[-1]
        if name in ("", ".", ".."):
            continue
        try:
            ftp.delete(name)
            print(f"  - {path}/{name}")
        except ftplib.error_perm:
            rmtree(ftp, f"{path}/{name}")
    ftp.cwd(pwd)
    try:
        ftp.rmd(path)
        print(f"  - dir {path}")
    except ftplib.error_perm as e:
        print(f"  ! rmd {path}: {e}")


def upload(ftp, local, remote):
    if os.path.isdir(local):
        try:
            ftp.mkd(remote)
        except ftplib.error_perm:
            pass
        for name in sorted(os.listdir(local)):
            if name == ".DS_Store":
                continue
            upload(ftp, os.path.join(local, name), f"{remote}/{name}")
        return
    with open(local, "rb") as fh:
        ftp.storbinary(f"STOR {remote}", fh)
    print(f"  + {remote} ({os.path.getsize(local):,} B)")


def main():
    if not os.path.isfile("dist/index.html"):
        sys.exit("dist/ missing — run npm run build first")

    ftp = connect()

    print("→ creating /kurs-rbf if needed...")
    try:
        ftp.mkd(WEB)
    except ftplib.error_perm:
        pass

    print("→ removing old _astro/ ...")
    rmtree(ftp, f"{WEB}/_astro")

    print("→ uploading dist/ ...")
    upload(ftp, "dist", WEB)

    print("→ /kurs-rbf now contains:")
    for entry in sorted(ftp.nlst(WEB)):
        print(f"  {os.path.basename(entry)}")

    ftp.quit()
    print("✓ deploy done — https://nakiasuryanto.com/kurs-rbf/")


if __name__ == "__main__":
    main()
