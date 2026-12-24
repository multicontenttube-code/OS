import QtQuick
import QtQuick.Layouts

// VortexOS 2.0 — Axis Animated Pixel Tactical Visor Drone Companion (Qt6/QML)
// Runs in the background ONLY in Desktop Mode; hidden by default until woken or summoned.
Item {
    id: axisRoot
    anchors.fill: parent
    z: 140

    property color accentColor: "#5E8BFF"
    property bool summoned: Boolean(vortex.axisState && (vortex.axisState.summoned || !vortex.axisState.auto_hide))
    property bool bubbleOpen: summoned
    property int animFrame: 0
    property bool guideActive: summoned && Boolean(vortex.axisState && vortex.axisState.guiding)
    property real cursorX: parent.width * 0.56
    property real cursorY: parent.height * 0.42
    property real hlX: cursorX - 130
    property real hlY: cursorY - 36
    property real hlW: 220
    property real hlH: 64

    visible: opacity > 0.01
    opacity: summoned ? 1.0 : 0.0
    Behavior on opacity { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }

    Timer {
        interval: 90
        running: axisRoot.summoned && axisRoot.visible
        repeat: true
        onTriggered: {
            axisRoot.animFrame = (axisRoot.animFrame + 1) % 360
            droneCanvas.requestPaint()
        }
    }

    // Axis's Glowing Corner-Bracket Targeting Highlight Reticle
    Rectangle {
        visible: axisRoot.guideActive
        x: axisRoot.hlX
        y: axisRoot.hlY
        width: axisRoot.hlW
        height: axisRoot.hlH
        radius: 14
        color: "#185E8BFF"
        border.width: 2
        border.color: axisRoot.accentColor
        z: 150

        Behavior on x { NumberAnimation { duration: 360; easing.type: Easing.OutCubic } }
        Behavior on y { NumberAnimation { duration: 360; easing.type: Easing.OutCubic } }

        Rectangle {
            anchors.left: parent.left
            anchors.bottom: parent.top
            anchors.bottomMargin: 6
            height: 22
            implicitWidth: hlLbl.implicitWidth + 16
            radius: 7
            color: "#F5F6FA"
            Text {
                id: hlLbl
                anchors.centerIn: parent
                text: "AXIS · " + ((vortex.axisState && vortex.axisState.callout) ? vortex.axisState.callout : "Guide")
                color: "#06080E"
                font.family: "monospace"
                font.pixelSize: 10
                font.weight: Font.Bold
            }
        }
    }

    // Axis's Own Animated Gliding Cursor
    Item {
        visible: axisRoot.guideActive
        x: axisRoot.cursorX
        y: axisRoot.cursorY
        z: 155

        Behavior on x { NumberAnimation { duration: 460; easing.type: Easing.OutCubic } }
        Behavior on y { NumberAnimation { duration: 460; easing.type: Easing.OutCubic } }

        Rectangle {
            width: 14; height: 14; radius: 3
            color: axisRoot.accentColor
            border.width: 2; border.color: "#F5F6FA"
            rotation: 45
        }
        Rectangle {
            x: 16; y: 12; height: 20; implicitWidth: curTxt.implicitWidth + 12; radius: 6
            color: axisRoot.accentColor
            Text { id: curTxt; anchors.centerIn: parent; text: "Axis"; color: "#06080E"; font.family: "monospace"; font.pixelSize: 10; font.weight: Font.Bold }
        }
    }

    // Draggable Pixel Drone + Dual Speech Bubble
    RowLayout {
        id: droneCluster
        x: Math.max(16, parent.width - width - 24)
        y: Math.max(70, parent.height - height - 96)
        spacing: 12
        z: 145

        // Dual YOU / AXIS Speech & Action Bubble (Wake-Word Only — no typing clutter)
        Rectangle {
            visible: axisRoot.bubbleOpen
            width: 344
            implicitHeight: bubCol.implicitHeight + 24
            radius: 18
            color: "#F211131B"
            border.width: 1
            border.color: "#38FFFFFF"
            clip: true

            ColumnLayout {
                id: bubCol
                anchors.fill: parent
                anchors.margins: 12
                spacing: 8

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 6
                    Rectangle {
                        height: 22
                        implicitWidth: Math.min(264, stTxt.implicitWidth + 14)
                        Layout.maximumWidth: 264
                        radius: 11
                        color: (vortex.axisState && vortex.axisState.mode === "listening") ? "#302DD4A0" : "#265E8BFF"
                        Text {
                            id: stTxt
                            anchors.verticalCenter: parent.verticalCenter
                            anchors.left: parent.left; anchors.right: parent.right
                            anchors.leftMargin: 7; anchors.rightMargin: 7
                            elide: Text.ElideRight
                            text: (vortex.axisState && vortex.axisState.status) ? vortex.axisState.status : "WAKE WORD · SAY AXIS"
                            color: (vortex.axisState && vortex.axisState.mode === "listening") ? "#6EE7B7" : "#8FA8FF"
                            font.family: "monospace"; font.pixelSize: 9.5; font.weight: Font.Bold
                        }
                    }
                    Item { Layout.fillWidth: true }
                    Rectangle {
                        width: 22; height: 22; radius: 7; color: "#18FFFFFF"
                        Text { anchors.centerIn: parent; text: "×"; color: "#F5F6FA"; font.pixelSize: 12 }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: vortex.dismissAxis() }
                    }
                }

                Rectangle {
                    Layout.fillWidth: true; implicitHeight: youRow.implicitHeight + 14; radius: 10
                    color: "#0DFFFFFF"; border.width: 1; border.color: "#14FFFFFF"
                    RowLayout {
                        id: youRow; anchors.fill: parent; anchors.margins: 7; spacing: 8
                        Text { text: "YOU"; color: "#8E98B4"; font.family: "monospace"; font.pixelSize: 9.5; font.weight: Font.Bold }
                        Text {
                            Layout.fillWidth: true; wrapMode: Text.WordWrap; color: "#F5F6FA"; font.pixelSize: 11.5
                            text: (vortex.axisState && vortex.axisState.heard) ? vortex.axisState.heard : "Waiting for wake word (\"Axis\" / \"Hey Axis\")..."
                        }
                    }
                }

                Rectangle {
                    Layout.fillWidth: true; implicitHeight: aiRow.implicitHeight + 14; radius: 10
                    color: "#1B5E8BFF"; border.width: 1; border.color: "#445E8BFF"
                    RowLayout {
                        id: aiRow; anchors.fill: parent; anchors.margins: 7; spacing: 8
                        Text { text: "AXIS"; color: "#8FA8FF"; font.family: "monospace"; font.pixelSize: 9.5; font.weight: Font.Bold }
                        Text {
                            Layout.fillWidth: true; wrapMode: Text.WordWrap; color: "#F5F6FA"; font.pixelSize: 11.5
                            text: (vortex.axisState && vortex.axisState.reply) ? vortex.axisState.reply : "Standing by. Brain slot ready for your model."
                        }
                    }
                }
            }
        }

        // Animated 24x24 Pixel Tactical Visor Drone Tile
        Rectangle {
            width: 68
            height: 74
            radius: 18
            color: "#CC0F1118"
            border.width: 1
            border.color: drM.containsMouse ? axisRoot.accentColor : "#555E8BFF"

            ColumnLayout {
                anchors.centerIn: parent
                spacing: 2

                Canvas {
                    id: droneCanvas
                    width: 48
                    height: 48
                    smooth: false
                    onPaint: {
                        var ctx = getContext("2d")
                        ctx.clearRect(0, 0, width, height)
                        var s = 2
                        var bob = (axisRoot.animFrame % 24 < 12) ? 0 : 1
                        var mode = (vortex.axisState && vortex.axisState.mode) ? vortex.axisState.mode : "sleeping"
                        var glow = mode === "listening" ? "#2DD4A0" : "#5E8BFF"
                        function px(x, y, w, h, c) { ctx.fillStyle = c; ctx.fillRect(x * s, (y + bob) * s, w * s, h * s) }
                        px(11, 2, 2, 3, "#636A80")
                        px(11, 1, 2, 1, (axisRoot.animFrame % 12 < 6) ? glow : "#989FB4")
                        px(6, 5, 12, 1, "#3A4154")
                        px(5, 6, 14, 1, "#262B38")
                        px(4, 7, 16, 9, "#191D28")
                        px(5, 16, 14, 1, "#12151E")
                        px(2, 9, 2, 5, "#2A3040")
                        px(20, 9, 2, 5, "#2A3040")
                        px(6, 8, 12, 6, "#07090F")
                        px(8, 10, 3, 2, glow)
                        px(13, 10, 3, 2, glow)
                        px(9, 10, 1, 1, "#F5F6FA")
                        px(14, 10, 1, 1, "#F5F6FA")
                        px(9, 18, 2, (axisRoot.animFrame % 6 < 3) ? 2 : 1, glow)
                        px(13, 18, 2, (axisRoot.animFrame % 6 < 3) ? 1 : 2, glow)
                    }
                    Component.onCompleted: requestPaint()
                }

                Text {
                    Layout.alignment: Qt.AlignHCenter
                    text: "AXIS"
                    color: "#C6D4FF"
                    font.family: "monospace"
                    font.pixelSize: 8.5
                    font.weight: Font.Bold
                    font.letterSpacing: 1.4
                }
            }

            MouseArea {
                id: drM
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: axisRoot.bubbleOpen = !axisRoot.bubbleOpen
            }
        }
    }
}
