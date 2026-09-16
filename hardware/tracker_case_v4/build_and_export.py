from pathlib import Path
root=Path(__file__).resolve().parent
for name in ["build_case.py","export_validation.py"]:
    source=root/name
    exec(compile(source.read_text(),str(source),"exec"),dict(__file__=str(source),__name__="__main__"))
