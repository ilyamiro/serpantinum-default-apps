import QtQuick
import QtQuick.Window
import qs
import qs.sdk

Item {
    id: root

    property string source: ""
    property string letter: ""
    property real size: 28

    implicitWidth: size
    implicitHeight: size

    Image {
        id: image
        anchors.fill: parent
        source: root.source
        sourceSize: Qt.size(Math.ceil(root.size * Screen.devicePixelRatio), Math.ceil(root.size * Screen.devicePixelRatio))
        fillMode: Image.PreserveAspectFit
        asynchronous: true
        retainWhileLoading: true
        mipmap: true
        visible: status === Image.Ready && !AppMatcher.iconMissing(image)
    }

    PluginText {
        anchors.centerIn: parent
        visible: !image.visible && image.status !== Image.Loading
        text: root.letter
        color: ThemeBackend.subtext0
        font.pixelSize: Math.round(root.size * 0.6)
        font.bold: true
    }
}
