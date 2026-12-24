import QtQuick
import QtQuick.Layouts

// Swiss-precision segmented control (.seg) matching VortexOS Console tokens
Rectangle {
    id: seg
    property var items: []          // [{ value: "...", label: "..." }]
    property var currentValue: ""
    property color accentColor: "#7B6CFF"
    signal selected(var value)

    implicitHeight: row.implicitHeight + 6
    implicitWidth: row.implicitWidth + 6
    radius: 10
    color: "#9E12122A"
    border.width: 1
    border.color: "#17FFFFFF"

    RowLayout {
        id: row
        anchors.centerIn: parent
        spacing: 2

        Repeater {
            model: seg.items
            delegate: Rectangle {
                required property var modelData
                readonly property bool isSelected: String(seg.currentValue) === String(modelData.value)
                height: 26
                implicitWidth: lbl.implicitWidth + 24
                radius: 6
                color: isSelected ? seg.accentColor : "transparent"

                Behavior on color { ColorAnimation { duration: 180 } }

                Text {
                    id: lbl
                    anchors.centerIn: parent
                    text: modelData.label
                    color: isSelected ? "#07070D" : "#9C9CBC"
                    font.pixelSize: 11
                    font.weight: Font.DemiBold
                }

                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: seg.selected(modelData.value)
                }
            }
        }
    }
}
