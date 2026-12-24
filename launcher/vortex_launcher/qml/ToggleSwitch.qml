import QtQuick

// Exact 44x24 pill switch (16px knob, 150ms slide) from VortexOS Console tokens
Rectangle {
    id: sw
    property bool checked: false
    property color accentColor: "#7B6CFF"
    signal toggled()

    width: 44
    height: 24
    radius: 12
    color: checked ? accentColor : "#9E12122A"
    border.width: 1
    border.color: checked ? accentColor : "#17FFFFFF"

    Behavior on color { ColorAnimation { duration: 150 } }

    Rectangle {
        width: 16
        height: 16
        radius: 8
        y: 4
        x: sw.checked ? 24 : 4
        color: sw.checked ? "#07070D" : "#9C9CBC"

        Behavior on x { NumberAnimation { duration: 150; easing.type: Easing.OutCubic } }
        Behavior on color { ColorAnimation { duration: 150 } }
    }

    MouseArea {
        anchors.fill: parent
        cursorShape: Qt.PointingHandCursor
        onClicked: sw.toggled()
    }
}
