import QtQuick
import Quickshell
import Quickshell.Io
import qs
import qs.sdk

PluginMain {
    id: root

    property var info: null
    property string problem: ""
    property var readOnly: null
    property var history: []
    property var queue: []
    property bool busy: false
    property int watchers: 0
    readonly property string language: I18n.currentLang
    readonly property bool allowed: plugin !== null && plugin.permissions.has("exec")

    readonly property var apps: info ? info.apps : ({})
    readonly property var types: info ? info.types : []
    readonly property var strays: {
        const out = [];
        if (info) for (const c of info.categories) for (const t of c.strays) out.push([c.app, t]);
        return out;
    }

    function category(id) {
        return info ? info.categories.find(c => c.id === id) || null : null;
    }

    function type(id) {
        return types.find(t => t.id === id) || null;
    }

    function appName(id) {
        return apps[id] ? apps[id].name : "";
    }

    function appIcon(id) {
        return apps[id] ? AppMatcher.iconSource(apps[id].icon) : "";
    }

    function refresh() {
        if (!queue.some(job => job[0] === "list")) run("list");
    }

    function choose(pairs) {
        run("set", pairs);
    }

    function undo() {
        if (history.length === 0) return;
        const last = history[history.length - 1];
        history = history.slice(0, -1);
        run("restore", last);
    }

    function run(command, data) {
        queue = queue.concat([[command, data]]);
        next();
    }

    function next() {
        if (busy || queue.length === 0) return;
        const [command, data] = queue[0];
        queue = queue.slice(1);
        const argv = ["timeout", "20", "python3", "-I", plugin.path + "/defaults.py", command, language, plugin.dataDir];
        busy = plugin.exec(data ? argv.concat([JSON.stringify(data)]) : argv, (code, out, err) => {
            busy = false;
            finish(command, data, code, out, err);
            next();
        });
        if (!busy) {
            info = null;
            queue = [];
            problem = plugin.t("no_exec", "Allow this plugin to run programs in Settings → Plugins");
        }
    }

    function finish(command, data, code, out, err) {
        let answer = null;
        try { answer = JSON.parse(out); } catch (e) { answer = { "error": "failed", "detail": err.trim() || "exit " + code }; }
        if (answer.types) info = answer;
        if (answer.changes && answer.changes.length > 0 && command === "set") history = history.concat([answer.changes]).slice(-20);
        if (answer.error && command === "restore") history = history.concat([data]);
        if (answer.error === "readonly") readOnly = answer;
        if (code === 127) problem = plugin.t("no_python", "Install python3 to use this");
        else if (answer.error === "failed") problem = plugin.t("failed", "Something went wrong: {error}").replace("{error}", answer.detail);
        else problem = "";
        if (answer.detail) plugin.log.warn(answer.detail);
    }

    onWatchersChanged: if (watchers === 1) refresh()
    onAllowedChanged: if (watchers > 0) refresh()
    onLanguageChanged: if (watchers > 0) refresh()

    Connections {
        target: root.watchers > 0 ? AppMatcher : null
        function onIndexChanged() { root.refresh(); }
    }

    FileView {
        path: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/mimeapps.list"
        preload: false
        printErrors: false
        watchChanges: root.watchers > 0
        onFileChanged: root.refresh()
    }
}
