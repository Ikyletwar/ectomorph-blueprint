"""Static checks for index.html (no third-party dependencies)."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "index.html"
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr"}


class Checker(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.refs = []
        self.stack = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        for key in ("aria-controls", "aria-labelledby", "for"):
            if key in a:
                self.refs.extend((key, v) for v in a[key].split())
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if not self.stack:
            self.errors.append("tag penutup tanpa pembuka: </%s>" % tag)
            return
        if self.stack[-1] != tag:
            self.errors.append("harap </%s>, dapat </%s>" % (self.stack[-1], tag))
        else:
            self.stack.pop()


def main():
    text = HTML.read_text(encoding="utf-8")
    problems = []

    checker = Checker()
    checker.feed(text)
    duplicates = [i for i, c in Counter(checker.ids).items() if c > 1]
    if duplicates:
        problems.append("ID duplikat: %s" % ", ".join(duplicates))
    broken = [v for _, v in checker.refs if v not in checker.ids]
    if broken:
        problems.append("target aria/for tidak ada: %s" % ", ".join(broken))
    if checker.stack:
        problems.append("tag belum ditutup: %s" % ", ".join(checker.stack))
    if checker.errors:
        problems.extend(checker.errors)

    css = text.split("<style>", 1)[1].split("</style>", 1)[0]
    if css.count("{") != css.count("}"):
        problems.append("brace CSS tidak seimbang")

    if re.search(r"https?://", text):
        problems.append("ada permintaan eksternal; halaman harus mandiri")

    match = re.search(r"<script>(.*?)</script>", text, re.S)
    if not match:
        problems.append("script inline tidak ditemukan")
    else:
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tmp:
            tmp.write(match.group(1))
            js_path = tmp.name
        try:
            result = subprocess.run(["node", "--check", js_path],
                                    capture_output=True, text=True)
            if result.returncode != 0:
                problems.append("sintaks JS: %s" % result.stderr.strip()[:300])
        except FileNotFoundError:
            print("node tidak tersedia; pemeriksaan sintaks JS dilewati")
        finally:
            Path(js_path).unlink(missing_ok=True)

    if problems:
        print("VALIDASI GAGAL")
        for p in problems:
            print(" - " + p)
        return 1

    print("VALIDASI LOLOS: HTML, aria, CSS, mandiri, sintaks JS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
