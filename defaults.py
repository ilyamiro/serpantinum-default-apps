import json
import os
import re
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET

HOME = os.path.expanduser("~")
CONFIG_HOME = os.environ.get("XDG_CONFIG_HOME") or HOME + "/.config"
DATA_HOME = os.environ.get("XDG_DATA_HOME") or HOME + "/.local/share"
CONFIG_DIRS = [d for d in (os.environ.get("XDG_CONFIG_DIRS") or "/etc/xdg").split(":") if d]
DATA_DIRS = [d.rstrip("/") for d in (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":") if d]
DESKTOPS = [d.lower() for d in os.environ.get("XDG_CURRENT_DESKTOP", "").split(":") if d and "/" not in d]

USER_FILE = CONFIG_HOME + "/mimeapps.list"
DEFAULT = "Default Applications"
ADDED = "Added Associations"
REMOVED = "Removed Associations"
XML = "{http://www.freedesktop.org/standards/shared-mime-info}"
LANG = "{http://www.w3.org/XML/1998/namespace}lang"
LOCALES = {"ua": "uk", "zh": "zh_CN", "zh_tw": "zh_TW"}

CATEGORIES = [
    ("browser", "", ["x-scheme-handler/https", "x-scheme-handler/http", "text/html", "application/xhtml+xml"]),
    ("email", "", ["x-scheme-handler/mailto"]),
    ("folders", "", ["inode/directory"]),
    ("pictures", "image/", ["image/jpeg", "image/png", "image/webp", "image/gif", "image/avif", "image/heif", "image/jxl", "image/svg+xml", "image/bmp", "image/tiff"]),
    ("videos", "video/", ["video/mp4", "video/x-matroska", "video/webm", "video/quicktime", "video/vnd.avi", "video/mpeg"]),
    ("music", "audio/", ["audio/mpeg", "audio/flac", "audio/ogg", "audio/x-opus+ogg", "audio/mp4", "audio/vnd.wave", "audio/aac"]),
    ("pdf", "", ["application/pdf"]),
    ("text", "text/", ["text/plain", "text/markdown", "application/json", "application/xml", "application/yaml", "text/css", "text/x-python", "application/x-shellscript", "application/toml"]),
    ("archives", "", ["application/zip", "application/x-7z-compressed", "application/vnd.rar", "application/x-compressed-tar", "application/x-xz-compressed-tar", "application/x-zstd-compressed-tar", "application/x-bzip2-compressed-tar", "application/x-tar"]),
]
NOT_TEXT = {"text/html", "text/csv", "text/calendar", "text/vcard", "text/x-uri", "text/uri-list"}


def read(path):
    try:
        with open(path, encoding="utf-8", errors="surrogateescape", newline="") as f:
            return f.read()
    except (OSError, ValueError):
        return ""


def split(value):
    return [v.strip() for v in value.split(";") if v.strip()]


