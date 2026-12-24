import QtQuick
import QtQuick.Layouts

// VortexOS 2.0 ("Aether Tactile") Cinematic Hero Stage
// Displays official Steam CDN hero.jpg + transparent logo.png, tactile runtime chips,
// and a live Frametime Oscilloscope Canvas badge in the bottom-right corner.
Rectangle {
    id: hero
    property var game: ({})
    property color accentColor: "#5E8BFF"
    signal launchRequested()
    signal openPerformance()

    readonly property bool hasRealHero: Boolean(game && game.hero_uri && game.hero_uri.length > 0)
    readonly property bool hasRealLogo: Boolean(game && game.logo_uri && game.logo_uri.length > 0)

    height: 332
    radius: 22
    color: "#07090F"
    border.width: 1
    border.color: "#26FFFFFF"
    clip: true

    property bool launchingPulse: false
    property real oscPhase: 0.0

    Timer { id: pulseTimer; interval: 1400; onTriggered: hero.launchingPulse = false }
    Timer {
        interval: 80
        running: hero.visible
        repeat: true
        onTriggered: {
            hero.oscPhase += 0.25
            oscCanvas.requestPaint()
        }
    }

    // Real Steam Hero Key Art
    Image {
        visible: hero.hasRealHero
        anchors.fill: parent
        source: hero.hasRealHero ? hero.game.hero_uri : ""
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }

    // Procedural fallback when custom game has no local hero.jpg
    GameArt {
        visible: !hero.hasRealHero
        anchors.fill: parent
        motif: hero.game && hero.game.art_motif ? hero.game.art_motif : "ring"
        artColor: hero.game && hero.game.art_color ? hero.game.art_color : "#4633B8"
    }

    // Deep atmospheric left-to-right readability scrim
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0.0; color: "#F0030407" }
            GradientStop { position: 0.52; color: "#A0030407" }
            GradientStop { position: 1.0; color: "#1A030407" }
        }
    }

    ColumnLayout {
        anchors.left: parent.left
        anchors.bottom: parent.bottom
        anchors.right: oscBadge.left
        anchors.margins: 30
        anchors.rightMargin: 20
        spacing: 12

        // Real Transparent Game Logo PNG or Sculpted Title
        Image {
            visible: hero.hasRealLogo
            source: hero.hasRealLogo ? hero.game.logo_uri : ""
            Layout.maximumHeight: 108
            Layout.maximumWidth: 380
            fillMode: Image.PreserveAspectFit
            asynchronous: true
        }

        Text {
            visible: !hero.hasRealLogo
            Layout.fillWidth: true
            text: hero.game && hero.game.title ? hero.game.title : "VortexOS"
            color: "#F5F6FA"
            font.pixelSize: 40
            font.weight: Font.ExtraBold
            elide: Text.ElideRight
        }

        RowLayout {
            spacing: 8
            Repeater {
                model: [
                    hero.game && hero.game.platform_label ? hero.game.platform_label : "Windows",
                    hero.game && hero.game.runtime_badge ? hero.game.runtime_badge : "Proton + ntsync",
                    (vortex.selectedProfile && vortex.selectedProfile.upscaler_label ? vortex.selectedProfile.upscaler_label : "FSR Quality") + (vortex.hasCustomProfile ? " · Custom" : ""),
                    vortex.gpuTemp + " · " + vortex.packagePower
                ]
                delegate: Rectangle {
                    required property var modelData
                    height: 28
                    implicitWidth: chipTxt.implicitWidth + 20
                    radius: 9
                    color: "#C413151B"
                    border.width: 1
                    border.color: "#26FFFFFF"
                    Text { id: chipTxt; anchors.centerIn: parent; text: modelData; color: "#E8ECF4"; font.pixelSize: 11.5; font.weight: Font.Medium }
                }
            }
        }

        RowLayout {
            Layout.topMargin: 4
            spacing: 10

            Rectangle {
                height: 44
                implicitWidth: playTxt.implicitWidth + 56
                radius: 22
                color: "#F5F6FA"
                opacity: playMouse.containsMouse ? 0.90 : 1.0
                Text { id: playTxt; anchors.centerIn: parent; text: hero.launchingPulse ? "Launching..." : "Play Now"; color: "#07090F"; font.pixelSize: 14; font.weight: Font.Bold }
                MouseArea {
                    id: playMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    onClicked: { hero.launchingPulse = true; pulseTimer.restart(); hero.launchRequested() }
                }
            }

            Rectangle {
                height: 44
                implicitWidth: perfTxt.implicitWidth + 32
                radius: 22
                color: perfMouse.containsMouse ? "#CC222634" : "#BD13151B"
                border.width: 1
                border.color: "#2EFFFFFF"
                Text { id: perfTxt; anchors.centerIn: parent; text: "Performance & Driver"; color: "#F5F6FA"; font.pixelSize: 13; font.weight: Font.Medium }
                MouseArea { id: perfMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: hero.openPerformance() }
            }
        }
    }

    // Live Frametime Oscilloscope Telemetry Badge (Bottom-Right)
    Rectangle {
        id: oscBadge
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 24
        width: 226
        height: 86
        radius: 16
        color: "#CC0E1017"
        border.width: 1
        border.color: "#28FFFFFF"

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 12
            spacing: 6

            RowLayout {
                Layout.fillWidth: true
                Rectangle { width: 6; height: 6; radius: 3; color: "#2DD4A0" }
                Text {
                    text: (vortex.fpsLimit > 0 ? vortex.fpsLimit + " FPS" : "UNCAPPED") + " · 16.6ms"
                    color: "#F5F6FA"
                    font.family: "monospace"
                    font.pixelSize: 10.5
                    font.weight: Font.Bold
                    Layout.fillWidth: true
                }
                Text { text: vortex.gpuClock; color: "#8FA8FF"; font.family: "monospace"; font.pixelSize: 10 }
            }

            Canvas {
                id: oscCanvas
                Layout.fillWidth: true
                Layout.fillHeight: true
                onPaint: {
                    var ctx = getContext("2d")
                    ctx.clearRect(0, 0, width, height)
                    ctx.beginPath()
                    var mid = height * 0.55
                    for (var x = 0; x <= width; x += 4) {
                        var jitter = Math.sin(x * 0.14 + hero.oscPhase) * 2.4 + Math.cos(x * 0.06 - hero.oscPhase * 0.6) * 1.4
                        var y = mid + jitter
                        if (x === 0) ctx.moveTo(x, y)
                        else ctx.lineTo(x, y)
                    }
                    ctx.strokeStyle = "#2DD4A0"
                    ctx.lineWidth = 2
                    ctx.stroke()
                }
            }
        }
    }
}
