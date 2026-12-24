import QtQuick
import QtQuick.Layouts

// VortexOS 2.0 ("Aether Tactile") Floating 3-Pill HUD Top Strip for Gaming & Energy Save modes
Item {
    id: bar
    property color accentColor: "#5E8BFF"
    signal toggleQuickMenu()

    height: 58

    property string clockText: Qt.formatTime(new Date(), "HH:mm")

    Timer {
        interval: 1000
        running: true
        repeat: true
        onTriggered: bar.clockText = Qt.formatTime(new Date(), "HH:mm")
    }

    RowLayout {
        anchors.fill: parent
        anchors.topMargin: 10
        anchors.bottomMargin: 6
        spacing: 12

        // Left Identity & Live GPU Pill
        Rectangle {
            height: 38
            implicitWidth: leftRow.implicitWidth + 24
            radius: 19
            color: "#CC13151B"
            border.width: 1
            border.color: "#24FFFFFF"

            RowLayout {
                id: leftRow
                anchors.centerIn: parent
                spacing: 10

                VortexLogo { width: 18; height: 18; accentColor: bar.accentColor }
                Text { text: "VORTEX OS"; color: "#F5F6FA"; font.pixelSize: 12.5; font.weight: Font.Bold; font.letterSpacing: 1.4 }
                Rectangle { width: 1; height: 14; color: "#22FFFFFF" }
                Text { text: vortex.gpuSummary; color: "#9AA2B8"; font.pixelSize: 11.5; font.weight: Font.Medium }
            }
        }

        Item { Layout.fillWidth: true }

        // Center Mode Island Capsule
        Rectangle {
            height: 38
            implicitWidth: modeSeg.implicitWidth + 10
            radius: 19
            color: "#CC13151B"
            border.width: 1
            border.color: "#26FFFFFF"

            SegmentedControl {
                id: modeSeg
                anchors.centerIn: parent
                accentColor: bar.accentColor
                currentValue: vortex.activeMode
                items: [
                    { value: "gaming", label: "GAMING" },
                    { value: "normal", label: "DESKTOP" },
                    { value: "energysave", label: "ENERGY SAVE" }
                ]
                onSelected: function(val) {
                    vortex.switchMode(val, false)
                }
            }
        }

        Item { Layout.fillWidth: true }

        // Right Telemetry & Quick HUD Pill
        Rectangle {
            height: 38
            implicitWidth: rightRow.implicitWidth + 22
            radius: 19
            color: "#CC13151B"
            border.width: 1
            border.color: "#24FFFFFF"

            RowLayout {
                id: rightRow
                anchors.centerIn: parent
                spacing: 10

                Text { text: vortex.powerLabel; color: "#A7B0C6"; font.pixelSize: 11.5; font.weight: Font.Medium }
                Rectangle { width: 1; height: 14; color: "#22FFFFFF" }
                Text { text: bar.clockText; color: "#F5F6FA"; font.pixelSize: 12; font.weight: Font.Bold }

                Rectangle {
                    height: 26
                    implicitWidth: hudTxt.implicitWidth + 20
                    radius: 13
                    color: hudMouse.containsMouse ? "#385E8BFF" : "#1C5E8BFF"
                    border.width: 1
                    border.color: "#555E8BFF"
                    Text { id: hudTxt; anchors.centerIn: parent; text: "Quick HUD"; color: "#F5F6FA"; font.pixelSize: 11.5; font.weight: Font.Bold }
                    MouseArea { id: hudMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: bar.toggleQuickMenu() }
                }
            }
        }
    }
}
