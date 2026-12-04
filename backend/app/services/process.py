import subprocess


def run(args, cwd, timeout=600, env=None):
    proc = subprocess.run(
        [str(a) for a in args],
        cwd=cwd,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=timeout,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode:
        raise RuntimeError(f"{args[0]} exited {proc.returncode}\n{proc.stdout[-4000:]}")
    return proc.stdout[-2500:]
