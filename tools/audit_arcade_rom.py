"""Report ZIP storage size vs expanded arcade assets; never extract the archive."""
import argparse
import json
import zipfile
from pathlib import Path


def inspect_zip(path):
    with zipfile.ZipFile(path) as z:
        files=[item for item in z.infolist() if not item.is_dir()]
    expanded=sum(item.file_size for item in files)
    top=max((item.file_size for item in files),default=0)
    codecs=sorted({item.compress_type for item in files})
    return {"archive":path.name, "zip_bytes":path.stat().st_size, "members":len(files),
            "expanded_bytes":expanded, "largest_member_bytes":top,
            "zip_methods":codecs,"password_protected_members":sum(bool(item.flag_bits&1) for item in files)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("zip",type=Path,nargs="+")
    args=p.parse_args()
    try:
        report=[inspect_zip(path) for path in args.zip]
    except (OSError,zipfile.BadZipFile) as error:
        p.error(str(error))
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
