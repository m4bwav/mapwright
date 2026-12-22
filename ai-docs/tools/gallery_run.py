"""Run the commands of a wiki gallery page in order, in a folder of its own: do they still work, and what do they draw now?

    python ai-docs/tools/gallery_run.py WIKI_CLONE Gallery-Your-Own-Maps-Colours WORK_FOLDER

Two pages with a comma between them run one after the other in the same folder, for a page that goes on with a folder of the first.

Prints the commands that fail and writes out.json, {picture on the page: picture drawn now}. `serve` and exports of other tools are skipped."""
import re,sys,os,subprocess,shlex,shutil,json
K,page,work=sys.argv[1:4]; ROOT=os.getcwd(); work=os.path.abspath(work); os.makedirs(work,exist_ok=True)
t="\n".join(open(K+"/"+q+".md",encoding="utf-8").read() for q in page.split(","))
items=re.finditer(r"!\[[^\]]*\]\(gallery/([^)]+)\)|```(\w*)\n(.*?)```|`([\w-]+\.csv)`",t,re.S)
for m in re.finditer(r"```json\n(.*?)```",t,re.S):      # a file the page shows, named in the text before it; commands above it may use it
    name=re.findall(r"`([\w-]+\.(?:geo)?json)`",t[:m.start()])
    if name: open(work+"/"+name[-1],"w",encoding="utf-8",newline="\n").write(m.group(1))
for m in re.finditer(r"```\w*\n(kind,.*?)```",t,re.S):  # and a table of names: the name stands before it, or in the command after it
    name=re.findall(r"([\w-]+\.csv)",t[:m.start()])[-1:] or re.findall(r"([\w-]+\.csv)",t[m.end():])[:1]
    if name: open(work+"/"+name[0],"w",encoding="utf-8",newline="\n").write(m.group(1))
img=None; seen=set(); out={}; names=re.findall(r"([\w-]+\.csv)",t)
for m in items:
    g,lang,body,_=(v or '' for v in m.groups())
    if g: img=g; continue
    if lang not in ("sh",): continue
    for l in body.strip().split("\n"):
        a=shlex.split(l)
        if a[:2]!=["python","scripts/mpw.py"] or l in seen or a[2]=="serve": continue
        if a[2]=="import" and any(x.endswith((".json",".geojson")) and not os.path.exists(work+"/"+x) for x in a): print("SKIP",l[:80]); continue
        seen.add(l); r=subprocess.run([sys.executable,ROOT+"/scripts/mpw.py"]+a[2:],cwd=work,capture_output=True,text=True,encoding="utf-8",errors="replace")
        if r.returncode: print("FAIL",l[:120],(r.stderr or r.stdout).strip()[-200:])
        if "-o" in a and a[a.index("-o")+1].endswith("png") and not r.returncode: out[img]=work+"/"+a[a.index("-o")+1]
json.dump(out,open(work+"/out.json","w"))
print(page,out)
