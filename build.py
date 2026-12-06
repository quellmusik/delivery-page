"""Build a static Quell Content delivery from one client folder."""
import argparse
from datetime import date
import json
from pathlib import Path
import re
import shutil
import tempfile
from urllib.parse import quote, urlencode

from jinja2 import Environment, FileSystemLoader, StrictUndefined

TEMPLATES = Path(__file__).resolve().parent / "templates"


def field(record, name, allow_empty=False):
    value = record.get(name) if isinstance(record, dict) else None
    if not isinstance(value, str) or (not allow_empty and not value.strip()):
        raise ValueError(f"Expected a text field named {name!r}")
    return value.strip()


def feedback(email, client, project, title, decision):
    subject = f"{decision} | {client} | {title}"
    body = (f"Client: {client}\r\nProject: {project}\r\nVideo: {title}\r\n"
            f"Decision: {decision}\r\n\r\nNotes:\r\n")
    return "mailto:" + quote(email, safe="@+") + "?" + urlencode(
        {"subject": subject, "body": body}, quote_via=quote)


def build(folder):
    folder = folder.resolve()
    data = json.loads((folder / "client.json").read_text(encoding="utf-8"))
    client = field(data, "client_name")
    project = field(data, "project_name")
    delivery = date.fromisoformat(field(data, "delivery_date"))
    email = field(data, "email")
    if not re.fullmatch(r"[\w.%+\-]+@[\w.\-]+\.[\w\-]+", email):
        raise ValueError("Enter one email address in email")
    if not isinstance(data.get("videos"), list) or not data["videos"]:
        raise ValueError("videos must be a non-empty list")
    videos = []
    sources = {}
    for row in data["videos"]:
        title = field(row, "title")
        filename = field(row, "filename")
        path = folder / filename
        if (path.name != filename or "\\" in filename or path.suffix.lower() != ".mp4"
                or not path.is_file() or path.resolve().parent != folder):
            raise ValueError(f"Expected a local MP4 filename: {filename!r}")
        if not 0 < path.stat().st_size < 50_000_000:
            raise ValueError(f"{filename} must be nonempty and under 50 MB")
        key = filename.casefold()
        if key in sources and sources[key] != path:
            raise ValueError(f"Filenames differ only by case: {filename}")
        sources[key] = path
        ratio = field(row, "aspect_ratio")
        if not re.fullmatch(r"[1-9]\d{0,3}:[1-9]\d{0,3}", ratio):
            raise ValueError(f"Invalid aspect_ratio for {filename}: {ratio}")
        videos.append(dict(title=title, url=quote(filename, safe=""), filename=filename,
                           ratio=ratio, css_ratio=ratio.replace(":", " / "),
                           notes=field(row, "notes", allow_empty=True),
                           approve=feedback(email, client, project, title, "Approved"),
                           changes=feedback(email, client, project, title, "Changes requested")))
    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True, undefined=StrictUndefined)
    html = env.get_template("delivery.html").render(client=client, project=project, videos=videos,
            delivery=delivery, display_date=f"{delivery:%B} {delivery.day}, {delivery.year}")
    site = folder / "site"
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        stage = Path(tmp) / "new"
        stage.mkdir()
        for source in sources.values():
            shutil.copyfile(source, stage / source.name)
        (stage / "index.html").write_text(html, encoding="utf-8")
        old = Path(tmp) / "old"
        if site.exists() or site.is_symlink():
            if site.is_symlink() or not site.is_dir():
                raise ValueError("site must be a directory")
            index = site / "index.html"
            if any(site.iterdir()) and not (index.is_file() and index.read_bytes().startswith(
                    b"<!doctype html>\n<!-- Quell Delivery Page -->")):
                raise ValueError("site contains an existing, unrecognized delivery")
            site.rename(old)
        try:
            stage.rename(site)
        except OSError:
            if old.exists():
                old.rename(site)
            raise
    return site / "index.html"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    try:
        print(build(args.folder))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Build failed: {error}\n")
