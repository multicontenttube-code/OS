import QtQuick
import QtQuick.Layouts

// VortexOS 2.0 ("Aether Tactile") 3D Cinema Boot Splash & Mode-Switch Handoff Overlay
Rectangle {
    id: splash
    property bool active: false
    property bool isBootMode: true
    property string titleText: "VORTEX OS"
    property string statusText: "Starting Fedora Atomic bootc kernel 7.1.8-ogc..."
    signal completed()

    anchors.fill: parent
    z: 900
    color: isBootMode ? "#03050A" : "#D905070C"
    visible: opacity > 0.01
    opacity: active ? 1.0 : 0.0
    clip: true

    Behavior on opacity { NumberAnimation { duration: 420; easing.type: Easing.OutCubic } }

    property real progress: 0.10
    property int stepIdx: 0

    Component.onCompleted: {
        if (active && isBootMode) {
            vortex.playBootAudio()
        }
    }

    onActiveChanged: {
        if (active && isBootMode) {
            stepIdx = 0
            progress = 0.08
            statusText = "Starting Fedora Atomic bootc kernel 7.1.8-ogc..."
            cinemaDolly.restart()
            vortex.playBootAudio()
        } else if (!active) {
            vortex.stopBootAudio()
        }
    }

    Timer {
        id: bootStepTimer
        running: splash.active && splash.isBootMode
        interval: 1520
        repeat: true
        onTriggered: {
            splash.stepIdx += 1
            if (splash.stepIdx === 1) {
                splash.progress = 0.34
                splash.statusText = "vortex-gpu-probe: " + vortex.gpuSummary
            } else if (splash.stepIdx === 2) {
                splash.progress = 0.68
                splash.statusText = "Activating zram (zstd), scx_lavd, /dev/ntsync & Waydroid binder..."
            } else if (splash.stepIdx === 3) {
                splash.progress = 1.0
                splash.statusText = "Handing display to Aether Tactile Wayland Lock Screen..."
            } else {
                bootStepTimer.stop()
                splash.completed()
            }
        }
    }

    // Blender 3D "Aether Singularity" Hero Stage (Cold Boot)
    Image {
        id: bootArtwork
        anchors.fill: parent
        visible: splash.isBootMode && status === Image.Ready
        source: vortex.bootPosterUri
        fillMode: Image.PreserveAspectFit
        smooth: true
        mipmap: true
        transformOrigin: Item.Center

        SequentialAnimation {
            id: cinemaDolly
            running: splash.active && splash.isBootMode
            ParallelAnimation {
                NumberAnimation { target: bootArtwork; property: "opacity"; from: 0.0; to: 1.0; duration: 950; easing.type: Easing.OutCubic }
                NumberAnimation { target: bootArtwork; property: "scale"; from: 0.94; to: 1.03; duration: 6000; easing.type: Easing.OutCubic }
            }
        }
    }

    // Subtle bottom cinema vignette for crisp HUD legibility over 3D render
    Rectangle {
        visible: bootArtwork.visible
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: 140
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#0003050A" }
            GradientStop { position: 1.0; color: "#EB03050A" }
        }
    }

    // Concentric Kinetic Radar Rings (Mode-Switch Handoff + Automatic Fallback)
    Item {
        visible: !bootArtwork.visible
        anchors.centerIn: parent
        width: 340
        height: 340

        Repeater {
            model: [
                { sz: 320, dur: 3600, baseOp: 0.08 },
                { sz: 230, dur: 2800, baseOp: 0.14 },
                { sz: 148, dur: 2200, baseOp: 0.22 }
            ]
            delegate: Rectangle {
                required property var modelData
                anchors.centerIn: parent
                width: modelData.sz
                height: modelData.sz
                radius: modelData.sz / 2
                color: "transparent"
                border.width: 1
                border.color: "#5E8BFF"
                opacity: modelData.baseOp

                SequentialAnimation on scale {
                    running: splash.active && !bootArtwork.visible
                    loops: Animation.Infinite
                    NumberAnimation { from: 0.94; to: 1.06; duration: modelData.dur; easing.type: Easing.InOutSine }
                    NumberAnimation { from: 1.06; to: 0.94; duration: modelData.dur; easing.type: Easing.InOutSine }
                }
            }
        }
    }

    // Center Emblem Stack (Mode-Switch Handoff + Fallback when 3D render is absent)
    ColumnLayout {
        visible: !bootArtwork.visible
        anchors.centerIn: parent
        spacing: 20

        Item {
            Layout.alignment: Qt.AlignHCenter
            width: 72
            height: 72

            Rectangle {
                anchors.centerIn: parent
                width: 68
                height: 68
                radius: 34
                color: "#185E8BFF"
                border.width: 1
                border.color: "#445E8BFF"
            }

            VortexLogo {
                anchors.centerIn: parent
                width: 42
                height: 42
                accentColor: "#F5F6FA"

                RotationAnimator on rotation {
                    from: 0
                    to: 360
                    duration: 2800
                    loops: Animation.Infinite
                    running: splash.active && !bootArtwork.visible
                }
            }
        }

        ColumnLayout {
            Layout.alignment: Qt.AlignHCenter
            spacing: 4

            Text {
                Layout.alignment: Qt.AlignHCenter
                text: splash.titleText
                color: "#F5F6FA"
                font.pixelSize: splash.isBootMode ? 19 : 16
                font.weight: Font.Bold
                font.letterSpacing: splash.isBootMode ? 6.0 : 1.0
            }

            Text {
                visible: splash.isBootMode
                Layout.alignment: Qt.AlignHCenter
                text: "WINDOWS  ·  LINUX  ·  ANDROID"
                color: "#5E8BFF"
                font.pixelSize: 10.5
                font.weight: Font.DemiBold
                font.letterSpacing: 2.6
            }
        }

        Text {
            visible: !splash.isBootMode
            Layout.alignment: Qt.AlignHCenter
            text: splash.statusText
            color: "#9AA2B8"
            font.family: "monospace"
            font.pixelSize: 11.5
        }
    }

    // Slim Bottom-Anchored Boot Progress & Kernel Telemetry HUD
    ColumnLayout {
        visible: splash.isBootMode
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 28
        spacing: 8

        Rectangle {
            Layout.alignment: Qt.AlignHCenter
            width: 248
            height: 3
            radius: 2
            color: "#1FFFFFFF"
            clip: true

            Rectangle {
                width: parent.width * splash.progress
                height: parent.height
                radius: 2
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0.0; color: "#3D7EFF" }
                    GradientStop { position: 0.55; color: "#63F2FF" }
                    GradientStop { position: 1.0; color: "#F5F6FA" }
                }
                Behavior on width { NumberAnimation { duration: 420; easing.type: Easing.OutCubic } }
            }
        }

        Text {
            Layout.alignment: Qt.AlignHCenter
            text: splash.statusText
            color: "#B8C6E4"
            font.family: "monospace"
            font.pixelSize: 11
        }
    }
}
