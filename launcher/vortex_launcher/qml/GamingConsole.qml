import QtQuick
import QtQuick.Layouts

// VortexOS 2.0 ("Aether Tactile") 3D Perspective Cover-Flow Gaming Console
// Exact 1:1 visual & interactive match to the Windows browser preview (#env-gaming):
// - Full-bleed parallax hero.jpg artwork + dual-axis obsidian readability scrim
// - Floating left glass Spine rail (ALL / WIN / LNX / AND + Desktop + Quick HUD)
// - Floating top telemetry & mode pills (no boxed TopBar cutting off artwork)
// - Center-left transparent game logo.png, metadata pills, live Frametime Oscilloscope,
//   luminous white Launch button & Per-Game Profile button
// - Bottom 3D Y-axis perspective Cover-Flow capsule rail (left +15 deg, selected 0 deg, right -15 deg)
Item {
    id: consoleRoot
    property color accentColor: "#5E8BFF"
    signal switchDesktop()
    signal switchEnergy()
    signal openHud()
    signal openAddGame()

    property int selectedIndex: 0
    property bool launchingPulse: false
    property real oscPhase: 0.0
    property string clockText: Qt.formatTime(new Date(), vortex.clock24h ? "HH:mm" : "h:mm AP")

    readonly property var currentGame: {
        var list = vortex.games || []
        if (list.length === 0) return ({})
        var idx = Math.max(0, Math.min(list.length - 1, selectedIndex))
        return list[idx] || vortex.selectedGame || ({})
    }
    readonly property bool hasRealHero: Boolean(currentGame && currentGame.hero_uri && currentGame.hero_uri.length > 0)
    readonly property bool hasRealLogo: Boolean(currentGame && currentGame.logo_uri && currentGame.logo_uri.length > 0)

    function selectByIndex(idx) {
        var list = vortex.games || []
        if (list.length === 0) return
        var clamped = Math.max(0, Math.min(list.length - 1, idx))
        consoleRoot.selectedIndex = clamped
        vortex.selectGame(list[clamped].id)
        centerCardInRail(clamped)
    }

    function stepSelection(delta) {
        selectByIndex(consoleRoot.selectedIndex + delta)
    }

    function centerCardInRail(idx) {
        if (!cfFlick) return
        var approxCenter = idx * 145 + 72
        var targetX = Math.max(0, Math.min(Math.max(0, cfFlick.contentWidth - cfFlick.width), approxCenter - cfFlick.width * 0.42))
        cfFlick.contentX = targetX
    }

    Connections {
        target: vortex
        function onGamesChanged() {
            var list = vortex.games || []
            if (list.length === 0) {
                consoleRoot.selectedIndex = 0
                return
            }
            var found = -1
            for (var i = 0; i < list.length; i++) {
                if (list[i].id === vortex.selectedGameId) { found = i; break }
            }
            consoleRoot.selectedIndex = found >= 0 ? found : 0
            if (found < 0 && list.length > 0) vortex.selectGame(list[0].id)
        }
        function onSelectionChanged() {
            var list = vortex.games || []
            for (var i = 0; i < list.length; i++) {
                if (list[i].id === vortex.selectedGameId) {
                    consoleRoot.selectedIndex = i
                    break
                }
            }
        }
    }

    Timer {
        interval: 1000
        running: consoleRoot.visible
        repeat: true
        onTriggered: consoleRoot.clockText = Qt.formatTime(new Date(), vortex.clock24h ? "HH:mm" : "h:mm AP")
    }
    Timer { id: launchPulseTimer; interval: 1400; onTriggered: consoleRoot.launchingPulse = false }
    Timer {
        interval: 80
        running: consoleRoot.visible
        repeat: true
        onTriggered: {
            consoleRoot.oscPhase += 0.28
            oscCanvas.requestPaint()
        }
    }

    // Keyboard navigation (Left/Right arrows & Enter/Return)
    Shortcut { sequence: "Left"; enabled: consoleRoot.visible; onActivated: consoleRoot.stepSelection(-1) }
    Shortcut { sequence: "Right"; enabled: consoleRoot.visible; onActivated: consoleRoot.stepSelection(1) }
    Shortcut {
        sequence: "Return"
        enabled: consoleRoot.visible
        onActivated: {
            consoleRoot.launchingPulse = true
            launchPulseTimer.restart()
            vortex.launchSelected()
        }
    }

    // ==================== 1. FULL-BLEED PARALLAX HERO KEY ART ====================
    Rectangle {
        anchors.fill: parent
        color: "#040509"
    }

    Image {
        id: gmHeroImg
        anchors.fill: parent
        anchors.margins: -18
        visible: consoleRoot.hasRealHero
        source: consoleRoot.hasRealHero ? consoleRoot.currentGame.hero_uri : ""
        fillMode: Image.PreserveAspectCrop
        smooth: true
        asynchronous: true
        scale: 1.03
    }

    // Fallback obsidian wallpaper when custom drop-in game has no hero.jpg yet
    Image {
        anchors.fill: parent
        visible: !consoleRoot.hasRealHero
        source: vortex.wallpaperUri
        fillMode: Image.PreserveAspectCrop
        opacity: 0.48
        asynchronous: true
    }

    // Dual-axis atmospheric dark scrim (exact match to .gm-scrim)
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0.0; color: "#F005060A" }
            GradientStop { position: 0.46; color: "#9405060A" }
            GradientStop { position: 1.0; color: "#2E05060A" }
        }
    }
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            orientation: Gradient.Vertical
            GradientStop { position: 0.0; color: "#7005060A" }
            GradientStop { position: 0.56; color: "#5605060A" }
            GradientStop { position: 1.0; color: "#FA05060A" }
        }
    }

    // ==================== 2. FLOATING LEFT GLASS SPINE + MAIN CONSOLE STAGE ====================
    RowLayout {
        anchors.fill: parent
        spacing: 0

        // Floating Left Glass Spine Rail (.gm-spine)
        Rectangle {
            Layout.fillHeight: true
            Layout.preferredWidth: 68
            Layout.topMargin: 18
            Layout.bottomMargin: 18
            Layout.leftMargin: 18
            radius: 22
            color: "#A811131B"
            border.width: 1
            border.color: "#24FFFFFF"

            ColumnLayout {
                anchors.fill: parent
                anchors.topMargin: 14
                anchors.bottomMargin: 14
                spacing: 8

                Repeater {
                    model: [
                        { key: "all", label: "ALL" },
                        { key: "windows", label: "WIN" },
                        { key: "linux", label: "LNX" },
                        { key: "android", label: "AND" }
                    ]
                    delegate: Rectangle {
                        required property var modelData
                        readonly property bool isOn: vortex.platformFilter === modelData.key
                        Layout.alignment: Qt.AlignHCenter
                        width: 44
                        height: 44
                        radius: 14
                        color: isOn ? "#F5F6FA" : (spBtnM.containsMouse ? "#1CFFFFFF" : "transparent")
                        Behavior on color { ColorAnimation { duration: 150 } }

                        Text {
                            anchors.centerIn: parent
                            text: modelData.label
                            color: isOn ? "#090B10" : (spBtnM.containsMouse ? "#FFFFFF" : "#9AA2B8")
                            font.pixelSize: 11
                            font.weight: Font.Bold
                        }

                        MouseArea {
                            id: spBtnM
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                consoleRoot.selectedIndex = 0
                                vortex.setPlatformFilter(modelData.key)
                            }
                        }
                    }
                }

                Item { Layout.fillHeight: true }

                // Desktop shortcut icon
                Rectangle {
                    Layout.alignment: Qt.AlignHCenter
                    width: 44; height: 44; radius: 14
                    color: spDeskM.containsMouse ? "#1EFFFFFF" : "transparent"
                    Image { anchors.centerIn: parent; width: 17; height: 17; source: vortex.uiIconUri("monitor"); opacity: spDeskM.containsMouse ? 1.0 : 0.78 }
                    MouseArea { id: spDeskM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: consoleRoot.switchDesktop() }
                }

                // Quick HUD shortcut icon
                Rectangle {
                    Layout.alignment: Qt.AlignHCenter
                    width: 44; height: 44; radius: 14
                    color: spHudM.containsMouse ? "#1EFFFFFF" : "transparent"
                    Image { anchors.centerIn: parent; width: 17; height: 17; source: vortex.uiIconUri("sliders-horizontal"); opacity: spHudM.containsMouse ? 1.0 : 0.78 }
                    MouseArea { id: spHudM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: consoleRoot.openHud() }
                }
            }
        }

        // Main Console Body (.gm-body)
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.topMargin: 18
            Layout.bottomMargin: 18
            Layout.leftMargin: 28
            Layout.rightMargin: 28
            spacing: 12

            // Floating Top Telemetry & Mode Pills (.gm-top)
            RowLayout {
                Layout.fillWidth: true
                spacing: 8

                // Live Gamescope / Kernel Status Pill
                Rectangle {
                    height: 36
                    implicitWidth: gsRow.implicitWidth + 24
                    radius: 18
                    color: "#B812141C"
                    border.width: 1
                    border.color: "#26FFFFFF"

                    RowLayout {
                        id: gsRow
                        anchors.centerIn: parent
                        spacing: 8
                        Rectangle {
                            width: 7; height: 7; radius: 3.5; color: "#2DD4A0"
                            SequentialAnimation on opacity {
                                running: consoleRoot.visible
                                loops: Animation.Infinite
                                NumberAnimation { from: 1.0; to: 0.45; duration: 900 }
                                NumberAnimation { from: 0.45; to: 1.0; duration: 900 }
                            }
                        }
                        Text {
                            text: "GAMESCOPE · scx_lavd · /dev/ntsync"
                            color: "#E8ECF4"
                            font.family: "monospace"
                            font.pixelSize: 11
                            font.weight: Font.Medium
                        }
                    }
                }

                Item { Layout.fillWidth: true }

                // Right Floating Action Pills (Desktop | Energy | Quick HUD | + Add | Clock)
                Rectangle {
                    height: 36; implicitWidth: dPillR.implicitWidth + 22; radius: 18
                    color: dPillM.containsMouse ? "#28FFFFFF" : "#B812141C"
                    border.width: 1; border.color: "#26FFFFFF"
                    RowLayout {
                        id: dPillR; anchors.centerIn: parent; spacing: 7
                        Image { Layout.preferredWidth: 14; Layout.preferredHeight: 14; fillMode: Image.PreserveAspectFit; source: vortex.uiIconUri("monitor") }
                        Text { text: "Desktop"; color: "#F5F6FA"; font.pixelSize: 12; font.weight: Font.DemiBold }
                    }
                    MouseArea { id: dPillM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: consoleRoot.switchDesktop() }
                }

                Rectangle {
                    height: 36; implicitWidth: ePillR.implicitWidth + 22; radius: 18
                    color: ePillM.containsMouse ? "#282DD4A0" : "#B812141C"
                    border.width: 1; border.color: "#26FFFFFF"
                    RowLayout {
                        id: ePillR; anchors.centerIn: parent; spacing: 7
                        Image { Layout.preferredWidth: 14; Layout.preferredHeight: 14; fillMode: Image.PreserveAspectFit; source: vortex.uiIconUri("zap") }
                        Text { text: "Energy"; color: "#F5F6FA"; font.pixelSize: 12; font.weight: Font.DemiBold }
                    }
                    MouseArea { id: ePillM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: consoleRoot.switchEnergy() }
                }

                Rectangle {
                    height: 36; implicitWidth: qPillR.implicitWidth + 22; radius: 18
                    color: qPillM.containsMouse ? "#2E5E8BFF" : "#B812141C"
                    border.width: 1; border.color: "#26FFFFFF"
                    RowLayout {
                        id: qPillR; anchors.centerIn: parent; spacing: 7
                        Image { Layout.preferredWidth: 14; Layout.preferredHeight: 14; fillMode: Image.PreserveAspectFit; source: vortex.uiIconUri("sliders-horizontal") }
                        Text { text: "Quick HUD"; color: "#F5F6FA"; font.pixelSize: 12; font.weight: Font.DemiBold }
                    }
                    MouseArea { id: qPillM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: consoleRoot.openHud() }
                }

                Rectangle {
                    height: 36; implicitWidth: addPillT.implicitWidth + 22; radius: 18
                    color: addPillM.containsMouse ? "#28FFFFFF" : "#B812141C"
                    border.width: 1; border.color: "#26FFFFFF"
                    Text { id: addPillT; anchors.centerIn: parent; text: "+ Add"; color: "#F5F6FA"; font.pixelSize: 12; font.weight: Font.DemiBold }
                    MouseArea { id: addPillM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: consoleRoot.openAddGame() }
                }

                Rectangle {
                    height: 36; implicitWidth: clkT.implicitWidth + 24; radius: 18
                    color: "#B812141C"; border.width: 1; border.color: "#26FFFFFF"
                    Text { id: clkT; anchors.centerIn: parent; text: consoleRoot.clockText; color: "#F5F6FA"; font.family: "monospace"; font.pixelSize: 12; font.weight: Font.Bold }
                }
            }

            // ==================== 3. CENTER-LEFT CINEMATIC GAME STAGE (.gm-stage) ====================
            Item {
                Layout.fillWidth: true
                Layout.fillHeight: true

                ColumnLayout {
                    anchors.left: parent.left
                    anchors.verticalCenter: parent.verticalCenter
                    width: Math.min(640, parent.width)
                    spacing: 12

                    // Official Transparent Game Logo PNG or Bold Sculpted Title
                    Image {
                        visible: consoleRoot.hasRealLogo
                        source: consoleRoot.hasRealLogo ? consoleRoot.currentGame.logo_uri : ""
                        Layout.maximumHeight: 108
                        Layout.maximumWidth: 380
                        fillMode: Image.PreserveAspectFit
                        smooth: true
                        asynchronous: true
                    }

                    Text {
                        visible: !consoleRoot.hasRealLogo
                        Layout.fillWidth: true
                        text: consoleRoot.currentGame && consoleRoot.currentGame.title ? consoleRoot.currentGame.title : "VortexOS Library"
                        color: "#F5F6FA"
                        font.pixelSize: 44
                        font.weight: Font.ExtraBold
                        elide: Text.ElideRight
                    }

                    // Metadata Pills (Platform · Source | Runtime | Upscaler)
                    RowLayout {
                        spacing: 8
                        Rectangle {
                            height: 32; implicitWidth: pMetaT.implicitWidth + 22; radius: 16
                            color: "#B812141C"; border.width: 1; border.color: "#26FFFFFF"
                            Text {
                                id: pMetaT; anchors.centerIn: parent
                                text: (consoleRoot.currentGame.platform_label || "Windows") + " · " + (consoleRoot.currentGame.source ? String(consoleRoot.currentGame.source).toUpperCase() : "STEAM")
                                color: "#F5F6FA"; font.pixelSize: 12; font.weight: Font.Medium
                            }
                        }
                        Rectangle {
                            height: 32; implicitWidth: rMetaT.implicitWidth + 22; radius: 16
                            color: "#B812141C"; border.width: 1; border.color: "#26FFFFFF"
                            Text {
                                id: rMetaT; anchors.centerIn: parent
                                text: consoleRoot.currentGame.runtime_badge || "Proton + ntsync"
                                color: "#E8ECF4"; font.pixelSize: 12; font.weight: Font.Medium
                            }
                        }
                        Rectangle {
                            height: 32; implicitWidth: uMetaT.implicitWidth + 22; radius: 16
                            color: "#B812141C"; border.width: 1; border.color: "#26FFFFFF"
                            Text {
                                id: uMetaT; anchors.centerIn: parent
                                text: (vortex.selectedProfile && vortex.selectedProfile.upscaler_label ? vortex.selectedProfile.upscaler_label : "FSR Quality") + (vortex.hasCustomProfile ? " · Custom Profile" : "")
                                color: "#6EE7B7"; font.pixelSize: 12; font.weight: Font.DemiBold
                            }
                        }
                    }

                    // Compact Live Frametime Oscilloscope Pill (.gm-osc)
                    Rectangle {
                        height: 38
                        implicitWidth: oscRow.implicitWidth + 24
                        radius: 12
                        color: "#BD0E1016"
                        border.width: 1
                        border.color: "#26FFFFFF"

                        RowLayout {
                            id: oscRow
                            anchors.centerIn: parent
                            spacing: 12

                            Canvas {
                                id: oscCanvas
                                width: 128
                                height: 24
                                onPaint: {
                                    var ctx = getContext("2d")
                                    ctx.clearRect(0, 0, width, height)
                                    ctx.beginPath()
                                    var mid = height * 0.54
                                    for (var x = 0; x <= width; x += 4) {
                                        var y = mid + Math.sin(x * 0.14 + consoleRoot.oscPhase) * 2.6 + Math.cos(x * 0.07 - consoleRoot.oscPhase * 0.7) * 1.4
                                        if (x === 0) ctx.moveTo(x, y)
                                        else ctx.lineTo(x, y)
                                    }
                                    ctx.strokeStyle = "#2DD4A0"
                                    ctx.lineWidth = 2
                                    ctx.stroke()
                                }
                            }

                            Text {
                                text: (vortex.fpsLimit > 0 ? vortex.fpsLimit + " FPS" : "72 FPS") + " · " + (vortex.selectedProfile && vortex.selectedProfile.upscaler_label ? vortex.selectedProfile.upscaler_label : "FSR Quality") + " · " + (vortex.selectedProfile && vortex.selectedProfile.tdp_bias ? String(vortex.selectedProfile.tdp_bias).toUpperCase() : "PERFORMANCE")
                                color: "#F5F6FA"
                                font.family: "monospace"
                                font.pixelSize: 11
                                font.weight: Font.Medium
                            }
                        }
                    }

                    // Primary Luminous White Launch CTA + Per-Game Profile Pill
                    RowLayout {
                        Layout.topMargin: 4
                        spacing: 10

                        Rectangle {
                            height: 44
                            implicitWidth: launchRow.implicitWidth + 46
                            radius: 22
                            color: "#F5F6FA"
                            scale: launchM.containsMouse ? 1.03 : 1.0
                            transform: Translate { y: launchM.containsMouse ? -2 : 0; Behavior on y { NumberAnimation { duration: 140; easing.type: Easing.OutBack } } }
                            Behavior on scale { NumberAnimation { duration: 140; easing.type: Easing.OutBack } }

                            RowLayout {
                                id: launchRow
                                anchors.centerIn: parent
                                spacing: 8
                                Text { text: "▶"; color: "#090B10"; font.pixelSize: 12; font.weight: Font.Bold }
                                Text { text: consoleRoot.launchingPulse ? "Launching..." : "Launch"; color: "#090B10"; font.pixelSize: 14; font.weight: Font.Bold }
                            }

                            MouseArea {
                                id: launchM
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: {
                                    consoleRoot.launchingPulse = true
                                    launchPulseTimer.restart()
                                    vortex.launchSelected()
                                }
                            }
                        }

                        Rectangle {
                            height: 44
                            implicitWidth: profBtnT.implicitWidth + 36
                            radius: 22
                            color: profBtnM.containsMouse ? "#30FFFFFF" : "#B812141C"
                            border.width: 1
                            border.color: "#2EFFFFFF"
                            Text { id: profBtnT; anchors.centerIn: parent; text: "Per-Game Profile & Audio"; color: "#F5F6FA"; font.pixelSize: 13; font.weight: Font.DemiBold }
                            MouseArea { id: profBtnM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: consoleRoot.openHud() }
                        }
                    }
                }
            }

            // ==================== 4. 3D PERSPECTIVE COVER-FLOW RAIL (.coverflow) ====================
            Flickable {
                id: cfFlick
                Layout.fillWidth: true
                Layout.preferredHeight: 236
                contentWidth: cfRow.implicitWidth + 24
                contentHeight: height
                flickableDirection: Flickable.HorizontalFlick
                clip: true

                Behavior on contentX { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }

                Row {
                    id: cfRow
                    anchors.bottom: parent.bottom
                    anchors.bottomMargin: 8
                    x: 8
                    spacing: 15

                    Repeater {
                        model: vortex.games
                        delegate: Item {
                            required property var modelData
                            required property int index
                            readonly property bool isSelected: index === consoleRoot.selectedIndex
                            readonly property bool hasCapsule: Boolean(modelData && modelData.capsule_uri && modelData.capsule_uri.length > 0)
                            readonly property real tiltAngle: isSelected ? 0.0 : (index < consoleRoot.selectedIndex ? 16.0 : -16.0)

                            width: isSelected ? 148 : 126
                            height: isSelected ? 212 : 184
                            anchors.bottom: parent.bottom
                            z: isSelected ? 10 : (cfM.containsMouse ? 5 : 1)
                            opacity: isSelected ? 1.0 : (cfM.containsMouse ? 0.98 : 0.84)
                            scale: isSelected ? 1.02 : (cfM.containsMouse ? 0.98 : 0.93)

                            Behavior on width { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
                            Behavior on height { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
                            Behavior on scale { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
                            Behavior on opacity { NumberAnimation { duration: 180 } }

                            transform: [
                                Translate {
                                    y: isSelected ? -6 : 0
                                    Behavior on y { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }
                                },
                                Rotation {
                                    origin.x: width / 2
                                    origin.y: height / 2
                                    axis { x: 0; y: 1; z: 0 }
                                    angle: tiltAngle
                                    Behavior on angle { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
                                }
                            ]

                            // Outer Cobalt Halo on Active Selection
                            Rectangle {
                                visible: isSelected
                                anchors.fill: parent
                                anchors.margins: -3
                                radius: 17
                                color: "transparent"
                                border.width: 3
                                border.color: "#665E8BFF"
                            }

                            // Portrait Capsule Card
                            Rectangle {
                                anchors.fill: parent
                                radius: 14
                                color: "#11141E"
                                border.width: 2
                                border.color: isSelected ? "#FFFFFF" : (cfM.containsMouse ? "#7AFFFFFF" : "#22FFFFFF")
                                clip: true

                                Image {
                                    visible: hasCapsule
                                    anchors.fill: parent
                                    source: hasCapsule ? modelData.capsule_uri : ""
                                    fillMode: Image.PreserveAspectCrop
                                    smooth: true
                                    mipmap: true
                                    asynchronous: true
                                }

                                // Styled Platform Icon Fallback for Custom Drop-In .exe/.apk without Cover Art
                                Rectangle {
                                    visible: !hasCapsule
                                    anchors.fill: parent
                                    gradient: Gradient {
                                        GradientStop { position: 0.0; color: "#1E2438" }
                                        GradientStop { position: 1.0; color: "#0B0E17" }
                                    }
                                    Image {
                                        anchors.centerIn: parent
                                        anchors.verticalCenterOffset: -14
                                        width: 54; height: 54
                                        source: vortex.appIconUri(modelData.platform === "android" ? "android" : (modelData.platform === "windows" ? "steam" : "games"))
                                        fillMode: Image.PreserveAspectFit
                                    }
                                }

                                // Top-Left Platform Tag Pill (.cap-tag)
                                Rectangle {
                                    anchors.top: parent.top
                                    anchors.left: parent.left
                                    anchors.margins: 8
                                    height: 20
                                    implicitWidth: capTagT.implicitWidth + 14
                                    radius: 6
                                    color: "#C8080A10"
                                    border.width: 1
                                    border.color: "#26FFFFFF"
                                    Text {
                                        id: capTagT
                                        anchors.centerIn: parent
                                        text: modelData && modelData.platform_label ? String(modelData.platform_label).toUpperCase() : "GAME"
                                        color: "#F5F6FA"
                                        font.pixelSize: 10
                                        font.weight: Font.Bold
                                        font.letterSpacing: 0.6
                                    }
                                }

                                // Bottom Title Gradient on Fallback / Hover
                                Rectangle {
                                    visible: !hasCapsule || cfM.containsMouse
                                    anchors.left: parent.left
                                    anchors.right: parent.right
                                    anchors.bottom: parent.bottom
                                    height: 48
                                    gradient: Gradient {
                                        GradientStop { position: 0.0; color: "#00000000" }
                                        GradientStop { position: 1.0; color: "#EB04050A" }
                                    }
                                    Text {
                                        anchors.left: parent.left
                                        anchors.right: parent.right
                                        anchors.bottom: parent.bottom
                                        anchors.margins: 8
                                        text: modelData ? modelData.title : ""
                                        color: "#F5F6FA"
                                        font.pixelSize: 11
                                        font.weight: Font.Bold
                                        elide: Text.ElideRight
                                    }
                                }

                                MouseArea {
                                    id: cfM
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: consoleRoot.selectByIndex(index)
                                    onDoubleClicked: {
                                        consoleRoot.selectByIndex(index)
                                        consoleRoot.launchingPulse = true
                                        launchPulseTimer.restart()
                                        vortex.launchGameById(modelData.id)
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
