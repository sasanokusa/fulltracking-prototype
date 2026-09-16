from pathlib import Path
root=Path(__file__).resolve().parent
for name in ["render_case.py","render_battery.py","render_details.py","finalize_case.py"]:
    source=root/name
    exec(compile(source.read_text(),str(source),"exec"),dict(__file__=str(source),__name__="__main__"))
