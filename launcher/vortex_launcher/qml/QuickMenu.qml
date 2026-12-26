import QtQuick
import QtQuick.Layouts

// VortexOS 2.0 ("Aether Tactile") 390px Floating Obsidian-Titanium Quick HUD Drawer
Item {
    id: drawer
    property bool opened: false
    property color accentColor: "#5E8BFF"
    property Item blurSourceItem: null
    signal requestClose()
    signal requestSwitchOs()

    anchors.fill: parent
    visible: opened
    z: 160

    property bool rebootArmed: false

    Timer {
        id: disarmTimer
        interval: 3000
        onTriggered: drawer.rebootArmed = false
    }

    // Subtle Backdrop Veil
    Rectangle {
        anchors.fill: parent
        color: "#A8030407"
        MouseArea {
            anchors.fill: parent
            onClicked: drawer.requestClose()
        }
    }

    // Floating Right-Hand Titanium Card (14px inset margin)
    Rectangle {
        id: panel
        width: Math.min(392, parent.width - 28)
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.right: parent.right
        anchors.margins: 14
        radius: 22
        color: "#F013151B"
        border.width: 1
        border.color: "#2EFFFFFF"
        clip: true

        Flickable {
            anchors.fill: parent
            anchors.margins: 22
            contentWidth: width
            contentHeight: contentCol.implicitHeight
            clip: true

            ColumnLayout {
                id: contentCol
                width: parent.width
                spacing: 0

                // Drawer Header
                RowLayout {
                    Layout.fillWidth: true
                    Text {
                        text: "Quick HUD"
                        color: "#F5F6FA"
                        font.pixelSize: 20
                        font.weight: Font.Bold
                        Layout.fillWidth: true
                    }
                    Rectangle {
                        height: 32
                        implicitWidth: closeLbl.implicitWidth + 24
                        radius: 16
                        color: closeMouse.containsMouse ? "#24FFFFFF" : "#12FFFFFF"
                        border.width: 1
                        border.color: "#22FFFFFF"
                        Text { id: closeLbl; anchors.centerIn: parent; text: "Close"; color: "#F5F6FA"; font.pixelSize: 13; font.weight: Font.Medium }
                        MouseArea { id: closeMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: drawer.requestClose() }
                    }
                }

                // Section 1: Mode and Session
                Text {
                    text: "MODE AND SESSION"
                    color: "#7E88A2"
                    font.pixelSize: 11
                    font.weight: Font.Bold
                    font.letterSpacing: 1.2
                    Layout.topMargin: 22
                    Layout.bottomMargin: 8
                }

                SegmentedControl {
                    accentColor: drawer.accentColor
                    currentValue: vortex.activeMode
                    items: [
                        { value: "gaming", label: "GAMING" },
                        { value: "normal", label: "DESKTOP" },
                        { value: "energysave", label: "ENERGY SAVE" }
                    ]
                    onSelected: function(val) {
                        vortex.switchMode(val, val === "normal")
                    }
                }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.topMargin: 8
                    height: 32
                    radius: 10
                    color: "#0CFFFFFF"
                    border.width: 1
                    border.color: "#18FFFFFF"
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.leftMargin: 12
                        anchors.rightMargin: 12
                        text: vortex.sessionSummary
                        color: "#A7B0C6"
                        font.pixelSize: 12
                        elide: Text.ElideRight
                    }
                }

                // Section 2: Per-Game Performance Profile & Universal Vulkan Upscaler
                RowLayout {
                    Layout.fillWidth: true
                    Layout.topMargin: 22
                    Layout.bottomMargin: 8
                    Text {
                        text: "PER-GAME PROFILE · " + (vortex.selectedGame && vortex.selectedGame.title ? String(vortex.selectedGame.title).toUpperCase() : "GLOBAL")
                        color: "#8FA8FF"
                        font.pixelSize: 10
                        font.weight: Font.Bold
                        font.letterSpacing: 1.0
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                    }
                    Rectangle {
                        visible: vortex.hasCustomProfile
                        height: 20; implicitWidth: rstLbl.implicitWidth + 14; radius: 7; color: "#1CFFFFFF"
                        Text { id: rstLbl; anchors.centerIn: parent; text: "Reset"; color: "#D4DAE8"; font.pixelSize: 10; font.weight: Font.Bold }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: vortex.resetSelectedProfile() }
                    }
                }

                // GPU-Agnostic Vulkan Resolution Upscaler (Works on Intel Iris Xe, AMD, NVIDIA)
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 6
                    Text { text: "Resolution Upscaler (Open Vulkan · Intel/AMD/NVIDIA)"; color: "#F5F6FA"; font.pixelSize: 13; font.weight: Font.Medium }
                    SegmentedControl {
                        Layout.fillWidth: true
                        accentColor: drawer.accentColor
                        currentValue: vortex.selectedProfile.upscaler || "fsr-quality"
                        items: [
                            { value: "native", label: "Native" },
                            { value: "fsr-quality", label: "FSR Q" },
                            { value: "fsr-balanced", label: "FSR B" },
                            { value: "nis", label: "NIS" },
                            { value: "integer", label: "Pixel" }
                        ]
                        onSelected: function(val) { vortex.updateSelectedProfile("upscaler", String(val)) }
                    }
                }

                // Per-Game FPS Limit row
                Item {
                    Layout.fillWidth: true
                    Layout.topMargin: 8
                    height: 46
                    RowLayout {
                        anchors.fill: parent
                        Text { text: "FPS limit"; color: "#F5F6FA"; font.pixelSize: 13; Layout.fillWidth: true }
                        SegmentedControl {
                            accentColor: drawer.accentColor
                            currentValue: Number(vortex.selectedProfile.fps_limit)
                            items: [
                                { value: 0, label: "Uncapped" },
                                { value: 60, label: "60" },
                                { value: 40, label: "40" },
                                { value: 30, label: "30" }
                            ]
                            onSelected: function(val) { vortex.updateSelectedProfile("fps_limit", String(val)) }
                        }
                    }
                    Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 1; color: "#16FFFFFF" }
                }

                // MangoHud Level (Off / FPS / Full)
                Item {
                    Layout.fillWidth: true
                    height: 46
                    RowLayout {
                        anchors.fill: parent
                        Text { text: "MangoHud"; color: "#F5F6FA"; font.pixelSize: 13; Layout.fillWidth: true }
                        SegmentedControl {
                            accentColor: drawer.accentColor
                            currentValue: vortex.selectedProfile.mangohud_level || "off"
                            items: [
                                { value: "off", label: "Off" },
                                { value: "fps", label: "FPS" },
                                { value: "full", label: "Full" }
                            ]
                            onSelected: function(val) { vortex.updateSelectedProfile("mangohud_level", String(val)) }
                        }
                    }
                    Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 1; color: "#16FFFFFF" }
                }

                // TDP / Power Bias
                Item {
                    Layout.fillWidth: true
                    height: 46
                    RowLayout {
                        anchors.fill: parent
                        Text { text: "Power / TDP"; color: "#F5F6FA"; font.pixelSize: 13; Layout.fillWidth: true }
                        SegmentedControl {
                            accentColor: drawer.accentColor
                            currentValue: vortex.selectedProfile.tdp_bias || "balanced"
                            items: [
                                { value: "performance", label: "Max" },
                                { value: "balanced", label: "Balanced" },
                                { value: "eco", label: "Eco" }
                            ]
                            onSelected: function(val) { vortex.updateSelectedProfile("tdp_bias", String(val)) }
                        }
                    }
                    Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 1; color: "#16FFFFFF" }
                }

                // Platform-Specific Runtime Selector (Windows Proton / Android Keymap)
                Item {
                    visible: vortex.selectedGame && (vortex.selectedGame.platform === "windows" || vortex.selectedGame.platform === "android")
                    Layout.fillWidth: true
                    height: 46
                    RowLayout {
                        anchors.fill: parent
                        Text {
                            text: (vortex.selectedGame && vortex.selectedGame.platform === "android") ? "Android Input" : "Proton"
                            color: "#F5F6FA"; font.pixelSize: 13; Layout.fillWidth: true
                        }
                        SegmentedControl {
                            accentColor: drawer.accentColor
                            currentValue: (vortex.selectedGame && vortex.selectedGame.platform === "android")
                                ? (vortex.selectedProfile.waydroid_profile || "Gamepad (xtmapper)")
                                : (vortex.selectedProfile.proton_version || "GE-Proton9-25")
                            items: (vortex.selectedGame && vortex.selectedGame.platform === "android")
                                ? [{ value: "Gamepad (xtmapper)", label: "Gamepad" }, { value: "Mouse + Keyboard", label: "KB+M" }, { value: "Touch Direct", label: "Touch" }]
                                : [{ value: "GE-Proton9-25", label: "GE-9.25" }, { value: "Proton Experimental", label: "Exp" }]
                            onSelected: function(val) {
                                var key = (vortex.selectedGame && vortex.selectedGame.platform === "android") ? "waydroid_profile" : "proton_version"
                                vortex.updateSelectedProfile(key, String(val))
                            }
                        }
                    }
                    Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 1; color: "#16FFFFFF" }
                }

                // Section 2b: Instant Audio Output & Bluetooth Quick-Switcher
                Text {
                    text: "AUDIO & BLUETOOTH (IN-GAME)"
                    color: "#7E88A2"
                    font.pixelSize: 11
                    font.weight: Font.Bold
                    font.letterSpacing: 1.2
                    Layout.topMargin: 20
                    Layout.bottomMargin: 8
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 6
                    Repeater {
                        model: vortex.audioSinks
                        delegate: Rectangle {
                            required property var modelData
                            Layout.fillWidth: true
                            height: 34; radius: 10
                            color: modelData.is_default ? "#2E5E8BFF" : "#0DFFFFFF"
                            border.width: 1
                            border.color: modelData.is_default ? "#665E8BFF" : "#18FFFFFF"
                            RowLayout {
                                anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 10; spacing: 8
                                Image { Layout.preferredWidth: 13; Layout.preferredHeight: 13; fillMode: Image.PreserveAspectFit; source: vortex.uiIconUri("volume-2") }
                                Text { text: modelData.name; color: "#F5F6FA"; font.pixelSize: 12; font.weight: modelData.is_default ? Font.Bold : Font.Normal; elide: Text.ElideRight; Layout.fillWidth: true }
                                Text { visible: modelData.is_default; text: "ACTIVE"; color: "#8FA8FF"; font.pixelSize: 10; font.weight: Font.Bold }
                            }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: vortex.selectAudioSink(modelData.id) }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth: true; Layout.topMargin: 4; spacing: 6
                        Repeater {
                            model: vortex.bluetoothDevices
                            delegate: Rectangle {
                                required property var modelData
                                Layout.fillWidth: true; height: 32; radius: 9
                                color: modelData.connected ? "#222DD4A0" : "#0DFFFFFF"
                                border.width: 1
                                border.color: modelData.connected ? "#552DD4A0" : "#18FFFFFF"
                                Text {
                                    anchors.centerIn: parent; width: parent.width - 12; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
                                    text: modelData.name.split(" ")[0] + (modelData.connected ? " ✓" : "")
                                    color: modelData.connected ? "#6EE7B7" : "#A7B0C6"; font.pixelSize: 11; font.weight: Font.DemiBold
                                }
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: vortex.toggleBluetoothDevice(modelData.mac) }
                            }
                        }
                    }
                }

                // Section 3: Hardware (Intel Iris Xe i915 <-> xe toggle)
                Text {
                    visible: vortex.intelSwitchable
                    text: "HARDWARE (INTEL IRIS Xe)"
                    color: "#7E88A2"
                    font.pixelSize: 11
                    font.weight: Font.Bold
                    font.letterSpacing: 1.2
                    Layout.topMargin: 22
                    Layout.bottomMargin: 8
                }

                Item {
                    visible: vortex.intelSwitchable
                    Layout.fillWidth: true
                    height: 48
                    RowLayout {
                        anchors.fill: parent
                        Text { text: "Kernel driver"; color: "#F5F6FA"; font.pixelSize: 14; Layout.fillWidth: true }
                        SegmentedControl {
                            accentColor: drawer.accentColor
                            currentValue: vortex.intelDriver
                            items: [
                                { value: "i915", label: "i915" },
                                { value: "xe", label: "xe" }
                            ]
                            onSelected: function(val) { vortex.setIntelDriver(String(val)) }
                        }
                    }
                    Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 1; color: "#16FFFFFF" }
                }

                Text {
                    visible: vortex.intelSwitchable
                    text: "xe is experimental on Gen12; applies on reboot with i915 recovery entry kept."
                    color: "#8E98B4"
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                    Layout.topMargin: 6
                }

                // Section 4: Android (Waydroid)
                Text {
                    text: "ANDROID (WAYDROID)"
                    color: "#7E88A2"
                    font.pixelSize: 11
                    font.weight: Font.Bold
                    font.letterSpacing: 1.2
                    Layout.topMargin: 22
                    Layout.bottomMargin: 8
                }

                Item {
                    Layout.fillWidth: true
                    height: 46
                    RowLayout {
                        anchors.fill: parent
                        Text {
                            text: vortex.waydroidRunning ? "Container running" : "Container frozen"
                            color: "#F5F6FA"
                            font.pixelSize: 14
                            Layout.fillWidth: true
                        }
                        Rectangle {
                            height: 32
                            implicitWidth: wdBtnTxt.implicitWidth + 28
                            radius: 10
                            color: wdMouse.containsMouse ? "#24FFFFFF" : "#12FFFFFF"
                            border.width: 1
                            border.color: "#22FFFFFF"
                            Text {
                                id: wdBtnTxt
                                anchors.centerIn: parent
                                text: vortex.waydroidRunning ? "Freeze" : "Start"
                                color: "#F5F6FA"
                                font.pixelSize: 13
                                font.weight: Font.Medium
                            }
                            MouseArea { id: wdMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: vortex.toggleWaydroid() }
                        }
                    }
                    Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 1; color: "#16FFFFFF" }
                }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.topMargin: 10
                    height: 38
                    radius: 11
                    color: gappsMouse.containsMouse ? "#24FFFFFF" : "#12FFFFFF"
                    border.width: 1
                    border.color: "#22FFFFFF"
                    Text {
                        anchors.centerIn: parent
                        text: "Set up GAPPS and ARM"
                        color: "#F5F6FA"
                        font.pixelSize: 13
                        font.weight: Font.Medium
                    }
                    MouseArea { id: gappsMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: vortex.runAndroidSetup() }
                }

                // Section 5: Universal Multi-Boot Switch OS (auto-hidden on single-boot systems)
                Rectangle {
                    visible: vortex.hasOtherOs
                    Layout.fillWidth: true
                    Layout.topMargin: 22
                    height: 44
                    radius: 12
                    color: swOsHov.containsMouse ? "#305E8BFF" : "#18FFFFFF"
                    border.width: 1
                    border.color: swOsHov.containsMouse ? "#665E8BFF" : "#2EFFFFFF"

                    Text {
                        anchors.centerIn: parent
                        text: "Switch OS (Dual / Multi-Boot)"
                        color: "#F5F6FA"
                        font.pixelSize: 13
                        font.weight: Font.Bold
                    }

                    MouseArea {
                        id: swOsHov
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: {
                            drawer.requestClose()
                            drawer.requestSwitchOs()
                        }
                    }
                }
            }
        }
    }
}
