#!/usr/bin/env python3
"""Restrict the final GitHub Pages artifact to intentional public files.

Run only on the generated build/ directory, never on the repository source.
Update the allowlist when introducing a new public page or root data feed.
"""
from pathlib import Path
import shutil

KO_PAGES = frozenset("""
index.html intro.html curriculum.html curriculum_graduate.html
jobnotice.html lend.html notice.html people.html people_emeritus.html
people_profpractice.html people_x.html research.html research_CnSC.html
research_DPnAI.html research_JDnS.html research_PHnW.html
research_institute.html scholarship.html yonsei_cityu.html yonsei_uva.html
""".split())

EN_PAGES = KO_PAGES - {
    "jobnotice.html", "lend.html", "notice.html", "people_profpractice.html",
    "people_x.html",
}

EN_DATA = frozenset("""
crisis_people.json digital_people.json health_people.json jds_people.json
network_map.json pure_publications_2000plus.json
""".split())

ROOT_FILES = KO_PAGES | {".nojekyll", "CNAME", "LICENSE", "robots.txt"}
DATA_FILES = EN_DATA | frozenset("""
2025-06-20-Yonsei-ASCoR-collaboration.pdf 2027YSJ.mp4
assest-specs-table.html course_info_graduate.xlsx
course_info_undergraduate.xlsx curriculum_graduate.xlsx
curriculum_undergraduate.xlsx dual_ph.d.degree.pdf
grad_degree_requirements.pdf grad_handbook.pdf grad_process_summary.pdf
jobpost.json posts.json
""".split())

# These directories contain material explicitly intended for public access.
# New root data feeds must be approved explicitly; internal FIS exports are
# not public feeds and remain available to the build scripts in the checkout.
ASSET_TYPES = {
    "css": {".css"},
    "js": {".js"},
    "images": {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".avif", ".ico", ".mp4", ".webm"},
    "fonts": {".woff", ".woff2", ".ttf", ".otf", ".eot"},
}
PUBLIC_DATA_DIRS = {"files", "posts", "jobpost", "jobposts", "notices"}
PUBLIC_DATA_TYPES = {
    ".pdf", ".hwp", ".hwpx", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".avif", ".mp4", ".webm",
    ".html", ".htm", ".md", ".txt", ".csv", ".xml", ".thmx",
}
ADMIN_FILES = {"index.html", "config.yml"}
TOP_DIRS = set(ASSET_TYPES) | {"data", "admin", "en"}


def allowed_directory(parts):
    if not parts or any(part.startswith(".") for part in parts):
        return False
    if len(parts) == 1:
        return parts[0] in TOP_DIRS
    if parts[0] in ASSET_TYPES:
        return True
    if parts[0] == "data":
        return parts[1] in PUBLIC_DATA_DIRS
    return parts == ("en", "data")


def allowed_file(parts):
    if parts == (".nojekyll",):
        return True
    if not parts or any(part.startswith(".") for part in parts):
        return False
    if len(parts) == 1:
        return parts[0] in ROOT_FILES
    if parts[0] in ASSET_TYPES:
        return Path(parts[-1]).suffix.lower() in ASSET_TYPES[parts[0]]
    if parts[0] == "admin":
        return len(parts) == 2 and parts[1] in ADMIN_FILES
    if parts[0] == "data":
        if len(parts) == 2:
            return parts[1] in DATA_FILES
        return parts[1] in PUBLIC_DATA_DIRS and Path(parts[-1]).suffix.lower() in PUBLIC_DATA_TYPES
    if parts[0] == "en":
        return (
            (len(parts) == 2 and parts[1] in EN_PAGES)
            or (len(parts) == 3 and parts[1] == "data" and parts[2] in EN_DATA)
        )
    return False


def check_build_root(root):
    if root.name != "build" or root.is_symlink() or not root.is_dir():
        raise RuntimeError("Expected a real generated build/ directory")


def prune(root):
    """Remove everything not explicitly intended for the public artifact."""
    check_build_root(root)
    removed = []

    def visit(directory):
        for path in sorted(directory.iterdir()):
            parts = path.relative_to(root).parts
            # Do not follow symbolic links, even if the name is allowlisted.
            if path.is_symlink():
                path.unlink()
            elif path.is_dir():
                if allowed_directory(parts):
                    visit(path)
                    continue
                shutil.rmtree(path)
            elif path.is_file() and allowed_file(parts):
                continue
            else:
                path.unlink()
            removed.append(path.relative_to(root).as_posix())

    visit(root)
    return removed


def verify(root):
    check_build_root(root)
    for path in root.rglob("*"):
        parts = path.relative_to(root).parts
        valid = not path.is_symlink() and (
            (path.is_dir() and allowed_directory(parts))
            or (path.is_file() and allowed_file(parts))
        )
        if not valid:
            raise RuntimeError(f"Unexpected public artifact entry: {path}")
    required = (
        ROOT_FILES
        | {f"data/{name}" for name in DATA_FILES}
        | {f"admin/{name}" for name in ADMIN_FILES}
        | {f"en/{name}" for name in EN_PAGES}
        | {f"en/data/{name}" for name in EN_DATA}
        | {
            "css/bootstrap.min.css", "css/language-toggle.css", "css/en.css",
            "js/bootstrap.bundle.min.js", "js/dompurify.min.js",
            "js/content-security.js", "js/langswitcher.js", "js/jquery.min.js",
            "js/board.js",
        }
    )
    missing = sorted(name for name in required if not (root / name).is_file())
    if missing:
        raise RuntimeError("Missing required public files: " + ", ".join(missing))


def main():
    root = Path(__file__).resolve().parents[1] / "build"
    removed = prune(root)
    for name in removed:
        print(f"[public artifact] excluded: {name}")
    verify(root)
    count = sum(path.is_file() for path in root.rglob("*"))
    print(f"Public artifact allowlist verified: {count} files; {len(removed)} excluded entries")


if __name__ == "__main__":
    main()
