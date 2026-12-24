import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Guided 4-Step First-Boot Setup (OOBE) Wizard for VortexOS
// Includes Name, Linux Username & Password provisioning, then hands off directly to
// InitSplash ("VortexOS is being Initialized, Please be patient" -> "Welcome, <Name>" -> Desktop).
Item {
    id: oobe
    property bool active: false
    property color accentColor: "#6E7BF2"
    signal finished()

    anchors.fill: parent
    z: 860
    visible: active

    property int step: 0
    property bool usernameEdited: false
    property string accountError: ""

    function slugUsername(raw) {
        return String(raw || "").trim().toLowerCase().replace(/[^a-z0-9_-]+/g, "").replace(/^[^a-z]+/, "").slice(0, 32)
    }

    function initialsFor(fn, un) {
        var parts = String(fn || "").trim().split(/\s+/).filter(function(x) { return x.length > 0 })
        if (parts.length >= 2) return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
        if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
        var u = String(un || "G")
        return u.length > 0 ? u[0].toUpperCase() : "G"
    }

    function validateAccount() {
        oobe.accountError = ""
        var fn = fullNameField.text.trim()
        var un = slugUsername(usernameField.text || fn)
        var pw = passwordField.text
        var pwc = passwordConfirmField.text
        if (fn.length === 0) {
            oobe.accountError = "Please enter your Full Name."
            return false
        }
        if (un.length === 0) {
            oobe.accountError = "Username must start with a letter and use lowercase letters, digits, '-' or '_'."
            return false
        }
        if (pw.length > 0 && pw.length < 4) {
            oobe.accountError = "Password must be at least 4 characters (or leave blank for Enter unlock)."
            return false
        }
        if (pw !== pwc) {
            oobe.accountError = "Passwords do not match."
            return false
        }
        usernameField.text = un
        return true
    }

    Rectangle { anchors.fill: parent; color: "#EC04060B" }

    Rectangle {
        width: Math.min(640, parent.width - 40)
        height: 456
        anchors.centerIn: parent
        radius: 20
        color: "#F214161D"
        border.width: 1
        border.color: "#2EFFFFFF"

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 28
            spacing: 14

            // Step indicator dots
            RowLayout {
                Layout.fillWidth: true
                Text { text: "VORTEXOS FIRST-BOOT SETUP  ·  STEP " + (oobe.step + 1) + " OF 4"; color: "#9BA1B4"; font.pixelSize: 11; font.weight: Font.Bold; font.letterSpacing: 1.0; Layout.fillWidth: true }
                RowLayout {
                    spacing: 6
                    Repeater {
                        model: 4
                        delegate: Rectangle {
                            required property int index
                            width: index === oobe.step ? 22 : 7; height: 7; radius: 4
                            color: index <= oobe.step ? oobe.accentColor : "#28FFFFFF"
                            Behavior on width { NumberAnimation { duration: 180 } }
                        }
                    }
                }
            }

            // Step 0: Welcome & Hardware Detection
            ColumnLayout {
                visible: oobe.step === 0
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 12
                Text { text: "Welcome to VortexOS"; color: "#FFFFFF"; font.pixelSize: 28; font.weight: Font.Bold }
                Text { text: "Your hardware was automatically probed and configured at boot:"; color: "#9BA1B4"; font.pixelSize: 13 }
                Rectangle {
                    Layout.fillWidth: true; implicitHeight: hwBox.implicitHeight + 28; radius: 12; color: "#0CFFFFFF"; border.width: 1; border.color: "#1AFFFFFF"
                    ColumnLayout {
                        id: hwBox; anchors.fill: parent; anchors.margins: 14; spacing: 6
                        Text { text: "GPU: " + vortex.gpuSummary; color: "#F2F4F8"; font.pixelSize: 13; font.weight: Font.DemiBold }
                        Text { text: "Android Acceleration: " + vortex.waydroidGpuBadge; color: "#6EE7B7"; font.pixelSize: 12.5 }
                        Text { text: "Memory & Swap: " + vortex.ramSummary + " (zram zstd active)"; color: "#9BA1B4"; font.pixelSize: 12 }
                    }
                }
                Item { Layout.fillHeight: true }
            }

            // Step 1: Create Your Account (Name, Username, Password)
            ColumnLayout {
                visible: oobe.step === 1
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 10
                Text { text: "Create Your Local Account"; color: "#FFFFFF"; font.pixelSize: 24; font.weight: Font.Bold }
                Text { text: "Your display name, Linux username (/home), and Lock Screen password stay strictly local on this PC."; color: "#9BA1B4"; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true }

                Rectangle {
                    Layout.fillWidth: true; height: 56; radius: 12; color: "#1A5E8BFF"; border.width: 1; border.color: "#445E8BFF"
                    RowLayout {
                        anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 12; spacing: 12
                        Rectangle {
                            width: 36; height: 36; radius: 10; color: oobe.accentColor
                            Text { anchors.centerIn: parent; text: oobe.initialsFor(fullNameField.text, usernameField.text); color: "#FFFFFF"; font.pixelSize: 14; font.weight: Font.Bold }
                        }
                        ColumnLayout {
                            spacing: 1
                            Text { text: fullNameField.text.trim().length > 0 ? fullNameField.text.trim() : "Your Name"; color: "#F5F6FA"; font.pixelSize: 13.5; font.weight: Font.Bold }
                            Text {
                                property string previewU: oobe.slugUsername(usernameField.text || fullNameField.text) || "username"
                                text: "@" + previewU + "  ·  /home/" + previewU
                                color: "#B8C6E4"; font.family: "monospace"; font.pixelSize: 11
                            }
                        }
                    }
                }

                GridLayout {
                    Layout.fillWidth: true; columns: 2; columnSpacing: 10; rowSpacing: 8

                    TextField {
                        id: fullNameField
                        Layout.fillWidth: true; height: 38
                        placeholderText: "Full Name (e.g. Alex Carter)"
                        placeholderTextColor: "#7E88A2"; color: "#F5F6FA"; font.pixelSize: 12.5
                        background: Rectangle { radius: 9; color: "#12FFFFFF"; border.width: 1; border.color: fullNameField.activeFocus ? oobe.accentColor : "#22FFFFFF" }
                        onTextChanged: {
                            oobe.accountError = ""
                            if (!oobe.usernameEdited) {
                                var first = text.trim().split(/\s+/)[0] || ""
                                usernameField.text = oobe.slugUsername(first)
                            }
                        }
                    }

                    TextField {
                        id: usernameField
                        Layout.fillWidth: true; height: 38
                        placeholderText: "Username (e.g. alex)"
                        placeholderTextColor: "#7E88A2"; color: "#F5F6FA"; font.family: "monospace"; font.pixelSize: 12.5
                        background: Rectangle { radius: 9; color: "#12FFFFFF"; border.width: 1; border.color: usernameField.activeFocus ? oobe.accentColor : "#22FFFFFF" }
                        onTextEdited: {
                            oobe.accountError = ""
                            oobe.usernameEdited = text.trim().length > 0
                            var s = oobe.slugUsername(text)
                            if (text !== s) text = s
                        }
                    }

                    TextField {
                        id: passwordField
                        Layout.fillWidth: true; height: 38
                        echoMode: TextInput.Password
                        placeholderText: "Password (blank = Enter unlock)"
                        placeholderTextColor: "#7E88A2"; color: "#F5F6FA"; font.pixelSize: 12.5
                        background: Rectangle { radius: 9; color: "#12FFFFFF"; border.width: 1; border.color: passwordField.activeFocus ? oobe.accentColor : "#22FFFFFF" }
                        onTextChanged: oobe.accountError = ""
                    }

                    TextField {
                        id: passwordConfirmField
                        Layout.fillWidth: true; height: 38
                        echoMode: TextInput.Password
                        placeholderText: "Confirm Password"
                        placeholderTextColor: "#7E88A2"; color: "#F5F6FA"; font.pixelSize: 12.5
                        background: Rectangle { radius: 9; color: "#12FFFFFF"; border.width: 1; border.color: passwordConfirmField.activeFocus ? oobe.accentColor : "#22FFFFFF" }
                        onTextChanged: oobe.accountError = ""
                    }
                }

                Text {
                    visible: oobe.accountError.length > 0
                    text: oobe.accountError
                    color: "#FCA5A5"; font.pixelSize: 11.5; font.weight: Font.DemiBold
                }
                Item { Layout.fillHeight: true }
            }

            // Step 2: Power-Aware Modes & Dual-Boot Startup Picker
            ColumnLayout {
                visible: oobe.step === 2
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 12
                Text { text: "Power & Startup Boot Menu"; color: "#F5F6FA"; font.pixelSize: 24; font.weight: Font.Bold }
                Text {
                    text: "• AC Power -> Gaming Mode  |  Battery -> Eco Horizon  |  Desktop anytime\n• " + (vortex.hasOtherOs ? "Dual/Multi-Boot detected in UEFI — choose how startup behaves:" : "Single-Boot detected (VortexOS only) — fast direct boot enabled by default:")
                    color: "#CBD5E1"; font.pixelSize: 12.5; lineHeight: 1.4; wrapMode: Text.WordWrap; Layout.fillWidth: true
                }
                Rectangle {
                    Layout.fillWidth: true; implicitHeight: bootCol.implicitHeight + 24; radius: 14
                    color: "#0DFFFFFF"; border.width: 1; border.color: "#22FFFFFF"
                    ColumnLayout {
                        id: bootCol; anchors.fill: parent; anchors.margins: 12; spacing: 8
                        Text { text: "STARTUP OS PICKER POLICY"; color: "#8FA8FF"; font.pixelSize: 10; font.weight: Font.Bold; font.letterSpacing: 1.2 }
                        SegmentedControl {
                            accentColor: oobe.accentColor
                            currentValue: vortex.bootMenuPolicy
                            items: [
                                { value: "auto", label: "Auto (5s Dual-Boot)" },
                                { value: "hide", label: "Skip Menu" },
                                { value: "show", label: "Always Show" }
                            ]
                            onSelected: function(v) { vortex.setBootMenuPolicy(String(v)) }
                        }
                        Text {
                            text: vortex.bootMenuPolicy === "auto"
                                ? "Recommended: Shows a 5s OS picker when dual-booted and auto-hides on single-boot PCs."
                                : (vortex.bootMenuPolicy === "hide"
                                    ? "Always boots straight into VortexOS with zero delay; switch OS anytime from Lock Screen."
                                    : "Always displays the 5s startup picker (including bootc rollback & UEFI Firmware).")
                            color: "#9AA2B8"; font.pixelSize: 11; wrapMode: Text.WordWrap; Layout.fillWidth: true
                        }
                    }
                }
                Item { Layout.fillHeight: true }
            }

            // Step 3: Ready to Initialize (Straight to Init + Welcome -> Desktop)
            ColumnLayout {
                visible: oobe.step === 3
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 12
                Text { text: "Ready to Initialize VortexOS"; color: "#FFFFFF"; font.pixelSize: 26; font.weight: Font.Bold }
                Text {
                    text: "Account: " + (fullNameField.text.trim() || "gamer") + " (@" + (oobe.slugUsername(usernameField.text || fullNameField.text) || "gamer") + ") · " + (passwordField.text.length > 0 ? "Password Protected" : "Passwordless Unlock") + "\n\nNext, VortexOS will initialize your desktop workspace and welcome you directly in — no extra Lock Screen step. Once on Desktop, open Settings -> Axis AI to add your Google AI Studio key, Voiceprint, and Face Scanner."
                    color: "#CBD5E1"; font.pixelSize: 13; lineHeight: 1.45; wrapMode: Text.WordWrap; Layout.fillWidth: true
                }
                Item { Layout.fillHeight: true }
            }

            // Footer Navigation
            RowLayout {
                Layout.fillWidth: true; spacing: 10
                Rectangle {
                    visible: oobe.step > 0
                    height: 38; implicitWidth: 94; radius: 9; color: "#18FFFFFF"
                    Text { anchors.centerIn: parent; text: "Back"; color: "#F2F4F8"; font.pixelSize: 13 }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: oobe.step -= 1 }
                }
                Item { Layout.fillWidth: true }
                Rectangle {
                    height: 38; implicitWidth: 162; radius: 9; color: oobe.accentColor
                    Text { anchors.centerIn: parent; text: oobe.step < 3 ? "Continue ->" : "Initialize VortexOS ->"; color: "#FFFFFF"; font.pixelSize: 13; font.weight: Font.Bold }
                    MouseArea {
                        anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                        onClicked: {
                            if (oobe.step === 1 && !oobe.validateAccount()) return
                            if (oobe.step < 3) {
                                oobe.step += 1
                            } else {
                                if (!oobe.validateAccount()) { oobe.step = 1; return }
                                if (vortex.configureOobeAccount(fullNameField.text, usernameField.text, passwordField.text)) {
                                    oobe.finished()
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
