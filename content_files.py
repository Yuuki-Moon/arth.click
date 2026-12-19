"""Load the content files and check them, collecting every mistake found."""
import re
from urllib.parse import urlsplit

import yaml

LANGUAGES = ("en", "pt")


# A web host with at least one dot, such as example.com.
HOST = re.compile(r"([^\W_]([\w-]*[^\W_])?\.)+[^\W_]([\w-]*[^\W_])?")


class _Loader(yaml.BaseLoader):
    """Reads every value as text, so 2048 or Yes needs no quotes, and rejects repeated fields."""

    def construct_mapping(self, node, deep=False):
        seen = set()
        for key, _ in node.value:
            if key.value in seen:
                raise yaml.constructor.ConstructorError(
                    problem=f'{key.value} appears twice in one entry; does a new entry need "- " before it?',
                    problem_mark=key.start_mark,
                )
            if isinstance(key, yaml.ScalarNode):
                seen.add(key.value)
        return super().construct_mapping(node, deep)


class ContentError(Exception):
    """The content can't be published. The message lists what to fix."""


def load(content_dir):
    """Return {"site": ..., "links": [...], "projects": [...]} or raise ContentError."""
    errors = []
    images = content_dir / "images"
    link_fields = {"label": (True, _text), "url": (True, _link_url)}
    project_fields = {
        "title": (True, _plain_text),
        "url": (True, _web_url),
        "source": (True, _plain_text),
        "description": (True, _translated),
        "image": (False, lambda value, field: _image(value, field, images)),
        "tags": (False, _tags),
        "status": (False, _translated),
    }
    site_fields = {
        "url": (True, _web_url),
        "name": (True, _plain_text),
        "bio": (True, _translated),
        "accent": (True, _colour),
    }

    site = _read(content_dir / "site.yaml", errors)
    if site is not None:
        errors += [f"site.yaml: {problem}" for problem in _fields(site, "", site_fields)]
    links = _entries(content_dir / "links.yaml", link_fields, "label", errors)
    projects = _entries(content_dir / "projects.yaml", project_fields, "title", errors)

    if errors:
        raise ContentError("\n".join(errors))
    return {"site": dict(site, url=site["url"].rstrip("/")), "links": links, "projects": projects}


def _read(path, errors):
    """Parse one file. An empty file gives {}; a failure is recorded and gives None."""
    try:
        data = yaml.load(path.read_text(encoding="utf-8"), Loader=_Loader)
    except FileNotFoundError:
        errors.append(f"{path.name}: the file is missing")
    except UnicodeDecodeError:
        errors.append(f"{path.name}: the file must be saved as UTF-8 text")
    except yaml.YAMLError as error:
        mark = getattr(error, "problem_mark", None)
        where = f", line {mark.line + 1}" if mark else ""
        problem = getattr(error, "problem", None) or str(error)
        if "mapping values are not allowed" in problem:
            problem = "if this text contains a colon, put the whole text in quotes; otherwise check the spaces before it"
        errors.append(f"{path.name}{where}: {problem}")
    else:
        return {} if data is None else data
    return None


def _entries(path, fields, name_field, errors):
    data = _read(path, errors)
    if not data:
        return []
    if not isinstance(data, list):
        errors.append(f'{path.name}: must be a list, with each entry starting with "- "')
        return []
    for number, entry in enumerate(data, 1):
        name = entry.get(name_field) if isinstance(entry, dict) else None
        if isinstance(name, dict):
            name = name.get("en")
        where = f"entry {number} ({name})" if name else f"entry {number}"
        errors += [f"{path.name}, {where}: {problem}" for problem in _fields(entry, "", fields)]
    return data


# Each check below takes a value and its field name, and yields the problems found.


def _fields(value, field, fields):
    if not isinstance(value, dict):
        yield f"{field or 'this'} must have these fields: {', '.join(fields)}"
        return
    prefix = f"{field}." if field else ""
    for key in value:
        if key not in fields:
            yield f"{prefix}{key} is an unknown field (expected: {', '.join(fields)})"
    for key, (required, check) in fields.items():
        if value.get(key) in (None, ""):
            if required or key in value:
                yield f"{prefix}{key} is missing"
        else:
            yield from check(value[key], prefix + key)


def _plain_text(value, field):
    if not isinstance(value, str):
        yield f"{field} must be a single text"
    elif not value.strip():
        yield f"{field} is missing"


def _translated(value, field):
    yield from _fields(value, field, {language: (True, _plain_text) for language in LANGUAGES})


def _text(value, field):
    """Either one text for both languages, or a translated text."""
    yield from (_translated if isinstance(value, dict) else _plain_text)(value, field)


def _is_web_url(value):
    if not isinstance(value, str) or re.search(r"\s", value):
        return False
    try:
        parts = urlsplit(value)
        parts.port  # raises ValueError if it isn't a number
        return parts.scheme in ("http", "https") and bool(HOST.fullmatch(parts.hostname or ""))
    except ValueError:
        return False


def _web_url(value, field):
    if not _is_web_url(value):
        yield f"{field} must be a full address starting with https:// (found: {value})"


def _link_url(value, field):
    if isinstance(value, str) and re.fullmatch(r"mailto:[^\s@]+@[^\s@]+", value):
        return
    if not _is_web_url(value):
        yield f"{field} must be a full address starting with https:// or mailto: (found: {value})"


def _colour(value, field):
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        yield f'{field} must be a colour in quotes, like "#e8590c"'


def _tags(value, field):
    if not isinstance(value, list):
        yield f"{field} must be a list, like [Python, Linux]"
        return
    for number, tag in enumerate(value, 1):
        yield from _plain_text(tag, f"{field} item {number}")


def _image(value, field, images):
    def file_exists(name, file_field):
        if not isinstance(name, str) or "/" in name or "\\" in name:
            yield f"{file_field} must be just the name of a file in content/images"
        elif not images.is_dir() or name not in {path.name for path in images.iterdir() if path.is_file()}:
            yield f"{file_field}: there is no {name} in content/images (capital letters matter)"

    yield from _fields(value, field, {"file": (True, file_exists), "alt": (True, _translated)})
