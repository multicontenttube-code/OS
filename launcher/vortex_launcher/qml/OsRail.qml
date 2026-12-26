import QtQuick
import QtQuick.Layouts

// VortexOS 2.0 ("Aether Tactile") Floating Glass Spine for Gaming Mode
Rectangle {
    id: rail
    property color accentColor: "#5E8BFF"
    property string activeNav: "all"
    signal navSelected(string navKey)
    signal switchDesktop()
    signal openHud()

    width: 66
    radius: 22
    color: "#CC11131B"
    border.width: 1
    border.color: "#24FFFFFF"

    // Top subtle specular rim
    Rectangle {
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.leftMargin: 14
        anchors.rightMargin: 14
        height: 1
        color: "#2CFFFFFF"
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.topMargin: 14
        anchors.bottomMargin: 14
        spacing: 8

        Repeater {
            model: [
                { key: "all", code: "ALL", ico: "layout-grid" },
                { key: "windows", code: "WIN", ico: "monitor" },
                { key: "linux", code: "LNX", ico: "terminal" },
                { key: "android", code: "AND", ico: "smartphone" }
            ]
            delegate: Rectangle {
                required property var modelData
                readonly property bool isOn: rail.activeNav === modelData.key
                Layout.alignment: Qt.AlignHCenter
                width: 46
                height: 46
                radius: 15
                color: isOn ? "#2E5E8BFF" : (btnMouse.containsMouse ? "#18FFFFFF" : "transparent")
                border.width: isOn ? 1 : 0
                border.color: isOn ? "#665E8BFF" : "transparent"

                Behavior on color { ColorAnimation { duration: 160 } }

                ColumnLayout {
                    anchors.centerIn: parent
                    spacing: 2
                    Image {
                        Layout.alignment: Qt.AlignHCenter
                        Layout.preferredWidth: 16; Layout.preferredHeight: 16
                        fillMode: Image.PreserveAspectFit
                        source: vortex.uiIconUri(modelData.ico)
                        opacity: isOn ? 1.0 : (btnMouse.containsMouse ? 0.95 : 0.65)
                    }
                    Text {
                        Layout.alignment: Qt.AlignHCenter
                        text: modelData.code
                        color: isOn ? "#F5F6FA" : (btnMouse.containsMouse ? "#D4DAE8" : "#848DA4")
                        font.pixelSize: 9
                        font.weight: Font.Bold
                        font.letterSpacing: 0.6
                    }
                }

                MouseArea {
                    id: btnMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: rail.navSelected(modelData.key)
                }
            }
        }

        Rectangle {
            Layout.alignment: Qt.AlignHCenter
            width: 28
            height: 1
            color: "#1EFFFFFF"
            Layout.topMargin: 4
            Layout.bottomMargin: 4
        }

        // 1-click Normal Desktop trigger
        Rectangle {
            Layout.alignment: Qt.AlignHCenter
            width: 46
            height: 46
            radius: 15
            color: deskMouse.containsMouse ? "#2A5E8BFF" : "#12FFFFFF"
            border.width: 1
            border.color: deskMouse.containsMouse ? "#5E8BFF" : "#1CFFFFFF"

            ColumnLayout {
                anchors.centerIn: parent
                spacing: 2
                Image { Layout.alignment: Qt.AlignHCenter; Layout.preferredWidth: 15; Layout.preferredHeight: 15; fillMode: Image.PreserveAspectFit; source: vortex.uiIconUri("layers") }
                Text { Layout.alignment: Qt.AlignHCenter; text: "DESK"; color: "#8FA8FF"; font.pixelSize: 8; font.weight: Font.Bold }
            }

            MouseArea {
                id: deskMouse
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: rail.switchDesktop()
            }
        }

        Item { Layout.fillHeight: true }

        // Quick HUD trigger orb
        Rectangle {
            Layout.alignment: Qt.AlignHCenter
            width: 46
            height: 46
            radius: 15
            color: hudM.containsMouse ? "#2E5E8BFF" : "#12FFFFFF"
            border.width: 1
            border.color: hudM.containsMouse ? "#5E8BFF" : "#1CFFFFFF"

            ColumnLayout {
                anchors.centerIn: parent
                spacing: 2
                Image { Layout.alignment: Qt.AlignHCenter; Layout.preferredWidth: 15; Layout.preferredHeight: 15; fillMode: Image.PreserveAspectFit; source: vortex.uiIconUri("sliders-horizontal") }
                Text { Layout.alignment: Qt.AlignHCenter; text: "HUD"; color: "#F5F6FA"; font.pixelSize: 8; font.weight: Font.Bold }
            }

            MouseArea {
                id: hudM
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: rail.openHud()
            }
        }
    }
}
