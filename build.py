"""Build the site: python build.py [CONTENT_DIR] [OUTPUT_DIR]

The defaults are content and _site. Nothing is written if the content has mistakes.
"""
import shutil
import sys
from pathlib import Path

from jinja2 import ChainableUndefined, Environment, FileSystemLoader

from content_files import ContentError, load

ROOT = Path(__file__).resolve().parent
# path is where each language's page lives; root leads from there back to the top.
UI = {
    "en": {
        "code": "en",
        "path": "",
        "root": "",
        "language": "Language",
        "projects": "Projects",
        "subtitle": "Links and projects",
    },
    "pt": {
        "code": "pt-BR",
        "path": "pt/",
        "root": "../",
        "language": "Idioma",
        "projects": "Projetos",
        "subtitle": "Links e projetos",
    },
}


def render(content, content_dir, output_dir):
    env = Environment(
        loader=FileSystemLoader(ROOT / "template"),
        autoescape=True,
        undefined=ChainableUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    page = env.get_template("page.html")
    for lang, ui in UI.items():
        def in_language(value, lang=lang):
            return value[lang] if isinstance(value, dict) else value

        folder = output_dir / ui["path"]
        folder.mkdir(parents=True, exist_ok=True)
        html = page.render(lang=lang, ui=ui, languages=UI, t=in_language, **content)
        (folder / "index.html").write_text(html, encoding="utf-8")
    (output_dir / "icon.svg").write_text(env.get_template("icon.svg").render(**content), encoding="utf-8")
    shutil.copy(ROOT / "template" / "social.png", output_dir)
    shutil.copytree(ROOT / "template" / "fonts", output_dir / "fonts", dirs_exist_ok=True)

    images = output_dir / "images"
    if images.exists():
        shutil.rmtree(images)
    used = {project["image"]["file"] for project in content["projects"] if project.get("image")}
    for name in used:
        images.mkdir(exist_ok=True)
        shutil.copy(content_dir / "images" / name, images / name)


def main(content_dir, output_dir):
    content_path, output_path = content_dir.resolve(), output_dir.resolve()
    if content_path == output_path or content_path in output_path.parents or output_path in content_path.parents:
        raise ContentError("the output folder must be separate from the content folder")
    render(load(content_dir), content_dir, output_dir)


if __name__ == "__main__":
    arguments = [Path(argument) for argument in sys.argv[1:]]
    if len(arguments) > 2:
        sys.exit("Usage: python build.py [CONTENT_DIR] [OUTPUT_DIR]")
    defaults = [ROOT / "content", ROOT / "_site"]
    content_dir, output_dir = arguments + defaults[len(arguments):]
    try:
        main(content_dir, output_dir)
    except ContentError as error:
        sys.exit(f"The site was not built. Please fix:\n{error}")
    print(f"Built {output_dir}")
