import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts

// VortexOS 2.0 ("Aether Tactile") Native 8-Page System Settings Application
RowLayout {
    id: settingsRoot
    property color accentColor: "#5E8BFF"
    signal requestMode(string targetMode)
    signal requestSwitchOs()

    spacing: 0
    property string activePage: "system"
    property bool rebootArmed: false
    property bool rollbackArmed: false

    FileDialog {
        id: customWpDialog
        title: "Choose Custom Wallpaper Image"
        nameFilters: ["Images (*.png *.jpg *.jpeg *.webp)"]
        onAccepted: vortex.setCustomWallpaper(selectedFile)
    }

    Timer {
        id: rollbackDisarmTimer
        interval: 3000
        onTriggered: settingsRoot.rollbackArmed = false
    }

    Timer {
        id: disarmTimer
        interval: 3000
        onTriggered: settingsRoot.rebootArmed = false
    }

    // Left Sidebar Navigation (208px)
    Rectangle {
        Layout.preferredWidth: 208
        Layout.fillHeight: true
        color: "#3807090F"

        Rectangle { anchors.top: parent.top; anchors.bottom: parent.bottom; anchors.right: parent.right; width: 1; color: "#18FFFFFF" }

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 12
            spacing: 4

            Repeater {
                model: [
                    { id: "system", label: "System & About", ico: "cpu" },
                    { id: "appearance", label: "Appearance", ico: "image" },
                    { id: "display", label: "Displays & GPU", ico: "monitor" },
                    { id: "power", label: "Power & Modes", ico: "zap" },
                    { id: "gaming", label: "Gaming & Proton", ico: "gamepad-2" },
                    { id: "android", label: "Android (Waydroid)", ico: "smartphone" },
                    { id: "axis", label: "Axis AI & Security", ico: "sparkles" },
                    { id: "network", label: "Network & Audio", ico: "wifi" }
                ]
                delegate: Rectangle {
                    required property var modelData
                    readonly property bool on: settingsRoot.activePage === modelData.id
                    Layout.fillWidth: true
                    height: 36
                    radius: 10
                    color: on ? "#2E5E8BFF" : (sMouse.containsMouse ? "#12FFFFFF" : "transparent")
                    border.width: on ? 1 : 0
                    border.color: on ? "#555E8BFF" : "transparent"

                    RowLayout {
                        anchors.fill: parent; anchors.leftMargin: 11; anchors.rightMargin: 10; spacing: 10
                        Image { Layout.preferredWidth: 14; Layout.preferredHeight: 14; fillMode: Image.PreserveAspectFit; source: vortex.uiIconUri(modelData.ico); opacity: on ? 1.0 : 0.7 }
                        Text { text: modelData.label; color: on ? "#F5F6FA" : "#B8C0D6"; font.pixelSize: 13; font.weight: on ? Font.Bold : Font.Normal; Layout.fillWidth: true }
                    }
                    MouseArea {
                        id: sMouse
                        anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: settingsRoot.activePage = modelData.id
                    }
                }
            }
            Item { Layout.fillHeight: true }
        }
    }

    // Right Settings Detail Pane
    Flickable {
        Layout.fillWidth: true
        Layout.fillHeight: true
        contentWidth: width
        contentHeight: paneCol.implicitHeight + 40
        clip: true

        ColumnLayout {
            id: paneCol
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.margins: 24
            spacing: 14

            // 1. System & About + Visual Atomic bootc Rollback Manager
            ColumnLayout {
                visible: settingsRoot.activePage === "system"
                Layout.fillWidth: true; spacing: 10
                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout {
                        Layout.fillWidth: true; spacing: 2
                        Text { text: "System & Atomic Rollback"; color: "#F5F6FA"; font.pixelSize: 19; font.weight: Font.Bold }
                        Text { text: "VortexOS 2.0 (Aether Tactile) · Fedora Atomic bootc · Sigstore cosign verified"; color: "#9AA2B8"; font.pixelSize: 12 }
                    }
                    Rectangle {
                        height: 34; implicitWidth: chkLbl.implicitWidth + 24; radius: 10; color: "#5E8BFF"
                        Text { id: chkLbl; anchors.centerIn: parent; text: "Check Updates"; color: "#06080E"; font.pixelSize: 12; font.weight: Font.Bold }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: vortex.checkUpdates() }
                    }
                }
                Rectangle {
                    Layout.fillWidth: true; implicitHeight: sysCol.implicitHeight + 24; radius: 14
                    color: "#0DFFFFFF"; border.width: 1; border.color: "#1BFFFFFF"
                    ColumnLayout {
                        id: sysCol; anchors.fill: parent; anchors.margins: 14; spacing: 8
                        Text { text: "Linux 7.1.8-ogc (ntsync + binder_linux + sched_ext) · " + vortex.gpuSummary; color: "#F5F6FA"; font.pixelSize: 13; font.weight: Font.Bold; elide: Text.ElideRight; Layout.fillWidth: true }
                        Text { text: "Memory: " + vortex.ramSummary + " + zram0  ·  " + vortex.waydroidGpuBadge; color: "#A7B0C6"; font.pixelSize: 12 }
                    }
                }
                Text { text: "OS DEPLOYMENTS & INSTANT ROLLBACK"; color: "#8FA8FF"; font.pixelSize: 10; font.weight: Font.Bold; font.letterSpacing: 1.2; Layout.topMargin: 6 }
                Repeater {
                    model: vortex.bootcDeployments
                    delegate: Rectangle {
                        required property var modelData
                        Layout.fillWidth: true; height: 60; radius: 13
                        color: modelData.is_booted ? "#1D5E8BFF" : "#0DFFFFFF"
                        border.width: 1; border.color: modelData.is_booted ? "#555E8BFF" : "#1AFFFFFF"
                        RowLayout {
                            anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 12; spacing: 10
                            ColumnLayout {
                                Layout.fillWidth: true; spacing: 2
                                Text { text: modelData.label + (modelData.is_pinned ? " · PINNED" : ""); color: "#F5F6FA"; font.pixelSize: 13; font.weight: Font.Bold }
                                Text { text: modelData.digest + " · " + modelData.timestamp; color: "#9AA2B8"; font.family: "monospace"; font.pixelSize: 11 }
                            }
                            Rectangle {
                                height: 30; implicitWidth: pinLbl.implicitWidth + 18; radius: 8; color: "#1AFFFFFF"
                                Text { id: pinLbl; anchors.centerIn: parent; text: modelData.is_pinned ? "Unpin" : "Pin"; color: "#F5F6FA"; font.pixelSize: 11; font.weight: Font.DemiBold }
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: vortex.togglePinDeployment(modelData.index) }
                            }
                            Rectangle {
                                visible: !modelData.is_booted
                                height: 30; implicitWidth: rbLbl.implicitWidth + 18; radius: 8
                                color: settingsRoot.rollbackArmed ? "#44F87171" : "#22F87171"
                                border.width: 1; border.color: "#77F87171"
                                Text { id: rbLbl; anchors.centerIn: parent; text: settingsRoot.rollbackArmed ? "Confirm Rollback" : "Rollback"; color: "#FCA5A5"; font.pixelSize: 11; font.weight: Font.Bold }
                                MouseArea {
                                    anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                    onClicked: {
                                        if (settingsRoot.rollbackArmed) {
                                            settingsRoot.rollbackArmed = false; rollbackDisarmTimer.stop(); vortex.rollbackOs()
                                        } else {
                                            settingsRoot.rollbackArmed = true; rollbackDisarmTimer.restart()
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }

            // 2. Appearance Customization Studio (4K + Custom Wallpapers, Shell Presets, Clock, Accents)
            ColumnLayout {
                visible: settingsRoot.activePage === "appearance"
                Layout.fillWidth: true; spacing: 12
                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout {
                        Layout.fillWidth: true; spacing: 2
                        Text { text: "Appearance & Theme Studio"; color: "#F5F6FA"; font.pixelSize: 19; font.weight: Font.Bold }
                        Text { text: "4K KDE backdrops, custom image upload, shell layout density & clock format"; color: "#9AA2B8"; font.pixelSize: 12 }
                    }
                    Rectangle {
                        height: 32; implicitWidth: upLbl.implicitWidth + 20; radius: 9; color: "#1AFFFFFF"; border.width: 1; border.color: "#2AFFFFFF"
                        Text { id: upLbl; anchors.centerIn: parent; text: "+ Custom Image"; color: "#F5F6FA"; font.pixelSize: 12; font.weight: Font.DemiBold }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: customWpDialog.open() }
                    }
                }

                RowLayout {
                    Layout.fillWidth: true; spacing: 10
                    Repeater {
                        model: vortex.wallpapers
                        delegate: Rectangle {
                            required property var modelData
                            required property int index
                            Layout.fillWidth: true
                            height: 104
                            radius: 12
                            clip: true
                            border.width: vortex.wallpaperIndex === index ? 2 : 1
                            border.color: vortex.wallpaperIndex === index ? settingsRoot.accentColor : "#24FFFFFF"
                            Image { anchors.fill: parent; source: modelData.uri; fillMode: Image.PreserveAspectCrop; asynchronous: true }
                            Rectangle {
                                anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 26
                                color: "#B807090F"
                                Text { anchors.centerIn: parent; text: modelData.name; color: "#F5F6FA"; font.pixelSize: 11; font.weight: Font.Bold }
                            }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: vortex.setWallpaperIndex(index) }
                        }
                    }
                }

                Rectangle {
                    Layout.fillWidth: true; height: 58; radius: 13; color: "#0DFFFFFF"; border.width: 1; border.color: "#1BFFFFFF"
                    RowLayout {
                        anchors.fill: parent; anchors.margins: 14
                        Text { text: "Shell Layout Preset"; color: "#F5F6FA"; font.pixelSize: 13; Layout.fillWidth: true }
                        SegmentedControl {
                            accentColor: settingsRoot.accentColor
                            currentValue: vortex.shellDensity
                            items: [{ value: "aether", label: "Aether" }, { value: "zen", label: "Minimal Zen" }, { value: "compact", label: "Compact" }]
                            onSelected: function(v) { vortex.setShellDensity(String(v)) }
                        }
                    }
                }

                Rectangle {
                    Layout.fillWidth: true; height: 58; radius: 13; color: "#0DFFFFFF"; border.width: 1; border.color: "#1BFFFFFF"
                    RowLayout {
                        anchors.fill: parent; anchors.margins: 14
                        Text { text: "Clock Format (Lock Screen & HUD)"; color: "#F5F6FA"; font.pixelSize: 13; Layout.fillWidth: true }
                        SegmentedControl {
                            accentColor: settingsRoot.accentColor
                            currentValue: vortex.clock24h ? "24h" : "12h"
                            items: [{ value: "24h", label: "24-Hour" }, { value: "12h", label: "12-Hour" }]
                            onSelected: function(v) { vortex.setClock24h(String(v) === "24h") }
                        }
                    }
                }
            }

            // 3. Displays & GPU
            ColumnLayout {
                visible: settingsRoot.activePage === "display"
                Layout.fillWidth: true; spacing: 12
                Text { text: "Displays & GPU Adaptation"; color: "#F5F6FA"; font.pixelSize: 19; font.weight: Font.Bold }
                Rectangle {
                    Layout.fillWidth: true; height: 64; radius: 14; color: "#0DFFFFFF"; border.width: 1; border.color: "#1BFFFFFF"
                    RowLayout {
                        anchors.fill: parent; anchors.margins: 14
                        ColumnLayout {
                            Layout.fillWidth: true; spacing: 2
                            Text { text: "Resolution Upscaler (Open Vulkan)"; color: "#F5F6FA"; font.pixelSize: 13; font.weight: Font.Bold }
                            Text { text: "Works on Intel Iris Xe, AMD, & NVIDIA (FSR / NIS / Integer Pixel)"; color: "#9AA2B8"; font.pixelSize: 11 }
                        }
                        ToggleSwitch { checked: vortex.fsrEnabled; accentColor: settingsRoot.accentColor; onToggled: vortex.toggleFsr() }
                    }
                }
                Rectangle {
                    visible: vortex.intelSwitchable
                    Layout.fillWidth: true; height: 68; radius: 14; color: "#0DFFFFFF"; border.width: 1; border.color: "#1BFFFFFF"
                    RowLayout {
                        anchors.fill: parent; anchors.margins: 14
                        ColumnLayout {
                            Layout.fillWidth: true; spacing: 2
                            Text { text: "Intel Iris Xe Kernel Driver"; color: "#F5F6FA"; font.pixelSize: 13; font.weight: Font.Bold }
                            Text { text: "Experimental xe applies on reboot (i915 recovery kept)"; color: "#9AA2B8"; font.pixelSize: 11 }
                        }
                        SegmentedControl {
                            accentColor: settingsRoot.accentColor
                            currentValue: vortex.intelDriver
                            items: [{ value: "i915", label: "i915" }, { value: "xe", label: "xe" }]
                            onSelected: function(v) { vortex.setIntelDriver(String(v)) }
                        }
                    }
                }
            }

            // 4. Power & Modes
            ColumnLayout {
                visible: settingsRoot.activePage === "power"
                Layout.fillWidth: true; spacing: 12
                Text { text: "Power & System Modes"; color: "#F5F6FA"; font.pixelSize: 19; font.weight: Font.Bold }
                Text { text: "Active policy: Power-Aware Boot (AC -> Gaming, Battery -> Energy Save)"; color: "#9AA2B8"; font.pixelSize: 12 }
                RowLayout {
                    spacing: 10
                    Rectangle { height: 38; implicitWidth: 140; radius: 11; color: "#5E8BFF"; Text { anchors.centerIn: parent; text: "Gaming Mode"; color: "#07090F"; font.weight: Font.Bold } MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: settingsRoot.requestMode("gaming") } }
                    Rectangle { height: 38; implicitWidth: 140; radius: 11; color: "#1E2DD4A0"; border.width: 1; border.color: "#442DD4A0"; Text { anchors.centerIn: parent; text: "Energy Save"; color: "#6EE7B7"; font.weight: Font.Bold } MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: settingsRoot.requestMode("energysave") } }
                }
            }

            // 5. Gaming & Proton
            ColumnLayout {
                visible: settingsRoot.activePage === "gaming"
                Layout.fillWidth: true; spacing: 12
                Text { text: "Gaming, Proton & Dual-Boot"; color: "#F5F6FA"; font.pixelSize: 19; font.weight: Font.Bold }
                Rectangle {
                    Layout.fillWidth: true; height: 58; radius: 14; color: "#0DFFFFFF"; border.width: 1; border.color: "#1BFFFFFF"
                    RowLayout {
                        anchors.fill: parent; anchors.margins: 14
                        Text { text: "MangoHud Performance Overlay"; color: "#F5F6FA"; font.pixelSize: 13; Layout.fillWidth: true }
                        ToggleSwitch { checked: vortex.mangohudEnabled; accentColor: settingsRoot.accentColor; onToggled: vortex.toggleMangohud() }
                    }
                }
                Rectangle {
                    Layout.fillWidth: true; height: 74; radius: 14; color: "#0DFFFFFF"; border.width: 1; border.color: "#1BFFFFFF"
                    RowLayout {
                        anchors.fill: parent; anchors.margins: 14; spacing: 12
                        ColumnLayout {
                            Layout.fillWidth: true; spacing: 2
                            Text { text: "Startup OS Picker (GRUB)"; color: "#F5F6FA"; font.pixelSize: 13; font.weight: Font.Bold }
                            Text {
                                text: vortex.bootMenuPolicy === "auto"
                                    ? (vortex.hasOtherOs ? "Dual-boot detected · 5s picker shown at startup" : "Single-boot detected · auto-hidden for fast boot")
                                    : (vortex.bootMenuPolicy === "show" ? "Always show 5s OS picker & rollback menu" : "Always skip menu (use Switch OS from Lock Screen)")
                                color: "#9AA2B8"; font.pixelSize: 11; elide: Text.ElideRight; Layout.fillWidth: true
                            }
                        }
                        SegmentedControl {
                            accentColor: settingsRoot.accentColor
                            currentValue: vortex.bootMenuPolicy
                            items: [
                                { value: "auto", label: "Auto" },
                                { value: "hide", label: "Skip" },
                                { value: "show", label: "Always" }
                            ]
                            onSelected: function(v) { vortex.setBootMenuPolicy(String(v)) }
                        }
                    }
                }
                Rectangle {
                    Layout.fillWidth: true; height: 46; radius: 12
                    color: swBtnM.containsMouse ? "#305E8BFF" : "#18FFFFFF"
                    border.width: 1; border.color: swBtnM.containsMouse ? "#665E8BFF" : "#2EFFFFFF"
                    Text {
                        anchors.centerIn: parent
                        text: vortex.hasOtherOs ? "Switch OS (Windows, Linux, macOS, UEFI Menu)" : "Single-Boot Detected · Reboot to UEFI Firmware Setup"
                        color: "#F5F6FA"; font.pixelSize: 13; font.weight: Font.Bold
                    }
                    MouseArea {
                        id: swBtnM
                        anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: {
                            if (vortex.hasOtherOs) settingsRoot.requestSwitchOs()
                            else vortex.switchOs("firmware", "UEFI Firmware Setup")
                        }
                    }
                }
            }

            // 6. Android (Waydroid)
            ColumnLayout {
                visible: settingsRoot.activePage === "android"
                Layout.fillWidth: true; spacing: 12
                Text { text: "Android Subsystem (Waydroid GAPPS)"; color: "#F5F6FA"; font.pixelSize: 19; font.weight: Font.Bold }
                Text { text: vortex.waydroidGpuBadge + " · libhoudini ARM64 · xtmapper"; color: "#9AA2B8"; font.pixelSize: 12 }
                RowLayout {
                    spacing: 10
                    Rectangle { height: 38; implicitWidth: 158; radius: 11; color: "#1AFFFFFF"; border.width: 1; border.color: "#24FFFFFF"; Text { anchors.centerIn: parent; text: vortex.waydroidRunning ? "Freeze Container" : "Start Container"; color: "#F5F6FA"; font.weight: Font.DemiBold } MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: vortex.toggleWaydroid() } }
                    Rectangle { height: 38; implicitWidth: 184; radius: 11; color: "#5E8BFF"; Text { anchors.centerIn: parent; text: "Run GAPPS / ARM Wizard"; color: "#07090F"; font.weight: Font.Bold } MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: vortex.runAndroidSetup() } }
                }
            }

            // 7. Axis AI & Security (Post-Boot Google AI Studio API, Voiceprint, Face Scanner & Lock Guard)
            ColumnLayout {
                visible: settingsRoot.activePage === "axis"
                Layout.fillWidth: true; spacing: 12
                Text { text: "Axis AI & Biometric Security"; color: "#F5F6FA"; font.pixelSize: 19; font.weight: Font.Bold }
                Text { text: "Runs in Desktop Mode & Lock Screen Security Sentinel (paused in Gaming & Energy Save)."; color: "#9AA2B8"; font.pixelSize: 12 }

                // Google AI Studio Free Tier Brain
                Rectangle {
                    Layout.fillWidth: true; implicitHeight: axApiCol.implicitHeight + 24; radius: 14
                    color: "#0DFFFFFF"; border.width: 1; border.color: "#1BFFFFFF"
                    ColumnLayout {
                        id: axApiCol; anchors.fill: parent; anchors.margins: 12; spacing: 8
                        Text { text: "GOOGLE AI STUDIO BRAIN (FREE TIER)"; color: "#8FA8FF"; font.pixelSize: 10; font.weight: Font.Bold; font.letterSpacing: 1.2 }
                        RowLayout {
                            Layout.fillWidth: true; spacing: 8
                            TextField {
                                id: settingsAxisKey
                                Layout.fillWidth: true; height: 36; echoMode: TextInput.Password
                                placeholderText: "AIzaSy... (Google AI Studio API Key — stored locally 0600)"
                                color: "#F5F6FA"; placeholderTextColor: "#7E88A2"; font.pixelSize: 12
                                background: Rectangle { radius: 8; color: "#14FFFFFF"; border.width: 1; border.color: "#26FFFFFF" }
                            }
                            Rectangle {
                                height: 36; implicitWidth: 112; radius: 8; color: "#265E8BFF"; border.width: 1; border.color: "#555E8BFF"
                                Text { anchors.centerIn: parent; text: "Fetch Models"; color: "#F5F6FA"; font.pixelSize: 12; font.weight: Font.Bold }
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: vortex.fetchAxisModels(settingsAxisKey.text) }
                            }
                            Rectangle {
                                height: 36; implicitWidth: 70; radius: 8; color: settingsRoot.accentColor
                                Text { anchors.centerIn: parent; text: "Save"; color: "#FFFFFF"; font.pixelSize: 12; font.weight: Font.Bold }
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: vortex.saveAxisApiConfig(settingsAxisKey.text, (vortex.axisConfig && vortex.axisConfig.model) ? vortex.axisConfig.model : "gemini-2.5-flash-lite") }
                            }
                        }
                        SegmentedControl {
                            accentColor: settingsRoot.accentColor
                            currentValue: (vortex.axisConfig && vortex.axisConfig.model) ? vortex.axisConfig.model : "gemini-2.5-flash-lite"
                            items: [
                                { value: "gemini-2.5-flash-lite", label: "Flash-Lite (Free Best)" },
                                { value: "gemini-2.5-flash", label: "2.5 Flash (Balanced)" }
                            ]
                            onSelected: function(v) { vortex.saveAxisApiConfig(settingsAxisKey.text, String(v)) }
                        }
                    }
                }

                // Owner Voiceprint & Face Scanner
                RowLayout {
                    Layout.fillWidth: true; spacing: 10
                    Rectangle {
                        Layout.fillWidth: true; height: 64; radius: 13; color: "#0DFFFFFF"; border.width: 1
                        border.color: (vortex.axisConfig && vortex.axisConfig.voice_enrolled) ? "#552DD4A0" : "#1BFFFFFF"
                        ColumnLayout {
                            anchors.fill: parent; anchors.margins: 10; spacing: 2
                            Text { text: "Owner Voiceprint (Voice-Only)"; color: "#F5F6FA"; font.pixelSize: 13; font.weight: Font.Bold }
                            Text {
                                text: (vortex.axisConfig && vortex.axisConfig.voice_enrolled) ? ("Enrolled (" + vortex.axisConfig.voice_samples_count + "/3)") : "Click to enroll owner voice"
                                color: (vortex.axisConfig && vortex.axisConfig.voice_enrolled) ? "#6EE7B7" : "#9AA2B8"; font.pixelSize: 11
                            }
                        }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: vortex.enrollAxisVoice() }
                    }
                    Rectangle {
                        Layout.fillWidth: true; height: 64; radius: 13; color: "#0DFFFFFF"; border.width: 1
                        border.color: (vortex.axisConfig && vortex.axisConfig.face_enrolled) ? "#552DD4A0" : "#1BFFFFFF"
                        ColumnLayout {
                            anchors.fill: parent; anchors.margins: 10; spacing: 2
                            Text { text: "Face Scanner (2nd Option)"; color: "#F5F6FA"; font.pixelSize: 13; font.weight: Font.Bold }
                            Text {
                                text: (vortex.axisConfig && vortex.axisConfig.face_enrolled) ? "Face Enrolled" : "Click to enroll webcam face"
                                color: (vortex.axisConfig && vortex.axisConfig.face_enrolled) ? "#6EE7B7" : "#9AA2B8"; font.pixelSize: 11
                            }
                        }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: vortex.enrollAxisFace() }
                    }
                }

                // Auth Policy & Lock Screen Security Sentinel Switch
                Rectangle {
                    Layout.fillWidth: true; implicitHeight: axSecCol.implicitHeight + 24; radius: 14
                    color: "#0DFFFFFF"; border.width: 1; border.color: "#1BFFFFFF"
                    ColumnLayout {
                        id: axSecCol; anchors.fill: parent; anchors.margins: 12; spacing: 10
                        RowLayout {
                            Layout.fillWidth: true
                            ColumnLayout {
                                Layout.fillWidth: true; spacing: 2
                                Text { text: "Lock Screen Security Sentinel"; color: "#F5F6FA"; font.pixelSize: 13; font.weight: Font.Bold }
                                Text { text: "Keep Axis active on Lock Screen to guard passcodes & biometrics"; color: "#9AA2B8"; font.pixelSize: 11 }
                            }
                            ToggleSwitch {
                                checked: Boolean(vortex.axisConfig && vortex.axisConfig.lock_screen_guard)
                                accentColor: settingsRoot.accentColor
                                onToggled: vortex.setAxisLockGuard(!(vortex.axisConfig && vortex.axisConfig.lock_screen_guard))
                            }
                        }
                        SegmentedControl {
                            accentColor: settingsRoot.accentColor
                            currentValue: (vortex.axisConfig && vortex.axisConfig.auth_mode) ? vortex.axisConfig.auth_mode : "passcode_only"
                            items: [
                                { value: "voice_only", label: "Voice Only" },
                                { value: "face_only", label: "Face Only" },
                                { value: "voice_or_face", label: "Voice + Face" },
                                { value: "passcode_only", label: "Passcode" }
                            ]
                            onSelected: function(v) { vortex.setAxisAuthMode(String(v)) }
                        }
                    }
                }

                // Multimodal Gemini Vision, Wayland Hands (ydotool) & Real-Time Sheldon Voice Cloning
                Rectangle {
                    Layout.fillWidth: true; implicitHeight: axPowCol.implicitHeight + 24; radius: 14
                    color: "#0DFFFFFF"; border.width: 1; border.color: "#1BFFFFFF"
                    ColumnLayout {
                        id: axPowCol; anchors.fill: parent; anchors.margins: 12; spacing: 10
                        Text { text: "VISION, HANDS & REAL-TIME SHELDON VOICE"; color: "#8FA8FF"; font.pixelSize: 10; font.weight: Font.Bold; font.letterSpacing: 1.2 }

                        RowLayout {
                            Layout.fillWidth: true
                            ColumnLayout {
                                Layout.fillWidth: true; spacing: 1
                                Text { text: "Gemini Vision (Google AI Studio Free Tier)"; color: "#F5F6FA"; font.pixelSize: 13; font.weight: Font.Bold }
                                Text { text: "Wayland screen capture (grim/spectacle) -> Gemini multimodal (blocked on Lock Screen)"; color: "#9AA2B8"; font.pixelSize: 11 }
                            }
                            ToggleSwitch {
                                checked: Boolean(!vortex.axisConfig || vortex.axisConfig.vision_enabled !== false)
                                accentColor: settingsRoot.accentColor
                                onToggled: vortex.setAxisVision(!(vortex.axisConfig && vortex.axisConfig.vision_enabled !== false))
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            ColumnLayout {
                                Layout.fillWidth: true; spacing: 1
                                Text { text: "Axis Hands (Keyboard & Mouse via ydotool)"; color: "#F5F6FA"; font.pixelSize: 13; font.weight: Font.Bold }
                                Text { text: "Wayland /dev/uinput automation in Desktop Mode only (blocked on Lock Screen & Gaming)"; color: "#9AA2B8"; font.pixelSize: 11 }
                            }
                            ToggleSwitch {
                                checked: Boolean(!vortex.axisConfig || vortex.axisConfig.hands_enabled !== false)
                                accentColor: settingsRoot.accentColor
                                onToggled: vortex.setAxisHands(!(vortex.axisConfig && vortex.axisConfig.hands_enabled !== false))
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true; spacing: 8
                            ColumnLayout {
                                Layout.fillWidth: true; spacing: 1
                                Text { text: "Real-Time Cloned Voice (Sheldon · Kyutai Pocket TTS)"; color: "#F5F6FA"; font.pixelSize: 13; font.weight: Font.Bold }
                                Text { text: "Local 127.0.0.1:8787 daemon · Reference: axis-sheldon-ref.wav (~200ms CPU)"; color: "#6EE7B7"; font.pixelSize: 11 }
                            }
                            Rectangle {
                                height: 30; implicitWidth: 104; radius: 8; color: "#225E8BFF"; border.width: 1; border.color: "#555E8BFF"
                                Text { anchors.centerIn: parent; text: "Test Voice"; color: "#F5F6FA"; font.pixelSize: 11; font.weight: Font.Bold }
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: vortex.testAxisSheldonVoice() }
                            }
                            ToggleSwitch {
                                checked: Boolean(!vortex.axisConfig || vortex.axisConfig.voice_cloning_enabled !== false)
                                accentColor: settingsRoot.accentColor
                                onToggled: vortex.setAxisVoiceCloning(!(vortex.axisConfig && vortex.axisConfig.voice_cloning_enabled !== false))
                            }
                        }
                    }
                }
            }

            // 8. Network & Audio
            ColumnLayout {
                visible: settingsRoot.activePage === "network"
                Layout.fillWidth: true; spacing: 10
                Text { text: "Network, Bluetooth & PipeWire Audio"; color: "#F5F6FA"; font.pixelSize: 19; font.weight: Font.Bold }
                Text { text: "Wi-Fi 6 (Vortex-5G) · Bluetooth Controllers Ready · PipeWire 48 kHz Low-Latency"; color: "#9AA2B8"; font.pixelSize: 12 }
            }
        }
    }
}
