import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import SddmComponents 2.0

// VortexOS 2.0 ("Aether Tactile") Editorial Asymmetric SDDM Login Theme (Native Qt6)
Rectangle {
    id: root
    implicitWidth: 1920
    implicitHeight: 1080
    color: "#030407"

    property int sessionIndex: sessionModel.lastIndex >= 0 ? sessionModel.lastIndex : 0
    property string activeUser: userModel.lastUser || (userModel.count > 0 ? String(userModel.data(userModel.index(0, 0), Qt.UserRole + 1) || "gamer") : "gamer")
    property string errorText: ""

    Connections {
        target: sddm
        function onLoginFailed() {
            root.errorText = "Incorrect password — try again."
            pwBox.text = ""
            pwBox.focus = true
        }
    }

    Image {
        anchors.fill: parent
        source: config.background || "/usr/share/wallpapers/VortexOS/contents/images/nexus-dark.png"
        fillMode: Image.PreserveAspectCrop
    }

    // Left-weighted editorial readability scrim (keeps right 60% of 4K wallpaper unobstructed)
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0.0; color: "#D6030407" }
            GradientStop { position: 0.42; color: "#8005070D" }
            GradientStop { position: 0.72; color: "#2005070D" }
            GradientStop { position: 1.0; color: "#12030407" }
        }
    }

    // Top-right Floating Tactile Pill Cluster (Session | Reboot | Shut Down)
    RowLayout {
        anchors.top: parent.top
        anchors.right: parent.right
        anchors.margins: 24
        spacing: 10

        Rectangle {
            height: 34; implicitWidth: sessLbl.implicitWidth + 24; radius: 17
            color: "#CC13151B"; border.width: 1; border.color: "#26FFFFFF"
            Text {
                id: sessLbl; anchors.centerIn: parent
                text: "Session: " + (sessionModel.data(sessionModel.index(root.sessionIndex, 0), Qt.UserRole + 4) || "VortexOS")
                color: "#F5F6FA"; font.pixelSize: 11.5; font.weight: Font.Medium
            }
            MouseArea {
                anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                onClicked: if (sessionModel.count > 0) root.sessionIndex = (root.sessionIndex + 1) % sessionModel.count
            }
        }
        Rectangle {
            height: 34; implicitWidth: 80; radius: 17
            color: "#CC13151B"; border.width: 1; border.color: "#26FFFFFF"
            Text { anchors.centerIn: parent; text: "Reboot"; color: "#F5F6FA"; font.pixelSize: 11.5; font.weight: Font.Medium }
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: sddm.reboot() }
        }
        Rectangle {
            height: 34; implicitWidth: 96; radius: 17
            color: "#CC13151B"; border.width: 1; border.color: "#44F87171"
            Text { anchors.centerIn: parent; text: "Shut Down"; color: "#FCA5A5"; font.pixelSize: 11.5; font.weight: Font.DemiBold }
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: sddm.powerOff() }
        }
    }

    // Left-Aligned Editorial Asymmetric Column + Signature Vertical Glass Hairline
    RowLayout {
        anchors.left: parent.left
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.leftMargin: 72
        anchors.topMargin: 64
        anchors.bottomMargin: 64
        spacing: 46

        ColumnLayout {
            Layout.preferredWidth: 380
            Layout.fillHeight: true
            spacing: 16

            Text {
                text: "VORTEX OS  ·  2.0"
                color: "#F5F6FA"
                font.pixelSize: 12
                font.weight: Font.Bold
                font.letterSpacing: 2.6
            }

            Item { Layout.fillHeight: true }

            ColumnLayout {
                spacing: 2
                Text {
                    text: Qt.formatDate(new Date(), "dddd, MMMM d").toUpperCase()
                    color: "#8FA8FF"
                    font.pixelSize: 13
                    font.weight: Font.Bold
                    font.letterSpacing: 2.2
                }
                Text {
                    id: clockLbl
                    text: Qt.formatTime(new Date(), "HH:mm")
                    color: "#F5F6FA"
                    font.pixelSize: 104
                    font.weight: Font.ExtraBold
                }
                Timer {
                    interval: 1000; running: true; repeat: true
                    onTriggered: clockLbl.text = Qt.formatTime(new Date(), "HH:mm")
                }
            }

            Item { Layout.preferredHeight: 16 }

            RowLayout {
                spacing: 12
                Rectangle {
                    width: 46; height: 46; radius: 14
                    color: "#D8191D28"; border.width: 1; border.color: "#36FFFFFF"
                    Text {
                        anchors.centerIn: parent
                        text: (root.activeUser.slice(0, 1)).toUpperCase()
                        color: "#F5F6FA"; font.pixelSize: 18; font.weight: Font.Bold
                    }
                }
                ColumnLayout {
                    spacing: 2
                    Text { text: root.activeUser; color: "#F5F6FA"; font.pixelSize: 16; font.weight: Font.Bold }
                    Text { text: "Fedora Atomic bootc · Wayland"; color: "#9AA2B8"; font.pixelSize: 11.5 }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                height: 46
                radius: 23
                color: "#D413151B"
                border.width: 1
                border.color: pwBox.activeFocus ? (config.accent || "#5E8BFF") : "#30FFFFFF"

                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 18
                    anchors.rightMargin: 6
                    spacing: 8

                    TextField {
                        id: pwBox
                        Layout.fillWidth: true
                        echoMode: TextInput.Password
                        placeholderText: "Password"
                        placeholderTextColor: "#7E88A2"
                        color: "#F5F6FA"
                        font.pixelSize: 13.5
                        background: null
                        focus: true
                        Keys.onReturnPressed: sddm.login(root.activeUser, pwBox.text, root.sessionIndex)
                        Keys.onEnterPressed: sddm.login(root.activeUser, pwBox.text, root.sessionIndex)
                    }

                    Rectangle {
                        width: 34; height: 34; radius: 17; color: "#F5F6FA"
                        Text { anchors.centerIn: parent; text: "->"; color: "#07090F"; font.pixelSize: 12; font.weight: Font.Bold }
                        MouseArea {
                            anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                            onClicked: sddm.login(root.activeUser, pwBox.text, root.sessionIndex)
                        }
                    }
                }
            }

            Text {
                visible: root.errorText.length > 0
                text: root.errorText
                color: "#FCA5A5"
                font.pixelSize: 12
                font.weight: Font.Medium
            }
        }

        // Signature Vertical Editorial Glass Hairline
        Rectangle {
            Layout.fillHeight: true
            Layout.topMargin: 24
            Layout.bottomMargin: 24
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
