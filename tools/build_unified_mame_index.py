"""Generate a sorted ZIP-to-core table from shipped, compiled MAME driver lists."""
from pathlib import Path
import csv, re

def generate(front: Path, output: Path) -> None:
    with (front/"mame-groups.tsv").open(encoding="utf-8", newline="") as stream:
        rows=list(csv.DictReader(stream,delimiter="\t"))
    assert len(rows)==17
    choices={}
    routes=[]
    for i,row in enumerate(rows):
        dol,folder,label=row["dol"],Path(row["rom_folder"]).name,row["group"]
        core=Path(dol).parent.name
        assert re.fullmatch(r"mame_core[a-z0-9_]+",core) and re.fullmatch(r"Core[A-Z0-9]+",folder)
        assert re.fullmatch(r"Core[A-Z0-9-]+",label)
        names=(front/"cores"/core/"drivers.txt").read_text(encoding="ascii").splitlines()
        assert len(names)==int(row["drivers"])
        routes.append(f'    {{"M92", "{dol}", "{label}"}},')
        for n in names:
            assert re.fullmatch(r"[a-z0-9_]+",n),n
            p=f"{folder}/{n}.zip"
            if p in choices:
                raise ValueError(f"Ambiguous group choice: {p}")
            choices[p]=i
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text("static const ArcadeRoute mame_routes[] = {\n"+"\n".join(routes)+"\n};\n"+
                      "static const MameName mame_names[] = {\n"+
                      "".join(f'    {{"{p}", {i}}},\n' for p,i in sorted(choices.items()))+"};\n",encoding="ascii")

