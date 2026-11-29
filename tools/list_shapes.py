"""Turn a private word list into shapes for the soup list realm.

    python tools/list_shapes.py <list.txt> <version>

<list.txt> has one word or phrase per line (# starts a comment). It is never
written into this repo. The script picks a fresh random salt, computes every
shape with the soup package itself (so the shapes match the chain exactly),
and prints the salt, the shapes and the gnokey call for the keeper to sign.

Needs gno in PATH (or GNO=/path/to/gno) and GNOROOT set.
"""
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = "gno.land/p/g1g4q9qpw3rnz5vrvxn2pdltyd0k99jgj3qg8a6a/soup/v1"
REALM = "gno.land/r/g1g4q9qpw3rnz5vrvxn2pdltyd0k99jgj3qg8a6a/soup/list"


def gno_string(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    path, version = sys.argv[1], int(sys.argv[2])
    words = []
    for line in open(path, encoding="utf-8"):
        line = line.split("#", 1)[0].strip()
        if line:
            words.append(line)
    if not words:
        sys.exit("the list is empty")
    salt = secrets.token_hex(16) + "-v" + str(version)

    work = tempfile.mkdtemp(prefix="soup-shapes-")
    try:
        # a throwaway package next to soup, so the test uses the same code as the chain
        shutil.copytree(os.path.join(REPO, "p", "soup"), os.path.join(work, "p", "soup"))
        tdir = os.path.join(work, "p", "shapes")
        os.makedirs(tdir)
        open(os.path.join(tdir, "gnomod.toml"), "w").write(
            'module = "gno.land/p/local/shapes"\ngno = "0.9"\n')
        body = ",\n\t\t".join(gno_string(w) for w in words)
        open(os.path.join(tdir, "shapes_test.gno"), "w", encoding="utf-8").write(
            "package shapes\n\nimport (\n\t\"testing\"\n\n\tsoup \"" + PKG + "\"\n)\n\n"
            "func TestShapes(t *testing.T) {\n\tfor _, w := range []string{\n\t\t" + body + ",\n\t} {\n"
            "\t\tc := soup.Canon(w)\n"
            "\t\tt.Logf(\"SHAPE %s\", soup.Shape(" + gno_string(salt) + ", c))\n"
            "\t}\n}\n")
        open(os.path.join(work, "gnowork.toml"), "w").write("")
        gno = os.environ.get("GNO", "gno")
        r = subprocess.run([gno, "test", "-v", "./p/shapes/"], cwd=work,
                           capture_output=True, text=True)
        out = r.stdout + r.stderr
    finally:
        shutil.rmtree(work, ignore_errors=True)

    shapes = sorted(set(re.findall(r"SHAPE ([0-9a-f]{16})", out)))
    if len(shapes) == 0:
        sys.exit("no shapes made; is gno installed?\n" + out[-2000:])
    csv = ",".join(shapes)
    print("version:", version)
    print("salt:   ", salt)
    print("shapes: ", len(shapes), "for", len(words), "entries")
    print()
    print("Sign with the keeper key:")
    print(f'gnokey maketx call -pkgpath "{REALM}" -func "Update" '
          f'-args "{version}" -args "{salt}" -args "{csv}" -args "<source>" -args "<file sha256>" '
          '-gas-fee 1000000ugnot -gas-wanted 50000000 -broadcast -chainid <chain> -remote <rpc> <keeper-key>')


if __name__ == "__main__":
    main()