class Ini:
    def __init__(self, path):
        self.path = path
        self.lines = read(path).split("\n")
        self.index()

    def index(self):
        self.values, self.sections, section = {}, {}, ""
        for n, line in enumerate(self.lines):
            text = line.strip()
            if text.startswith("[") and text.endswith("]"):
                section = text[1:-1]
                self.sections.setdefault(section, n)
            elif "=" in text and not text.startswith("#"):
                key, value = text.split("=", 1)
                self.values.setdefault(section, {})[key.strip()] = value.strip()

    def get(self, section, key):
        return self.values.get(section, {}).get(key)

    def set(self, section, key, value):
        out, current, place = [], "", None
        for line in self.lines:
            text = line.strip()
            if text.startswith("[") and text.endswith("]"):
                current = text[1:-1]
            elif current == section and not text.startswith("#") and "=" in text and text.split("=", 1)[0].strip() == key:
                if place is None:
                    place = len(out)
                continue
            out.append(line)
        if value is not None:
            if section not in self.sections:
                while out and not out[-1].strip():
                    out.pop()
                out += ([""] if out else []) + ["[" + section + "]", ""]
            if place is None:
                start = next(n for n, line in enumerate(out) if line.strip() == "[" + section + "]")
                place = start + 1
                while place < len(out) and out[place].strip() and not out[place].strip().startswith("["):
                    place += 1
            out.insert(place, key + "=" + value)
        elif place is not None:
            start = place
            while start > 0 and not out[start - 1].strip():
                start -= 1
            end = place
            while end < len(out) and not out[end].strip():
                end += 1
            if start > 0 and out[start - 1].strip() == "[" + section + "]" and (end == len(out) or out[end].strip().startswith("[")):
                out[start - 1:end] = []
        self.lines = out
        self.index()

    def writable(self):
        target = os.path.realpath(self.path)
        if os.path.exists(target):
            return os.access(target, os.W_OK) and os.access(os.path.dirname(target), os.W_OK)
        folder = os.path.dirname(target)
        while not os.path.isdir(folder):
            folder = os.path.dirname(folder)
        return os.access(folder, os.W_OK)

    def save(self):
        target = os.path.realpath(self.path)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        mode = os.stat(target).st_mode & 0o777 if os.path.exists(target) else 0o644
        fd, temp = tempfile.mkstemp(dir=os.path.dirname(target), prefix=".mimeapps-")
        try:
            with os.fdopen(fd, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
                f.write("\n".join(self.lines).rstrip("\n") + "\n")
                f.flush()
                os.fsync(f.fileno())
            os.chmod(temp, mode)
            os.replace(temp, target)
        except BaseException:
            os.unlink(temp)
            raise


class Mime:
    def __init__(self, lang):
        self.dirs = [d + "/mime" for d in [DATA_HOME] + DATA_DIRS]
        self.langs = [LOCALES.get(lang, lang), lang]
        self.aliases, self.supers = {}, {}
        for d in reversed(self.dirs):
            for line in read(d + "/aliases").splitlines():
                if line.count(" ") == 1:
                    old, new = line.split(" ")
                    self.aliases[old] = new
            for line in read(d + "/subclasses").splitlines():
                if line.count(" ") == 1:
                    child, parent = line.split(" ")
                    self.supers.setdefault(child, [])
                    if parent not in self.supers[child]:
                        self.supers[child].append(parent)

    def canonical(self, mime):
        return self.aliases.get(mime, mime)

    def lineage(self, mime):
        out = [mime]
        for t in out:
            parents = [self.canonical(p) for p in self.supers.get(t, [])]
            if t.startswith("text/"):
                parents.append("text/plain")
            out += [p for p in parents if p not in out]
        if not mime.startswith(("inode/", "x-scheme-handler/")) and "application/octet-stream" not in out:
            out.append("application/octet-stream")
        return out

    def describe(self, mime):
        for d in self.dirs:
            try:
                root = ET.parse(d + "/" + mime + ".xml").getroot()
            except (OSError, ValueError, ET.ParseError):
                continue
            names = {c.get(LANG, ""): c.text or "" for c in root.findall(XML + "comment")}
            name = next((names[code] for code in self.langs + [""] if names.get(code)), "")
            globs = [g.get("pattern", "") for g in root.findall(XML + "glob")]
            return name, [g[2:] for g in globs if re.fullmatch(r"\*\.[\w.+-]+", g)]
        return "", []


class System:
    def __init__(self, lang="en"):
        self.lang = LOCALES.get(lang, lang)
        self.mime = Mime(lang)
        self.core = {key: list(dict.fromkeys(self.mime.canonical(t) for t in core)) for key, _, core in CATEGORIES}
        self.apps, self.origin = {}, {}
        for d in [DATA_HOME] + DATA_DIRS:
            self.scan(d + "/applications")
        self.apps = {k: a for k, a in self.apps.items() if a}
        self.files = []
        for folder in [CONFIG_HOME] + CONFIG_DIRS + [d + "/applications" for d in [DATA_HOME] + DATA_DIRS]:
            names = [d + "-mimeapps.list" for d in DESKTOPS] + ["mimeapps.list"]
            inis = [Ini(folder + "/" + n) for n in names]
            merged = [{part: self.merge(i, part) for part in (DEFAULT, ADDED, REMOVED)} for i in inis]
            cache = self.merge(Ini(folder + "/mimeinfo.cache"), "MIME Cache")
            self.files.append((inis, merged, {t: [a for a in apps if self.origin.get(a) == folder] for t, apps in cache.items()}))
        self.user = self.files[0][0][-1]
        self.overrides = self.files[0][0][:-1]

    def merge(self, ini, section):
        out = {}
        for key, value in ini.values.get(section, {}).items():
            apps = out.setdefault(self.mime.canonical(key), [])
            apps += [a for a in split(value) if a not in apps]
        return out

    def scan(self, base):
        for folder, dirs, names in os.walk(base, followlinks=False):
            for name in names:
                path = os.path.join(folder, name)
                app = os.path.relpath(path, base).replace("/", "-")
                if name.endswith(".desktop") and app not in self.apps:
                    self.apps[app] = self.load(path)
                    self.origin[app] = base

    def load(self, path):
        entry = Ini(path).values.get("Desktop Entry", {})
        if entry.get("Hidden") == "true" or entry.get("Type", "Application") != "Application" or not entry.get("Exec"):
            return None
        program = re.match(r'"((?:[^"\\]|\\.)*)"|(\S+)', entry["Exec"])
        needed = [entry.get("TryExec", ""), (program[1] or program[2]) if program else ""]
        if entry.get("DBusActivatable") == "true":
            needed.pop()
        if any(n and not shutil.which(n) for n in needed):
            return None
        name = next((entry[k] for k in ("Name[" + self.lang + "]", "Name[" + self.lang.split("_")[0] + "]", "Name") if entry.get(k)), "")
        return {
            "name": name or os.path.basename(path)[:-8],
            "icon": entry.get("Icon", ""),
            "terminal": entry.get("Terminal") == "true",
            "hidden": entry.get("NoDisplay") == "true",
            "types": {self.mime.canonical(t) for t in split(entry.get("MimeType", ""))},
        }

    def supports(self, app, mime):
        types = self.apps[app]["types"]
        return mime in types or ("text/plain" in types and self.is_text(mime))

    def category(self, mime):
        for key, core in self.core.items():
            if mime in core:
                return key
        if mime not in NOT_TEXT:
            for key, prefix, _ in CATEGORIES:
                if prefix and mime.startswith(prefix):
                    return key
        return ""

    def is_text(self, mime):
        return self.category(mime) == "text" and "text/plain" in self.mime.lineage(mime)

    def registered(self, app, mime):
        return any(app in cache.get(mime, []) or any(app in part[ADDED].get(mime, []) for part in merged) for _, merged, cache in self.files)

    def current(self, mime):
        for t in self.mime.lineage(mime):
            for _, merged, _ in self.files:
                for part in merged:
                    for app in part[DEFAULT].get(t, []):
                        if app in self.apps:
                            return app, t == mime
            blocked = set()
            for _, merged, cache in self.files:
                for part in merged:
                    for app in part[ADDED].get(t, []):
                        if app in self.apps and app not in blocked:
                            return app, False
                    blocked.update(part[REMOVED].get(t, []))
                for app in cache.get(t, []):
                    if app in self.apps and app not in blocked:
                        return app, False
        return "", False


def listing(system):
    known = {t for core in system.core.values() for t in core}
    declared = {t for a in system.apps.values() for t in a["types"] if re.fullmatch(r"[\w.+-]+/[\w.+-]+", t)}
    order = {key: n for n, key in enumerate(system.core)}
    types, used = {}, set()
    for t in known | declared:
        app, chosen = system.current(t)
        name, exts = system.mime.describe(t) if not t.startswith("x-scheme-handler/") else ("", [])
        apps = [a for a in system.apps if system.supports(a, t) and (a == app or not system.apps[a]["hidden"])]
        if app and app not in apps:
            apps.append(app)
        used.update(apps)
        types[t] = {"id": t, "name": name, "exts": exts[:4], "category": system.category(t), "app": app, "chosen": chosen, "apps": apps}
    by_name = lambda a: system.apps[a]["name"].casefold()
    categories = []
    for key, core in system.core.items():
        main, chosen = types[core[0]]["app"], types[core[0]]["chosen"]
        rows = [{"id": a, "missing": [t for t in core if not system.supports(a, t)]} for a in types[core[0]]["apps"]]
        rows.sort(key=lambda r: (len(r["missing"]), by_name(r["id"])))
        strays = [t for t in core if chosen and types[t]["app"] != main and not types[t]["chosen"] and system.supports(main, t)]
        categories.append({"id": key, "app": main, "apps": rows, "strays": strays})
    for t in types.values():
        t["apps"].sort(key=by_name)
    ordered = sorted(types.values(), key=lambda t: (order.get(t["category"], 99), t["id"] not in known, (t["name"] or t["id"]).casefold()))
    apps = {a: {k: system.apps[a][k] for k in ("name", "icon", "terminal")} for a in used}
    return {"categories": categories, "types": ordered, "apps": apps}


def expand(system, app, target):
    if "/" in target:
        return [target]
    known = {t for a in system.apps.values() for t in a["types"]} | {t for core in system.core.values() for t in core}
    return sorted(t for t in known if system.category(t) == target and system.supports(app, t))


def manual(path, pairs):
    if os.path.realpath(path).startswith("/nix/store/"):
        return "xdg.mimeApps.defaultApplications = {\n" + "".join('  "%s" = "%s";\n' % p for p in pairs) + "};"
    return "[" + DEFAULT + "]\n" + "\n".join("%s=%s" % p for p in pairs)


def choose(system, backup, pairs):
    todo = []
    for app, target in pairs:
        if app not in system.apps:
            return {"error": "missing"}
        todo += [(t, app) for t in expand(system, app, target)]
    changes = []

    def change(ini, section, key, value):
        before = ini.get(section, key)
        if before != value:
            ini.set(section, key, value)
            changes.append([ini.path, section, key, before, value])

    for t, app in todo:
        change(system.user, DEFAULT, t, app)
        for ini in [system.user] + system.overrides:
            for key in list(ini.values.get(DEFAULT, {})):
                if system.mime.canonical(key) == t:
                    change(ini, DEFAULT, key, app)
        removed = split(system.user.get(REMOVED, t) or "")
        if app in removed:
            change(system.user, REMOVED, t, "".join(a + ";" for a in removed if a != app) or None)
        if not system.registered(app, t):
            added = split(system.user.get(ADDED, t) or "")
            change(system.user, ADDED, t, "".join(a + ";" for a in [app] + added))
    return write(system, backup, changes, todo)


def write(system, backup, changes, todo):
    touched = [i for i in [system.user] + system.overrides if any(c[0] == i.path for c in changes)]
    for ini in touched:
        if not ini.writable():
            return {"error": "readonly", "path": ini.path, "lines": manual(ini.path, todo)}
    for ini in touched:
        copy = os.path.join(backup, os.path.basename(ini.path))
        if os.path.exists(ini.path) and not os.path.exists(copy):
            os.makedirs(backup, exist_ok=True)
            with open(ini.path, "rb") as source, open(copy, "wb") as out:
                out.write(source.read())
        ini.save()
    return {"changes": changes}


def restore(system, backup, changes):
    done, inis = [], {i.path: i for i in [system.user] + system.overrides}
    for path, section, key, before, after in reversed(changes):
        ini = inis.get(path)
        if ini and ini.get(section, key) == after:
            ini.set(section, key, before)
            done.append([path, section, key, after, before])
    return write(system, backup, done, [(c[2], c[4]) for c in done if c[1] == DEFAULT and c[4]])


def main():
    command, lang, backup, *rest = sys.argv[1:]
    system = System(lang)
    result = {}
    if command == "set":
        result = choose(system, backup, json.loads(rest[0]))
    elif command == "restore":
        result = restore(system, backup, json.loads(rest[0]))
    result.update(listing(System(lang) if rest else system))
    return result


try:
    answer = main()
except Exception as e:
    answer = {"error": "failed", "detail": "%s: %s" % (type(e).__name__, e)}
print(json.dumps(answer))
