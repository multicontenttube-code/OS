import QtQuick
import QtQuick.Layouts

// VortexOS 2.0 ("Aether Tactile") Circular Eco Horizon Energy Save Cockpit
// Features a 184px sweeping circular Jade endurance ring + 4 matte eco guard tiles + low-wattage library.
Item {
    id: energy
    property color accentColor: "#2DD4A0"
    signal switchToGaming()
    signal switchToDesktop()
    signal requestLock()

    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#091513" }
            GradientStop { position: 1.0; color: "#050809" }
        }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 24
        spacing: 18

        // Eco Horizon Floating Header Bar (matches browser preview #env-energy)
        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            Image { Layout.preferredWidth: 20; Layout.preferredHeight: 20; fillMode: Image.PreserveAspectFit; source: vortex.uiIconUri("battery-charging") }
            Text { text: "VortexOS Eco Horizon"; color: "#F5F6FA"; font.pixelSize: 16; font.weight: Font.Bold }
            Item { Layout.fillWidth: true }
            Rectangle {
                height: 34; implicitWidth: edT.implicitWidth + 24; radius: 17
                color: edM.containsMouse ? "#28FFFFFF" : "#B810161A"; border.width: 1; border.color: "#2AFFFFFF"
                Text { id: edT; anchors.centerIn: parent; text: "Return to Desktop"; color: "#F5F6FA"; font.pixelSize: 12; font.weight: Font.DemiBold }
                MouseArea { id: edM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: energy.switchToDesktop() }
            }
            Rectangle {
                height: 34; implicitWidth: egT.implicitWidth + 24; radius: 17
                color: egM.containsMouse ? "#2E5E8BFF" : "#B810161A"; border.width: 1; border.color: "#2AFFFFFF"
                Text { id: egT; anchors.centerIn: parent; text: "Gaming Mode"; color: "#F5F6FA"; font.pixelSize: 12; font.weight: Font.DemiBold }
                MouseArea { id: egM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: energy.switchToGaming() }
            }
            Rectangle {
                height: 34; implicitWidth: elT.implicitWidth + 24; radius: 17
                color: elM.containsMouse ? "#28FFFFFF" : "#B810161A"; border.width: 1; border.color: "#2AFFFFFF"
                Text { id: elT; anchors.centerIn: parent; text: "Lock"; color: "#F5F6FA"; font.pixelSize: 12; font.weight: Font.DemiBold }
                MouseArea { id: elM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: energy.requestLock() }
            }
        }

        // Eco Horizon Hero Card with Circular SVG/Canvas Battery Endurance Ring
        Rectangle {
            Layout.fillWidth: true
            height: 228
            radius: 24
            color: "#CC0B1114"
            border.width: 1
            border.color: "#402DD4A0"

            RowLayout {
                anchors.fill: parent
                anchors.margins: 26
                spacing: 28

                // 184px Circular Battery Endurance Ring
                Item {
                    width: 176
                    height: 176

                    Canvas {
                        id: ecoRing
                        anchors.fill: parent
                        onPaint: {
                            var ctx = getContext("2d")
                            ctx.clearRect(0, 0, width, height)
                            var cx = width / 2, cy = height / 2, r = 74
                            ctx.lineWidth = 10
                            ctx.lineCap = "round"
                            // Subtle outer track
                            ctx.beginPath()
                            ctx.arc(cx, cy, r, 0, Math.PI * 2)
                            ctx.strokeStyle = "rgba(255,255,255,0.08)"
                            ctx.stroke()
                            // Sweeping Jade Battery Arc (64%)
                            ctx.beginPath()
                            ctx.arc(cx, cy, r, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * 0.64)
                            ctx.strokeStyle = "#2DD4A0"
                            ctx.stroke()
                        }
                        Component.onCompleted: requestPaint()
                    }

                    ColumnLayout {
                        anchors.centerIn: parent
                        spacing: 2
                        Text {
                            Layout.alignment: Qt.AlignHCenter
                            text: "ECO HORIZON"
                            color: "#6EE7B7"
                            font.pixelSize: 10
                            font.weight: Font.Bold
                            font.letterSpacing: 1.5
                        }
                        Text {
                            Layout.alignment: Qt.AlignHCenter
                            text: vortex.powerLabel.replace("Battery ", "")
                            color: "#F5F6FA"
                            font.pixelSize: 34
                            font.weight: Font.ExtraBold
                        }
                        Text {
                            Layout.alignment: Qt.AlignHCenter
                            text: vortex.packagePower
                            color: "#2DD4A0"
                            font.pixelSize: 13
                            font.weight: Font.Bold
                        }
                    }
                }

                // Endurance Summary
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 6

                    Text {
                        text: "LOW-LUMINANCE ENDURANCE SHELL"
                        color: "#2DD4A0"
                        font.pixelSize: 11
                        font.weight: Font.Bold
                        font.letterSpacing: 1.8
                    }
                    Text {
                        text: vortex.batteryEta
                        color: "#F5F6FA"
                        font.pixelSize: 34
                        font.weight: Font.ExtraBold
                    }
                    Text {
                        text: vortex.gpuSummary + "  ·  " + vortex.gpuTemp + "  ·  " + vortex.gpuClock
                        color: "#9AA2B8"
                        font.pixelSize: 13
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                    }
                }

                // 4 Matte Eco Guard Tiles
                GridLayout {
                    Layout.preferredWidth: 420
                    columns: 2
                    columnSpacing: 10
                    rowSpacing: 10

                    Repeater {
                        model: [
                            { k: "CPU SCHEDULER", v: "scx_lavd · Powersave" },
                            { k: "ANDROID SUBSYSTEM", v: vortex.waydroidRunning ? "Waydroid Active" : "Waydroid Frozen (0 W)" },
                            { k: "TURBO & PCIE ASPM", v: "Turbo Off · SuperSave" },
                            { k: "DISPLAY & FPS CAP", v: "60 Hz · " + (vortex.fpsLimit > 0 ? vortex.fpsLimit + " FPS" : "30 FPS") }
                        ]
                        delegate: Rectangle {
                            required property var modelData
                            Layout.fillWidth: true
                            height: 74
                            radius: 14
                            color: "#B010161A"
                            border.width: 1
                            border.color: "#2A2DD4A0"

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 12
                                spacing: 4
                                Text { text: modelData.k; color: "#7E8B98"; font.pixelSize: 10; font.weight: Font.Bold; font.letterSpacing: 1.0 }
                                Text { text: modelData.v; color: "#E6FAF2"; font.pixelSize: 13; font.weight: Font.Bold; elide: Text.ElideRight; Layout.fillWidth: true }
                            }
                        }
                    }
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            ColumnLayout {
                spacing: 2
                Text { text: "Battery-Friendly Library"; color: "#F5F6FA"; font.pixelSize: 20; font.weight: Font.Bold }
                Text { text: "Low-wattage titles capped at 30–40 FPS for maximum unplugged runtime"; color: "#8E98B4"; font.pixelSize: 12 }
            }
            Item { Layout.fillWidth: true }
            Rectangle {
                height: 40
                implicitWidth: 214
                radius: 20
                color: gM.containsMouse ? "#2DD4A0" : "#1F2DD4A0"
                border.width: 1
                border.color: "#552DD4A0"
                Text {
                    anchors.centerIn: parent
                    text: "Switch to Gaming Mode  ->"
                    color: gM.containsMouse ? "#06080E" : "#D1FAE5"
                    font.pixelSize: 12
                    font.weight: Font.Bold
                }
                MouseArea { id: gM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: energy.switchToGaming() }
            }
        }

        GridView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            readonly property int columns: Math.max(2, Math.floor((width + 16) / 210))
            cellWidth: Math.floor(width / columns)
            cellHeight: 230
            model: (vortex.games || []).slice(0, 6)

            delegate: Item {
                width: GridView.view.cellWidth
                height: GridView.view.cellHeight
                GameCard {
                    anchors.fill: parent
                    anchors.margins: 8
                    gameData: modelData
                    accentColor: energy.accentColor
                    selected: modelData && modelData.id === vortex.selectedGameId
                    onActivated: vortex.selectGame(modelData.id)
                    onLaunched: vortex.launchGameById(modelData.id)
                }
            }
        }
    }
}
