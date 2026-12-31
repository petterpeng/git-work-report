#!/usr/bin/env python3
"""Read-only local Git evidence collector. Date bounds are inclusive calendar dates."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import sys
from zoneinfo import ZoneInfo

SKIP = {".git", "node_modules", "target", "build", "dist", ".idea", ".gradle", ".venv", "venv", ".cache", "vendor"}
ENV = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_NO_REPLACE_OBJECTS="1", GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1")
for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"):
    ENV.pop(key, None)

def git(repo, *args, check=True):
    proc = subprocess.run(["git", "--no-pager", "-C", str(repo), *args], env=ENV, capture_output=True)
    if check and proc.returncode:
        raise RuntimeError(f"git {args[0]} failed (exit {proc.returncode})")
    return proc

def decode(raw):
    return raw.decode("utf-8", errors="replace")

def root_of(repo):
    p = git(repo, "rev-parse", "--show-toplevel", check=False)
    if p.returncode:
        raise ValueError("not a Git working tree")
    return Path(decode(p.stdout).strip()).resolve()

def discover(workspace, depth):
    base = Path(workspace).expanduser().resolve()
    if not base.is_dir() or base in (Path.home().resolve(), Path("/")):
        raise ValueError("choose a specific project workspace, not a home or root directory")
    result = []
    for dirname, dirs, files in os.walk(base, followlinks=False):
        here = Path(dirname)
        level = len(here.relative_to(base).parts)
        if ".git" in dirs or ".git" in files:
            try:
                result.append(root_of(here))
            except ValueError:
                pass
            dirs[:] = []
            continue
        dirs[:] = [d for d in dirs if d not in SKIP and not d.startswith(".") and not (here / d).is_symlink()] if level < depth else []
    return result

def files_for(repo, commit):
    raw = git(repo, "diff-tree", "--root", "--no-commit-id", "--name-status", "-r", "-z", "--no-renames", commit).stdout
    parts = raw.split(b"\0")
    if parts and not parts[-1]:
        parts.pop()
    if len(parts) % 2:
        raise RuntimeError("unexpected Git name-status format")
    return [{"status": decode(parts[i]), "path": decode(parts[i+1])} for i in range(0,len(parts),2)]

def collect(repo, start, end_exclusive, override):
    configured = decode(git(repo, "config", "--get", "user.email", check=False).stdout).strip()
    emails = sorted({x.strip().casefold() for x in (override or [configured]) if x.strip()})
    result = {"repo": str(repo), "author_emails": emails, "commits": [], "merge_commits": [], "warnings": []}
    if not emails:
        result["warnings"].append("No Git user.email; specify --email. No commits collected.")
        return result
    refs = ["--branches", "--remotes"]
    if git(repo, "rev-parse", "--verify", "HEAD", check=False).returncode == 0:
        refs.append("HEAD")
    fmt = "%H%x00%ae%x00%aE%x00%aI%x00%cI%x00%P%x00%B"
    args = ["log", *refs, "--since-as-filter="+start.isoformat(), "-z", "--format="+fmt]
    p = git(repo, *args, check=False)
    if p.returncode:
        # Older Git versions may not implement --since-as-filter. Preserve correctness
        # by traversing refs without a date traversal cutoff and filtering exactly below.
        p = git(repo, "log", *refs, "-z", "--format="+fmt, check=False)
        if p.returncode:
            if not git(repo, "for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes").stdout.strip() and "HEAD" not in refs:
                return result
            raise RuntimeError("git log failed")
        result["warnings"].append("Date traversal optimization unavailable; filtered full local ref log.")
    parts = p.stdout.split(b"\0") if p.stdout else []
    if parts and len(parts)%7 == 1 and not parts[-1]:
        parts.pop()
    if len(parts)%7:
        raise RuntimeError("unexpected Git log record format")
    seen = set()
    for i in range(0,len(parts),7):
        sha, raw_email, mailmap_email, ad, cd, parents, message = map(decode, parts[i:i+7])
        if sha in seen:
            continue
        seen.add(sha)
        if raw_email.casefold() not in emails and mailmap_email.casefold() not in emails:
            continue
        commit_date = dt.datetime.fromisoformat(cd)
        if not start <= commit_date < end_exclusive:
            continue
        parent_list = parents.split()
        record = {"hash": sha, "author_date": ad, "commit_date": cd, "parents": parent_list, "message": message.rstrip("\n")}
        if len(parent_list)>1:
            result["merge_commits"].append(record)
        else:
            try:
                record["files"] = files_for(repo,sha)
            except RuntimeError as error:
                record["files_error"] = str(error)
            result["commits"].append(record)
    return result

def audit_table(out, workspace=None):
    repos = out["repositories"]
    names = [Path(r["repo"]).name for r in repos]
    base = Path(workspace).expanduser().resolve() if workspace else None
    rows = []
    for r in repos:
        path = Path(r["repo"])
        name = path.name
        if base:
            try:
                rel = str(path.relative_to(base))
                name = rel if rel != "." else path.name
            except ValueError:
                pass
        elif names.count(name) > 1:
            name = str(Path(path.parent.name) / path.name)
            if sum(1 for x in repos if Path(x["repo"]).name == path.name and Path(x["repo"]).parent.name == path.parent.name)>1:
                name = str(path)
        known = bool(r.get("author_emails"))
        rows.append({"repo":name,"ordinary":len(r["commits"]) if known else None,"merge":len(r["merge_commits"]) if known else None})
    for e in out["errors"]:
        if e.get("repo"):
            rows.append({"repo":str(e["repo"]),"ordinary":None,"merge":None})
    rows.sort(key=lambda x: x["repo"].casefold())
    merges = any((x["merge"] or 0)>0 for x in rows)
    def esc(s):
        return str(s).replace("|","\\|").replace("\n"," ").replace("\r"," ")
    def cell(n):
        return str(n) if n is not None else "未核实"
    if merges:
        lines=["| 本地仓库 | 普通提交 | 合并提交 | 本人提交数 |","| --- | ---: | ---: | ---: |"]
    else:
        lines=["| 本地仓库 | 本人提交数 |","| --- | ---: |"]
    ordinary_total=merge_total=0
    incomplete=False
    for row in rows:
        n,m=row["ordinary"],row["merge"]
        total=n+m if n is not None and m is not None else None
        if total is None:
            incomplete=True
        else:
            ordinary_total+=n
            merge_total+=m
        if merges:
            lines.append(f'| {esc(row["repo"])} | {cell(n)} | {cell(m)} | {cell(total)} |')
        else:
            lines.append(f'| {esc(row["repo"])} | {cell(total)} |')
    total_name="已核实合计" if incomplete else "合计"
    if merges:
        lines.append(f"| {total_name} | {ordinary_total} | {merge_total} | {ordinary_total+merge_total} |")
    else:
        lines.append(f"| {total_name} | {ordinary_total+merge_total} |")
    out["audit_repo_count"]=len(rows)
    out["audit_verified_commit_total"]=ordinary_total+merge_total
    out["audit_table_markdown"]="\n".join(lines)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    scope=p.add_mutually_exclusive_group()
    scope.add_argument("--repo", action="append", help="Git repository path, repeatable; default current Git root")
    scope.add_argument("--workspace", help="Specific multi-repository project directory")
    p.add_argument("--depth",type=int,default=4,help="Maximum workspace scan depth")
    p.add_argument("--start",required=True,type=dt.date.fromisoformat)
    p.add_argument("--end",required=True,type=dt.date.fromisoformat)
    p.add_argument("--timezone",default="Asia/Shanghai")
    p.add_argument("--email",action="append",help="Exact author email (raw or mailmap), repeatable")
    a=p.parse_args()
    if a.end<a.start or not 0<=a.depth<=6:
        p.error("invalid date range or workspace depth")
    tz=ZoneInfo(a.timezone)
    start=dt.datetime.combine(a.start,dt.time.min,tzinfo=tz)
    end=dt.datetime.combine(a.end+dt.timedelta(days=1),dt.time.min,tzinfo=tz)
    out={"start":str(a.start),"end_inclusive":str(a.end),"timezone":a.timezone,"date_basis":"committer_date","refs":"local branches, remote-tracking branches, HEAD (no fetch)","repositories":[],"errors":[]}
    sources=a.repo or (discover(a.workspace,a.depth) if a.workspace else ["."])
    seen=set()
    for source in sources:
        try:
            root=root_of(Path(source).expanduser())
            if root in seen: continue
            seen.add(root)
            out["repositories"].append(collect(root,start,end,a.email))
        except (RuntimeError, ValueError, OSError) as e:
            out["errors"].append({"repo":str(source),"error":str(e)})
    if not sources:
        out["errors"].append({"error":"No Git repositories found in selected workspace"})
    audit_table(out,a.workspace)
    print(json.dumps(out,ensure_ascii=False,indent=2))
    return 1 if out["errors"] else 0

if __name__=="__main__":
    sys.exit(main())
