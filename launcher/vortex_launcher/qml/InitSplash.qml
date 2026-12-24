import QtQuick
import QtQuick.Layouts

// Post-OOBE Full-Screen Initialization & Welcome Sequence ("VortexOS is being Initialized, Please be patient" -> "Welcome, <Name>")
Rectangle {
    id: initRoot
    property bool active: false
    property color accentColor: "#5E8BFF"
    signal finished()

    anchors.fill: parent
    z: 880
    color: "#03050A"
    visible: opacity > 0.01
    opacity: active ? 1.0 : 0.0
    clip: true

    Behavior on opacity { NumberAnimation { duration: 480; easing.type: Easing.OutCubic } }

    property bool welcomePhase: false
    property real progress: 0.16
    property int stageIdx: 0
    property string statusLine: "Creating local account @" + vortex.userName + " & initializing /home/" + vortex.userName + "..."

    readonly property string firstName: {
        var n = String(vortex.userFullName || "").trim()
        if (n.length === 0) return ""
        return n.split(/\s+/)[0]
    }

    onActiveChanged: {
        if (active) {
            welcomePhase = false
            stageIdx = 0
            progress = 0.16
            statusLine = "Creating local account @" + vortex.userName + " & initializing /home/" + vortex.userName + "..."
            stageTimer.restart()
        } else {
            stageTimer.stop()
            welcomeTimer.stop()
        }
    }

    Timer {
        id: stageTimer
        interval: 880
        repeat: true
        onTriggered: {
            initRoot.stageIdx += 1
            if (initRoot.stageIdx === 1) {
                initRoot.progress = 0.46
                initRoot.statusLine = "Applying GPU profile (" + vortex.gpuSummary + ") & scx_lavd scheduler..."
            } else if (initRoot.stageIdx === 2) {
                initRoot.progress = 0.78
                initRoot.statusLine = "Staging Windows Proton + ntsync, Native Vulkan & Waydroid runtimes..."
            } else if (initRoot.stageIdx === 3) {
                initRoot.progress = 1.0
                initRoot.statusLine = "Finalizing Aether Tactile Desktop Workspace..."
            } else {
                stageTimer.stop()
                initRoot.welcomePhase = true
                welcomeTimer.restart()
            }
        }
    }

    Timer {
        id: welcomeTimer
        interval: 1850
        repeat: false
        onTriggered: initRoot.finished()
    }

    // Ambient Cobalt/Jade Aurora Glow
    Rectangle {
        anchors.centerIn: parent
        width: 560
        height: 560
        radius: 280
        color: initRoot.welcomePhase ? "#222DD4A0" : "#1E5E8BFF"
        Behavior on color { ColorAnimation { duration: 500 } }
    }

    ColumnLayout {
        anchors.centerIn: parent
        width: Math.min(620, parent.width - 48)
        spacing: 16

        // Rotating Kinetic Vortex Emblem
        Item {
            Layout.alignment: Qt.AlignHCenter
            width: 108
            height: 108

            Rectangle {
                anchors.fill: parent
                radius: 54
                color: "transparent"
                border.width: 2
                border.color: initRoot.welcomePhase ? "#992DD4A0" : "#445E8BFF"
                Behavior on border.color { ColorAnimation { duration: 400 } }

                RotationAnimator on rotation {
                    from: 0; to: 360; duration: 2400; loops: Animation.Infinite
                    running: initRoot.active && !initRoot.welcomePhase
                }
            }

            VortexLogo {
                anchors.centerIn: parent
                width: 44
                height: 44
                accentColor: "#F5F6FA"
                scale: initRoot.welcomePhase ? 1.1 : 1.0
                Behavior on scale { NumberAnimation { duration: 420; easing.type: Easing.OutBack } }
            }
        }

        // Phase Pill Badge
        Rectangle {
            Layout.alignment: Qt.AlignHCenter
            height: 26
            implicitWidth: badgeTxt.implicitWidth + 24
            radius: 13
            color: initRoot.welcomePhase ? "#262DD4A0" : "#225E8BFF"
            border.width: 1
            border.color: initRoot.welcomePhase ? "#662DD4A0" : "#555E8BFF"

            Text {
                id: badgeTxt
                anchors.centerIn: parent
                text: initRoot.welcomePhase ? "VORTEXOS 2.0  ·  READY" : "FIRST-BOOT INITIALIZATION"
                color: initRoot.welcomePhase ? "#6EE7B7" : "#93B4FF"
                font.family: "monospace"
                font.pixelSize: 10.5
                font.weight: Font.Bold
                font.letterSpacing: 1.6
            }
        }

        // Main Headline
        Text {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            text: initRoot.welcomePhase
                ? (initRoot.firstName.length > 0 ? ("Welcome, " + initRoot.firstName) : "Welcome to VortexOS")
                : "VortexOS is being Initialized, Please be patient"
            color: "#F5F7FC"
            font.pixelSize: initRoot.welcomePhase ? 38 : 28
            font.weight: Font.Bold
        }

        // Live Provisioning Stage / Welcome Subtext
        Text {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            text: initRoot.welcomePhase
                ? "Your Aether Tactile desktop, GPU profile, and 3 gaming runtimes are ready."
                : initRoot.statusLine
            color: "#B8C6E4"
            font.pixelSize: 13.5
        }

        // Progress Bar (hidden once Welcome phase begins)
        Rectangle {
            visible: !initRoot.welcomePhase
            Layout.alignment: Qt.AlignHCenter
            width: 280
            height: 4
            radius: 2
            color: "#1FFFFFFF"
            clip: true

            Rectangle {
                width: parent.width * initRoot.progress
                height: parent.height
                radius: 2
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0.0; color: "#5E8BFF" }
                    GradientStop { position: 0.6; color: "#63F2FF" }
                    GradientStop { position: 1.0; color: "#2DD4A0" }
                }
                Behavior on width { NumberAnimation { duration: 480; easing.type: Easing.OutCubic } }
            }
        }

        Text {
            Layout.alignment: Qt.AlignHCenter
            text: "@" + vortex.userName + "  ·  /home/" + vortex.userName + "  ·  " + vortex.gpuSummary
            color: "#7E8BA8"
            font.family: "monospace"
            font.pixelSize: 11
        }

        // Direct Desktop CTA during Welcome Phase
        Rectangle {
            visible: initRoot.welcomePhase
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: 6
            height: 40
            implicitWidth: enterLbl.implicitWidth + 36
            radius: 20
            color: initRoot.accentColor
            Text {
                id: enterLbl
                anchors.centerIn: parent
                text: "Enter Desktop ->"
                color: "#FFFFFF"
                font.pixelSize: 13
                font.weight: Font.Bold
            }
            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: {
                    welcomeTimer.stop()
                    initRoot.finished()
                }
            }
        }
    }
}
