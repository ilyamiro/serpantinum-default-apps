import QtQuick
import QtQuick.Layouts
import qs
import qs.sdk
import qs.reusables

SettingsCard {
    id: card

    readonly property var main: plugin ? plugin.main : null
    readonly property var categories: [
        { "id": "browser", "label": plugin.t("browser", "Browser") },
        { "id": "email", "label": plugin.t("email", "Email") },
        { "id": "folders", "label": plugin.t("folders", "Folders") },
        { "id": "pictures", "label": plugin.t("pictures", "Pictures") },
        { "id": "videos", "label": plugin.t("videos", "Videos") },
        { "id": "music", "label": plugin.t("music", "Music") },
        { "id": "pdf", "label": "PDF" },
        { "id": "text", "label": plugin.t("text", "Text") },
        { "id": "archives", "label": plugin.t("archives", "Archives") }
    ]
    property bool counted: false

    function s(value) {
        return rootObj ? rootObj.s(value) : value;
    }

    function shortName(id) {
        const type = main.type(id);
        if (type && type.exts.length > 0) return type.exts[0];
        return id.slice(id.indexOf("/") + 1);
    }

    function shortNames(ids) {
        return ids.slice(0, 6).map(shortName).join(", ") + (ids.length > 6 ? "…" : "");
    }

    function typeName(type) {
        if (type.id.startsWith("x-scheme-handler/")) return plugin.t("links", "{name} links").replace("{name}", shortName(type.id));
        return type.name || type.id;
    }

    function openApps(target) {
        appsLoader.active = true;
        appsLoader.item.target = target;
        appsLoader.item.openPicker();
    }

    function openTypes(category) {
        typesLoader.active = true;
        typesLoader.item.category = category;
        typesLoader.item.openPicker();
    }

    function count() {
        if (!main || active === counted) return;
        counted = active;
        main.watchers += active ? 1 : -1;
    }

    onActiveChanged: count()
    Component.onCompleted: count()
    Component.onDestruction: if (counted && main) main.watchers--

    SettingsRow {
        rootObj: card.rootObj
        settingId: "default_apps"
        searchKeywords: "default apps open with mime browser email files pictures video music pdf text archive " + card.categories.map(c => c.label).join(" ")
        icon: "󰀻"
        title: card.plugin.t("name", "Default apps")
        description: {
            if (!card.main) return "";
            if (card.main.problem !== "") return card.main.problem;
            if (card.main.strays.length > 0) return card.plugin.t("split", "Still open in another app: {types}").replace("{types}", card.shortNames(card.main.strays.map(p => p[1])));
            return card.plugin.t("hint", "Choose what opens your links and files");
        }
        descriptionColor: card.main && card.main.problem !== "" ? ThemeBackend.red : ThemeBackend.subtext0

        ClickButton {
            visible: card.main !== null && card.main.history.length > 0
            implicitHeight: card.s(32)
            cornerRadius: ThemeBackend.borderRadius
            horizontalPadding: card.s(14)
            textFontSize: card.s(11)
            iconFontSize: card.s(14)
            buttonIcon: "󰕌"
            buttonText: card.plugin.t("undo", "Undo")
            accentColor: ThemeBackend.surface1
            textColor: ThemeBackend.text
            onClicked: card.main.undo()
        }

        ClickButton {
            visible: card.main !== null && card.main.info !== null
            implicitHeight: card.s(32)
            cornerRadius: ThemeBackend.borderRadius
            horizontalPadding: card.s(14)
            textFontSize: card.s(11)
            buttonText: card.plugin.t("types", "File types")
            accentColor: ThemeBackend.surface1
            textColor: ThemeBackend.text
            onClicked: card.openTypes("")
        }

        ClickButton {
            visible: card.main !== null && card.main.strays.length > 0
            implicitHeight: card.s(32)
            cornerRadius: ThemeBackend.borderRadius
            horizontalPadding: card.s(14)
            textFontSize: card.s(11)
            buttonText: card.plugin.t("fix", "Fix")
            accentColor: ThemeBackend.mauve
            textColor: ThemeBackend.crust
            onClicked: card.main.choose(card.main.strays)
        }

        bottomContent: GridLayout {
            Layout.fillWidth: true
            visible: card.main !== null && card.main.info !== null
            layoutDirection: I18n.layoutDirection
            columns: card.width < card.s(560) ? 2 : 3
            columnSpacing: card.s(6)
            rowSpacing: card.s(6)
            uniformCellWidths: true

            Repeater {
                model: card.categories

                SettingsRow {
                    id: tile

                    required property var modelData
                    readonly property var entry: card.main ? card.main.category(modelData.id) : null
                    readonly property string app: entry ? entry.app : ""
                    readonly property var others: entry ? entry.strays.map(t => card.main.type(t)?.app || "").filter((a, i, all) => all.indexOf(a) === i && a !== "") : []

                    rootObj: card.rootObj
                    searchable: false
                    clickable: true
                    stackBelowWidth: 0
                    baseColor: Qt.alpha(ThemeBackend.surface1, 0.25)
                    hoverColor: Qt.alpha(ThemeBackend.surface1, 0.6)
                    horizontalPadding: card.s(12)
                    verticalPadding: card.s(10)
                    onClicked: card.openApps(modelData.id)

                    customLeftContent: RowLayout {
                        layoutDirection: I18n.layoutDirection
                        spacing: card.s(10)

                        AppIcon {
                            size: card.s(30)
                            source: card.main ? card.main.appIcon(tile.app) : ""
                            letter: tile.app !== "" ? card.main.appName(tile.app).charAt(0).toUpperCase() : "?"
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: card.s(1)

                            PluginText {
                                Layout.fillWidth: true
                                text: tile.modelData.label
                                color: ThemeBackend.subtext0
                                font.pixelSize: card.s(10)
                                horizontalAlignment: I18n.textAlignment
                                elide: Text.ElideRight
                            }

                            PluginText {
                                Layout.fillWidth: true
                                text: tile.app !== "" ? card.main.appName(tile.app) : card.plugin.t("none", "No app")
                                textFormat: Text.PlainText
                                color: tile.app !== "" ? ThemeBackend.text : ThemeBackend.subtext0
                                font.pixelSize: card.s(12)
                                font.weight: Font.Medium
                                horizontalAlignment: I18n.textAlignment
                                elide: Text.ElideRight
                            }
                        }
                    }

                    Repeater {
                        model: tile.others.slice(0, 2)

                        AppIcon {
                            required property string modelData
                            size: card.s(16)
                            opacity: 0.7
                            source: card.main.appIcon(modelData)
                            letter: card.main.appName(modelData).charAt(0).toUpperCase()
                        }
                    }
                }
            }
        }
    }

    Loader {
        id: appsLoader
        active: false
        visible: false

        sourceComponent: SearchableListPicker {
            id: appPicker

            property string target: ""
            readonly property var category: card.main ? card.main.category(target) : null
            readonly property var type: card.main ? card.main.type(target) : null
            readonly property string current: category ? category.app : (type ? type.app : "")

            rootObj: card.rootObj
            showHeader: true
            showCloseButton: false
            title: category ? card.categories.find(c => c.id === target).label : (type ? card.typeName(type) : "")
            maxRows: Math.max(2, Math.min(7, items.length))
            emptyText: items.length === 0 ? card.plugin.t("no_apps", "No installed app can open this") : I18n.t("guide.dock.picker.empty", "No matching applications")
            isSelectedFn: item => item.id === current
            items: {
                if (!category && !type) return [];
                return (category ? category.apps : type.apps.map(a => ({ "id": a, "missing": [] }))).map(row => {
                    const app = card.main.apps[row.id] || {};
                    let note = row.id.replace(/\.desktop$/, "");
                    if (row.missing.length > 0) note = card.plugin.t("cannot", "Does not open {types}").replace("{types}", card.shortNames(row.missing));
                    else if (app.terminal) note = card.plugin.t("terminal", "Runs in a terminal");
                    return { "id": row.id, "title": app.name || row.id, "subtitle": note, "iconSource": card.main.appIcon(row.id) };
                });
            }
            onItemToggled: item => {
                card.main.choose([[item.id, target]]);
                close();
            }

            ClickButton {
                Layout.fillWidth: true
                visible: appPicker.category !== null
                implicitHeight: card.s(34)
                cornerRadius: ThemeBackend.borderRadius
                textFontSize: card.s(11)
                buttonText: card.plugin.t("types", "File types")
                accentColor: ThemeBackend.surface0
                textColor: ThemeBackend.text
                onClicked: {
                    appPicker.close();
                    card.openTypes(appPicker.target);
                }
            }
        }
    }

    Loader {
        id: typesLoader
        active: false
        visible: false

        sourceComponent: SearchableListPicker {
            property string category: ""

            rootObj: card.rootObj
            showHeader: true
            showCloseButton: false
            title: category !== "" ? card.categories.find(c => c.id === category).label : card.plugin.t("types", "File types")
            placeholderText: card.plugin.t("search", "Search file types...")
            emptyText: card.plugin.t("nothing", "Nothing found")
            isSelectedFn: () => false
            items: (card.main ? card.main.types : []).filter(t => category === "" || t.category === category).map(t => ({
                "id": t.id,
                "title": card.typeName(t),
                "subtitle": t.exts.map(e => "." + e).concat([t.app !== "" ? card.main.appName(t.app) : card.plugin.t("none", "No app")]).join("  "),
                "iconSource": card.main.appIcon(t.app)
            }))
            onItemToggled: item => card.openApps(item.id)
        }
    }

    Loader {
        active: card.active && card.main !== null && card.main.readOnly !== null
        visible: false

        sourceComponent: GuideModal {
            rootObj: card.rootObj
            focus: true
            title: card.plugin.t("name", "Default apps")
            onClosed: Qt.callLater(() => card.main.readOnly = null)
            Component.onCompleted: open()

            PluginText {
                Layout.fillWidth: true
                text: card.plugin.t("read_only", "{path} is read-only. Add this to your configuration:").replace("{path}", card.main.readOnly.path)
                textFormat: Text.PlainText
                font.pixelSize: card.s(12)
                horizontalAlignment: I18n.textAlignment
                wrapMode: Text.Wrap
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: Math.min(lines.implicitHeight + card.s(24), card.s(260))
                color: ThemeBackend.surface0
                radius: ThemeBackend.borderRadius
                clip: true

                Flickable {
                    anchors.fill: parent
                    anchors.margins: card.s(12)
                    contentHeight: lines.implicitHeight
                    contentWidth: lines.implicitWidth
                    boundsBehavior: Flickable.StopAtBounds

                    TextEdit {
                        id: lines
                        text: card.main.readOnly ? card.main.readOnly.lines : ""
                        textFormat: TextEdit.PlainText
                        readOnly: true
                        color: ThemeBackend.text
                        font.family: ThemeBackend.fontFamily
                        font.pixelSize: card.s(11)
                    }
                }
            }

            ClickButton {
                Layout.alignment: Qt.AlignRight
                implicitHeight: card.s(34)
                cornerRadius: ThemeBackend.borderRadius
                horizontalPadding: card.s(16)
                textFontSize: card.s(11)
                buttonText: card.plugin.t("copy", "Copy")
                accentColor: ThemeBackend.mauve
                textColor: ThemeBackend.crust
                onClicked: {
                    lines.selectAll();
                    lines.copy();
                    lines.deselect();
                }
            }
        }
    }
}
