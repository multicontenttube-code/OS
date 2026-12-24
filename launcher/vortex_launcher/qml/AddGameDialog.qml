import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts

// 480px Glassmorphic Add Game Modal with native Qt FileDialog browser + auto Steam cover-art fetch
Item {
    id: modalRoot
    property bool opened: false
    property color accentColor: "#6E7BF2"
    signal requestClose()

    anchors.fill: parent
    visible: opened
    z: 60

    property string chosenPlatform: "windows"

    FileDialog {
        id: filePicker
        title: "Select Game Executable, AppImage, or APK"
        nameFilters: modalRoot.chosenPlatform === "windows"
            ? ["Windows Executables (*.exe *.msi)", "All files (*)"]
            : (modalRoot.chosenPlatform === "android"
                ? ["Android Packages (*.apk *.xapk)", "All files (*)"]
                : ["Linux Binaries & AppImages (*.AppImage *.sh *)", "All files (*)"])
        onAccepted: {
            var p = String(selectedFile).replace(/^file:\/\//, "")
            pathInput.text = p
            if (nameInput.text.trim().length === 0) {
                var base = p.split("/").pop().split("\\").pop().replace(/\.[^.]+$/, "")
                nameInput.text = base
            }
        }
    }

    Rectangle {
        anchors.fill: parent
        color: "#B005050B"
        MouseArea { anchors.fill: parent; onClicked: modalRoot.requestClose() }
    }

    Rectangle {
        width: Math.min(480, parent.width - 32)
        implicitHeight: formCol.implicitHeight + 48
        anchors.centerIn: parent
        radius: 16
        color: "#EB14161D"
        border.width: 1
        border.color: "#2EFFFFFF"

        ColumnLayout {
            id: formCol
            anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
            anchors.margins: 24
            spacing: 12

            Text { text: "Add Game"; color: "#F2F4F8"; font.pixelSize: 20; font.weight: Font.Bold }
            Text { text: "Automatically creates an isolated prefix (Windows) or sideloads APK (Android) and fetches cover art."; color: "#9BA1B4"; font.pixelSize: 11.5; wrapMode: Text.WordWrap; Layout.fillWidth: true }

            SegmentedControl {
                accentColor: modalRoot.accentColor
                currentValue: modalRoot.chosenPlatform
                items: [
                    { value: "windows", label: "Windows" },
                    { value: "linux", label: "Linux" },
                    { value: "android", label: "Android" }
                ]
                onSelected: function(val) { modalRoot.chosenPlatform = String(val) }
            }

            TextField {
                id: nameInput
                Layout.fillWidth: true; height: 40
                placeholderText: "Game title (used for automatic cover art lookup)"
                placeholderTextColor: "#8E94A8"; color: "#F2F4F8"; font.pixelSize: 13.5
                leftPadding: 14; rightPadding: 14
                background: Rectangle {
                    radius: 10; color: "#12FFFFFF"
                    border.width: nameInput.activeFocus ? 2 : 1
                    border.color: nameInput.activeFocus ? modalRoot.accentColor : "#1EFFFFFF"
                }
            }

            RowLayout {
                Layout.fillWidth: true; spacing: 8
                TextField {
                    id: pathInput
                    Layout.fillWidth: true; height: 40
                    placeholderText: modalRoot.chosenPlatform === "windows"
                        ? "/games/Title/game.exe"
                        : (modalRoot.chosenPlatform === "linux" ? "/games/title.AppImage" : "com.studio.game or /path/game.apk")
                    placeholderTextColor: "#8E94A8"; color: "#F2F4F8"; font.pixelSize: 13
                    leftPadding: 14; rightPadding: 14
                    background: Rectangle {
                        radius: 10; color: "#12FFFFFF"
                        border.width: pathInput.activeFocus ? 2 : 1
                        border.color: pathInput.activeFocus ? modalRoot.accentColor : "#1EFFFFFF"
                    }
                }
                Rectangle {
                    height: 40; implicitWidth: 88; radius: 10
                    color: brMouse.containsMouse ? "#26FFFFFF" : "#18FFFFFF"
                    border.width: 1; border.color: "#24FFFFFF"
                    Text { anchors.centerIn: parent; text: "Browse..."; color: "#F2F4F8"; font.pixelSize: 12; font.weight: Font.DemiBold }
                    MouseArea { id: brMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: filePicker.open() }
                }
            }

            RowLayout {
                Layout.fillWidth: true; Layout.topMargin: 6; spacing: 8
                Item { Layout.fillWidth: true }
                Rectangle {
                    height: 36; implicitWidth: 86; radius: 8; color: "#16FFFFFF"; border.width: 1; border.color: "#22FFFFFF"
                    Text { anchors.centerIn: parent; text: "Cancel"; color: "#F2F4F8"; font.pixelSize: 13 }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: modalRoot.requestClose() }
                }
                Rectangle {
                    height: 36; implicitWidth: 124; radius: 8; color: modalRoot.accentColor
                    Text { anchors.centerIn: parent; text: "Add Game"; color: "#FFFFFF"; font.pixelSize: 13; font.weight: Font.Bold }
                    MouseArea {
                        anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                        onClicked: {
                            if (pathInput.text.trim().length > 0) {
                                vortex.addCustomGame(nameInput.text, modalRoot.chosenPlatform, pathInput.text)
                                nameInput.text = ""; pathInput.text = ""
                                modalRoot.requestClose()
                            }
                        }
                    }
                }
            }
        }
    }
}
