import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// VortexOS 2.0 ("Aether Tactile") Editorial Asymmetric Lock Screen
// Left-aligned sculptural clock + vertical glass hairline + 3 tactile mode cartridges,
// keeping the right 2/3 of the 4K KDE wallpaper completely unobstructed.
Item {
    id: lockRoot
    property bool locked: false
    signal unlocked(string targetMode)
    signal requestSwitchOs()

    anchors.fill: parent
    z: 800
    visible: opacity > 0.01
    opacity: locked ? 1.0 : 0.0

    Behavior on opacity { NumberAnimation { duration: 400; easing.type: Easing.OutCubic } }

    property string targetMode: "normal"
    property string timeText: Qt.formatTime(new Date(), vortex.clock24h ? "HH:mm" : "h:mm AP")
    property string dateText: Qt.formatDate(new Date(), "dddd, MMMM d")

    Timer {
        interval: 1000
        running: lockRoot.locked
        repeat: true
        onTriggered: {
            lockRoot.timeText = Qt.formatTime(new Date(), vortex.clock24h ? "HH:mm" : "h:mm AP")
            lockRoot.dateText = Qt.formatDate(new Date(), "dddd, MMMM d")
        }
    }

    // Real 4K KDE Plasma Wallpaper
    Image {
        anchors.fill: parent
        source: vortex.wallpaperUri
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }

    // Editorial Left-Weighted Readability Scrim (leaves right 60% crisp)
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0.0; color: "#D6030509" }
            GradientStop { position: 0.42; color: "#82060810" }
            GradientStop { position: 0.72; color: "#22060810" }
            GradientStop { position: 1.0; color: "#14030509" }
        }
    }

    // Top-right minimal hardware & power capsule cluster (Stealth Lock Screen — zero Axis clutter!)
    RowLayout {
        anchors.top: parent.top
        anchors.right: parent.right
        anchors.margins: 24
        spacing: 10

        Rectangle {
            height: 34; implicitWidth: oobeLbl.implicitWidth + 24; radius: 17
            color: oobeMouse.containsMouse ? "#28FFFFFF" : "#B812141C"
            border.width: 1; border.color: "#22FFFFFF"
            Text { id: oobeLbl; anchors.centerIn: parent; text: "Welcome"; color: "#E8ECF4"; font.pixelSize: 11.5; font.weight: Font.DemiBold }
            MouseArea { id: oobeMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: vortex.openOobe() }
        }

        Rectangle {
            height: 34; implicitWidth: pwrLbl.implicitWidth + 24; radius: 17
            color: "#B812141C"; border.width: 1; border.color: "#22FFFFFF"
            Text { id: pwrLbl; anchors.centerIn: parent; text: vortex.powerLabel; color: "#E8ECF4"; font.pixelSize: 11.5; font.weight: Font.Medium }
        }

        Rectangle {
            visible: vortex.hasOtherOs
            height: 34; implicitWidth: swOsLbl.implicitWidth + 24; radius: 17
            color: swOsMouse.containsMouse ? "#385E8BFF" : "#B812141C"
            border.width: 1; border.color: swOsMouse.containsMouse ? "#665E8BFF" : "#28FFFFFF"
            Text { id: swOsLbl; anchors.centerIn: parent; text: "Switch OS"; color: "#F5F6FA"; font.pixelSize: 11.5; font.weight: Font.DemiBold }
            MouseArea { id: swOsMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: lockRoot.requestSwitchOs() }
        }

        Rectangle {
            height: 34; implicitWidth: pwrOffLbl.implicitWidth + 24; radius: 17
            color: pwrOffMouse.containsMouse ? "#38F87171" : "#B812141C"
            border.width: 1; border.color: pwrOffMouse.containsMouse ? "#77F87171" : "#28FFFFFF"
            Text { id: pwrOffLbl; anchors.centerIn: parent; text: "Shut Down"; color: "#FCA5A5"; font.pixelSize: 11.5; font.weight: Font.DemiBold }
            MouseArea { id: pwrOffMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: vortex.powerOff() }
        }
    }

    // Left Editorial Asymmetric Column
    RowLayout {
        anchors.left: parent.left
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.leftMargin: 64
        anchors.topMargin: 64
        anchors.bottomMargin: 58
        spacing: 42

        ColumnLayout {
            Layout.preferredWidth: 380
            Layout.fillHeight: true
            spacing: 18

            // Brand & Live Hardware Pulse Pill
            RowLayout {
                spacing: 10
                VortexLogo { width: 20; height: 20; accentColor: "#5E8BFF" }
                Text {
                    text: "VORTEX OS  ·  2.0"
                    color: "#F5F6FA"
                    font.pixelSize: 11.5
                    font.weight: Font.Bold
                    font.letterSpacing: 2.2
                }
            }

            Rectangle {
                height: 30
                implicitWidth: gpuRow.implicitWidth + 22
                radius: 15
                color: "#B813151B"
                border.width: 1
                border.color: "#24FFFFFF"
                RowLayout {
                    id: gpuRow
                    anchors.centerIn: parent
                    spacing: 8
                    Rectangle { width: 7; height: 7; radius: 3.5; color: "#2DD4A0" }
                    Text { text: vortex.gpuSummary; color: "#D4DAE8"; font.pixelSize: 11; font.weight: Font.Medium }
                }
            }

            Item { Layout.fillHeight: true }

            // Sculptural Left-Aligned Editorial Clock
            ColumnLayout {
                spacing: 2
                Text {
                    text: lockRoot.dateText.toUpperCase()
                    color: "#8FA8FF"
                    font.pixelSize: 12.5
                    font.weight: Font.Bold
                    font.letterSpacing: 2.4
                }
                Text {
                    text: lockRoot.timeText
                    color: "#F5F6FA"
                    font.pixelSize: 104
                    font.weight: Font.ExtraBold
                }
            }

            Item { Layout.preferredHeight: 8 }

            // User Identity & Passcode Capsule
            RowLayout {
                spacing: 12
                Rectangle {
                    width: 44; height: 44; radius: 14
                    color: "#D8181C26"; border.width: 1; border.color: "#38FFFFFF"
                    Text { anchors.centerIn: parent; text: vortex.userInitials; color: "#F5F6FA"; font.pixelSize: 17; font.weight: Font.Bold }
                }
                ColumnLayout {
                    spacing: 1
                    Text { text: vortex.userFullName.length > 0 ? vortex.userFullName : vortex.userName; color: "#F5F6FA"; font.pixelSize: 15; font.weight: Font.Bold }
                    Text { text: "@" + vortex.userName + " · Fedora Atomic bootc · Wayland"; color: "#9AA2B8"; font.pixelSize: 11.5 }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                height: 46
                radius: 23
                color: "#CC13151B"
                border.width: 1
                border.color: pwField.activeFocus ? "#5E8BFF" : "#2EFFFFFF"

                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 18
                    anchors.rightMargin: 6
                    spacing: 8

                    TextField {
                        id: pwField
                        Layout.fillWidth: true
                        echoMode: TextInput.Password
                        placeholderText: vortex.userHasPassword ? ("Password for @" + vortex.userName) : "Passcode or press Enter to unlock..."
                        placeholderTextColor: "#7E88A2"
                        color: "#F5F6FA"
                        font.pixelSize: 13
                        background: null
                        Keys.onReturnPressed: { if (vortex.attemptPasscodeUnlock(pwField.text, lockRoot.targetMode)) pwField.text = "" }
                        Keys.onEnterPressed: { if (vortex.attemptPasscodeUnlock(pwField.text, lockRoot.targetMode)) pwField.text = "" }
                    }

                    Rectangle {
                        width: 34; height: 34; radius: 17
                        color: "#F5F6FA"
                        Text { anchors.centerIn: parent; text: "->"; color: "#080A0F"; font.pixelSize: 12; font.weight: Font.Bold }
                        MouseArea {
                            anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                            onClicked: { if (vortex.attemptPasscodeUnlock(pwField.text, lockRoot.targetMode)) pwField.text = "" }
                        }
                    }
                }
            }

            // Axis Security Alert Banner (shown only on failed unlock attempts)
            Rectangle {
                visible: Boolean(vortex.axisState && vortex.axisState.lock_alert)
                Layout.fillWidth: true
                implicitHeight: alertTxt.implicitHeight + 14
                radius: 10
                color: "#30F87171"; border.width: 1; border.color: "#77F87171"
                Text {
                    id: alertTxt; anchors.fill: parent; anchors.margins: 7
                    text: (vortex.axisState && vortex.axisState.lock_alert) ? vortex.axisState.lock_alert : ""
                    color: "#FCA5A5"; font.pixelSize: 11.5; font.weight: Font.DemiBold; wrapMode: Text.WordWrap
                }
            }

            // 3 Tactile Mode Cartridges
            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                Repeater {
                    model: [
                        { id: "normal", label: "Desktop", sub: "Plasma 6", tint: "#5E8BFF" },
                        { id: "gaming", label: "Gaming", sub: "Gamescope", tint: "#8B7CFF" },
                        { id: "energysave", label: "Energy", sub: "Eco 60Hz", tint: "#2DD4A0" }
                    ]
                    delegate: Rectangle {
                        required property var modelData
                        readonly property bool activeCard: lockRoot.targetMode === modelData.id
                        Layout.fillWidth: true
                        height: 58
                        radius: 14
                        color: activeCard ? "#E61B2030" : "#AA11131A"
                        border.width: activeCard ? 1.5 : 1
                        border.color: activeCard ? modelData.tint : "#1EFFFFFF"

                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 10
                            spacing: 2
                            RowLayout {
                                spacing: 6
                                Rectangle { width: 6; height: 6; radius: 3; color: modelData.tint }
                                Text { text: modelData.label; color: activeCard ? "#F5F6FA" : "#C4CBE0"; font.pixelSize: 12; font.weight: Font.Bold }
                            }
                            Text { text: modelData.sub; color: "#848DA4"; font.pixelSize: 10.5 }
                        }

                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: lockRoot.targetMode = modelData.id
                        }
                    }
                }
            }
        }

        // Signature Vertical Editorial Glass Hairline
        Rectangle {
            Layout.fillHeight: true
            Layout.topMargin: 20
            Layout.bottomMargin: 20
            width: 1
            gradient: Gradient {
                GradientStop { position: 0.0; color: "#00FFFFFF" }
                GradientStop { position: 0.3; color: "#2EFFFFFF" }
                GradientStop { position: 0.7; color: "#2EFFFFFF" }
                GradientStop { position: 1.0; color: "#00FFFFFF" }
            }
        }
    }
}
