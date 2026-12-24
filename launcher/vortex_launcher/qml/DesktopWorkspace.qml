import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts

// VortexOS 2.0 ("Aether Tactile") Normal Mode Desktop
// - Floating 3-Pill Top HUD + Center Morphing Vortex Dynamic Hardware Island
// - Bespoke Industrial Window Chrome (zero macOS traffic lights; snap left/center/right controls)
// - Live ~/Desktop Folder & File Icon Grid synced with real ~/Desktop entries
// - Universal Vortex Spotlight Command Palette (Ctrl+K)
// - "The Spine" Split-Zone Titanium Bottom Capsule (Command Orb | Papirus Apps | Gaming Pod)
Item {
    id: desk
    property color accentColor: "#5E8BFF"
    signal enterGamingMode()
    signal enterEnergySave()
    signal openHud()
    signal requestLock()
    signal requestSwitchOs()

    property string activeAppName: "System Settings"
    property string openAppId: "settings"
    property string activeAppIcon: "settings"
    property bool windowVisible: true
    property string windowSnap: "float" // float | max | left | right
    property bool islandExpanded: false
    property bool spotlightOpen: false
    property string spotlightQuery: ""
    property string clockText: Qt.formatTime(new Date(), vortex.clock24h ? "HH:mm" : "h:mm AP")

    FileDialog {
        id: dropinDialog
        title: "Drop & Run Any .exe, .msi, .AppImage, or .apk"
        nameFilters: ["All Runnable Files (*.exe *.msi *.AppImage *.apk *.xapk)", "All Files (*)"]
        onAccepted: vortex.runDropinFile(selectedFile)
    }

    function openApp(id, name, iconName) {
        if (id === "gaming") {
            desk.enterGamingMode()
            return
        }
        desk.openAppId = id
        desk.activeAppName = name
        desk.activeAppIcon = iconName
        desk.windowVisible = true
        desk.islandExpanded = false
        desk.spotlightOpen = false
    }

    function filteredSpotlightItems() {
        var q = desk.spotlightQuery.trim().toLowerCase()
        var out = []
        var apps = [
            { kind: "APP", id: "files", title: "Files & Home", sub: "/home/gamer/Games", icon: vortex.appIconUri("files"), action: "app", appIcon: "files" },
            { kind: "APP", id: "settings", title: "System Settings", sub: "GPU, Wallpapers, Power, Dual-Boot", icon: vortex.appIconUri("settings"), action: "app", appIcon: "settings" },
            { kind: "APP", id: "terminal", title: "Konsole Terminal", sub: "vortex-gpu-probe · vortex-mode", icon: vortex.appIconUri("terminal"), action: "app", appIcon: "terminal" },
            { kind: "APP", id: "android", title: "Waydroid Android 14", sub: "GAPPS · libhoudini · xtmapper", icon: vortex.appIconUri("android"), action: "app", appIcon: "android" },
            { kind: "AI", id: "cmd_axis", title: "Summon Axis AI Companion", sub: "Running in Desktop background — click or say 'Axis'", icon: vortex.uiIconUri("sparkles"), action: "axis", appIcon: "" },
            { kind: "CMD", id: "cmd_gaming", title: "Switch to Gaming Mode", sub: "Gamescope HDR · scx_lavd performance", icon: vortex.appIconUri("steam"), action: "gaming", appIcon: "steam" },
            { kind: "CMD", id: "cmd_energy", title: "Activate Energy Save Mode", sub: "Freeze Waydroid · 60Hz · Eco Horizon", icon: vortex.appIconUri("monitor"), action: "energy", appIcon: "monitor" },
            { kind: "CMD", id: "cmd_wp", title: "Next 4K KDE Wallpaper", sub: "Cycle official Plasma 6 backdrop", icon: vortex.uiIconUri("image"), action: "wallpaper", appIcon: "" },
            vortex.hasOtherOs
                ? { kind: "CMD", id: "cmd_switchos", title: "Switch OS", sub: "Reboot into Windows, Linux, macOS, or UEFI Menu", icon: vortex.uiIconUri("layers"), action: "switchos", appIcon: "" }
                : { kind: "CMD", id: "cmd_uefi", title: "UEFI Firmware Setup", sub: "Single-boot PC · Reboot into motherboard BIOS/UEFI", icon: vortex.uiIconUri("power"), action: "uefi", appIcon: "" },
            { kind: "CMD", id: "cmd_lock", title: "Lock VortexOS Session", sub: "Return to Editorial Lock Screen", icon: vortex.uiIconUri("lock"), action: "lock", appIcon: "" }
        ]
        var games = vortex.games || []
        for (var i = 0; i < games.length; i++) {
            var g = games[i]
            if (!q || g.title.toLowerCase().indexOf(q) >= 0 || g.platform_label.toLowerCase().indexOf(q) >= 0) {
                out.push({
                    kind: g.platform_label.toUpperCase(),
                    id: g.id,
                    title: g.title,
                    sub: g.runtime_badge,
                    icon: g.capsule_uri || vortex.appIconUri("games"),
                    action: "game",
                    appIcon: "games"
                })
            }
        }
        for (var j = 0; j < apps.length; j++) {
            var a = apps[j]
            if (!q || a.title.toLowerCase().indexOf(q) >= 0 || a.sub.toLowerCase().indexOf(q) >= 0) {
                out.push(a)
            }
        }
        return out.slice(0, 7)
    }

    function executeSpotlightItem(item) {
        if (!item) return
        desk.spotlightOpen = false
        desk.spotlightQuery = ""
        if (item.action === "game") vortex.launchGameById(item.id)
        else if (item.action === "app") desk.openApp(item.id, item.title, item.appIcon)
        else if (item.action === "axis") vortex.summonAxis()
        else if (item.action === "gaming") desk.enterGamingMode()
        else if (item.action === "energy") desk.enterEnergySave()
        else if (item.action === "wallpaper") vortex.cycleWallpaper()
        else if (item.action === "switchos") desk.requestSwitchOs()
        else if (item.action === "uefi") vortex.switchOs("firmware", "UEFI Firmware Setup")
        else if (item.action === "lock") desk.requestLock()
    }

    Timer {
        interval: 1000
        running: true
        repeat: true
        onTriggered: desk.clockText = Qt.formatTime(new Date(), vortex.clock24h ? "HH:mm" : "h:mm AP")
    }

    Shortcut {
        sequence: "Ctrl+K"
        enabled: desk.visible
        onActivated: {
            desk.islandExpanded = false
            desk.spotlightOpen = !desk.spotlightOpen
            if (desk.spotlightOpen) {
                desk.spotlightQuery = ""
                spotInput.forceActiveFocus()
            }
        }
    }

    // Real 4K KDE Plasma Wallpaper
    Image {
        anchors.fill: parent
        source: vortex.wallpaperUri
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }

    // Subtle edge vignette for pill legibility
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#42030407" }
            GradientStop { position: 0.16; color: "#00030407" }
            GradientStop { position: 0.84; color: "#00030407" }
            GradientStop { position: 1.0; color: "#52030407" }
        }
    }

    // Backdrop click closes popovers
    MouseArea {
        anchors.fill: parent
        onClicked: {
            desk.islandExpanded = false
            desk.spotlightOpen = false
        }
    }

    // ==================== FLOATING 3-PILL TOP HUD ====================
    // 1. Left Breadcrumb Pill
    Rectangle {
        id: leftHudPill
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.topMargin: 12
        anchors.leftMargin: 16
        height: 36
        implicitWidth: leftPillRow.implicitWidth + 22
        radius: 18
        z: 100
        color: "#CC13151B"
        border.width: 1
        border.color: "#24FFFFFF"

        RowLayout {
            id: leftPillRow
            anchors.centerIn: parent
            spacing: 10

            VortexLogo {
                width: 15
                height: 15
                accentColor: "#5E8BFF"
                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: { desk.spotlightOpen = !desk.spotlightOpen; if (desk.spotlightOpen) spotInput.forceActiveFocus() }
                }
            }

            Text {
                text: desk.windowVisible ? desk.activeAppName : "VortexOS Desk"
                color: "#F5F6FA"
                font.pixelSize: 12
                font.weight: Font.Bold
            }

            Rectangle { width: 1; height: 14; color: "#22FFFFFF" }

            Repeater {
                model: [
                    { lbl: "Files", id: "files", name: "Files", icon: "files" },
                    { lbl: "Settings", id: "settings", name: "System Settings", icon: "settings" },
                    { lbl: "Wallpaper", id: "wp", name: "", icon: "" }
                ]
                delegate: Text {
                    required property var modelData
                    text: modelData.lbl
                    color: lHov.containsMouse ? "#FFFFFF" : "#A7B0C6"
                    font.pixelSize: 11.5
                    font.weight: Font.Medium
                    MouseArea {
                        id: lHov
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: {
                            if (modelData.id === "wp") vortex.cycleWallpaper()
                            else desk.openApp(modelData.id, modelData.name, modelData.icon)
                        }
                    }
                }
            }
        }
    }

    // 2. Center Morphing VORTEX DYNAMIC HARDWARE ISLAND
    Rectangle {
        id: dynamicIsland
        anchors.top: parent.top
        anchors.topMargin: 12
        anchors.horizontalCenter: parent.horizontalCenter
        width: desk.islandExpanded ? 488 : 246
        height: desk.islandExpanded ? 256 : 36
        radius: desk.islandExpanded ? 24 : 18
        z: 120
        color: desk.islandExpanded ? "#F012141B" : "#CC13151B"
        border.width: 1
        border.color: desk.islandExpanded ? "#385E8BFF" : "#26FFFFFF"
        clip: true

        Behavior on width { NumberAnimation { duration: 280; easing.type: Easing.OutBack; easing.overshoot: 0.7 } }
        Behavior on height { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
        Behavior on radius { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } }

        // Collapsed Pill State
        RowLayout {
            visible: !desk.islandExpanded
            anchors.fill: parent
            anchors.leftMargin: 14
            anchors.rightMargin: 14
            spacing: 10

            Rectangle { width: 7; height: 7; radius: 3.5; color: "#2DD4A0" }
            Text { text: desk.clockText; color: "#F5F6FA"; font.pixelSize: 12.5; font.weight: Font.Bold }
            Rectangle { width: 1; height: 12; color: "#24FFFFFF" }
            Text { text: vortex.gpuTemp + " · " + vortex.packagePower; color: "#A7B0C6"; font.pixelSize: 11; Layout.fillWidth: true; elide: Text.ElideRight }
            Text { text: "▾"; color: "#8FA8FF"; font.pixelSize: 11 }
        }

        MouseArea {
            visible: !desk.islandExpanded
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: { desk.spotlightOpen = false; desk.islandExpanded = true }
        }

        // Expanded Spatial Hardware & Mode Switcher Card
        ColumnLayout {
            visible: desk.islandExpanded
            anchors.fill: parent
            anchors.margins: 16
            spacing: 12

            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                Rectangle { width: 8; height: 8; radius: 4; color: "#5E8BFF" }
                Text { text: vortex.gpuSummary; color: "#F5F6FA"; font.pixelSize: 12.5; font.weight: Font.Bold; Layout.fillWidth: true; elide: Text.ElideRight }
                Text { text: desk.clockText; color: "#9AA2B8"; font.pixelSize: 12; font.weight: Font.DemiBold }
                Rectangle {
                    width: 24; height: 24; radius: 12; color: "#1AFFFFFF"
                    Text { anchors.centerIn: parent; text: "×"; color: "#E8ECF4"; font.pixelSize: 13 }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: desk.islandExpanded = false }
                }
            }

            // Live Telemetry Strip
            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                Repeater {
                    model: [
                        { k: "POWER", v: vortex.packagePower },
                        { k: "TEMP", v: vortex.gpuTemp },
                        { k: "GPU CLK", v: vortex.gpuClock },
                        { k: "RAM", v: vortex.ramSummary }
                    ]
                    delegate: Rectangle {
                        required property var modelData
                        Layout.fillWidth: true
                        height: 48
                        radius: 12
                        color: "#0CFFFFFF"
                        border.width: 1
                        border.color: "#16FFFFFF"
                        ColumnLayout {
                            anchors.centerIn: parent
                            spacing: 2
                            Text { Layout.alignment: Qt.AlignHCenter; text: modelData.k; color: "#7E88A2"; font.pixelSize: 9; font.weight: Font.Bold; font.letterSpacing: 0.8 }
                            Text { Layout.alignment: Qt.AlignHCenter; text: modelData.v; color: "#F5F6FA"; font.pixelSize: 11.5; font.weight: Font.Bold }
                        }
                    }
                }
            }

            // Instant Audio Output & Bluetooth Quick-Switch Row
            RowLayout {
                Layout.fillWidth: true
                spacing: 6
                Repeater {
                    model: vortex.audioSinks
                    delegate: Rectangle {
                        required property var modelData
                        Layout.fillWidth: true; height: 30; radius: 10
                        color: modelData.is_default ? "#2E5E8BFF" : "#0DFFFFFF"
                        border.width: 1; border.color: modelData.is_default ? "#665E8BFF" : "#18FFFFFF"
                        Text {
                            anchors.centerIn: parent; width: parent.width - 10; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
                            text: modelData.name.split(" (")[0]
                            color: modelData.is_default ? "#F5F6FA" : "#9AA2B8"; font.pixelSize: 10.5; font.weight: modelData.is_default ? Font.Bold : Font.Normal
                        }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: vortex.selectAudioSink(modelData.id) }
                    }
                }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 6
                Repeater {
                    model: vortex.bluetoothDevices
                    delegate: Rectangle {
                        required property var modelData
                        Layout.fillWidth: true; height: 26; radius: 9
                        color: modelData.connected ? "#202DD4A0" : "#0CFFFFFF"
                        border.width: 1; border.color: modelData.connected ? "#552DD4A0" : "#16FFFFFF"
                        Text {
                            anchors.centerIn: parent; width: parent.width - 8; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
                            text: "BT · " + modelData.name.split(" ")[0] + (modelData.connected ? " ✓" : "")
                            color: modelData.connected ? "#6EE7B7" : "#8E98B4"; font.pixelSize: 10; font.weight: Font.Medium
                        }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: vortex.toggleBluetoothDevice(modelData.mac) }
                    }
                }
            }

            // 3 Live System Mode Cartridges + Quick HUD
            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                Rectangle {
                    Layout.fillWidth: true; height: 38; radius: 12; color: "#268B7CFF"; border.width: 1; border.color: "#558B7CFF"
                    Text { anchors.centerIn: parent; text: "Gaming Mode"; color: "#F5F6FA"; font.pixelSize: 12; font.weight: Font.Bold }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { desk.islandExpanded = false; desk.enterGamingMode() } }
                }
                Rectangle {
                    Layout.fillWidth: true; height: 38; radius: 12; color: "#5E8BFF"
                    Text { anchors.centerIn: parent; text: "Desktop"; color: "#06080E"; font.pixelSize: 12; font.weight: Font.Bold }
                }
                Rectangle {
                    Layout.fillWidth: true; height: 38; radius: 12; color: "#1E2DD4A0"; border.width: 1; border.color: "#442DD4A0"
                    Text { anchors.centerIn: parent; text: "Energy Save"; color: "#6EE7B7"; font.pixelSize: 12; font.weight: Font.Bold }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { desk.islandExpanded = false; desk.enterEnergySave() } }
                }
                Rectangle {
                    width: 44; height: 38; radius: 12; color: "#16FFFFFF"; border.width: 1; border.color: "#22FFFFFF"
                    Text { anchors.centerIn: parent; text: "HUD"; color: "#D4DAE8"; font.pixelSize: 10.5; font.weight: Font.Bold }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { desk.islandExpanded = false; desk.openHud() } }
                }
            }
        }
    }

    // 3. Right Tactile Tray Pill
    Rectangle {
        id: rightHudPill
        anchors.top: parent.top
        anchors.right: parent.right
        anchors.topMargin: 12
        anchors.rightMargin: 16
        height: 36
        implicitWidth: rightPillRow.implicitWidth + 22
        radius: 18
        z: 100
        color: "#CC13151B"
        border.width: 1
        border.color: "#24FFFFFF"

        RowLayout {
            id: rightPillRow
            anchors.centerIn: parent
            spacing: 10

            // Subtle Desktop-Only Axis Background Indicator / Summon Pill
            Rectangle {
                readonly property bool axisOn: Boolean(vortex.axisState && vortex.axisState.summoned)
                height: 22; implicitWidth: axisPillRow.implicitWidth + 14; radius: 11
                color: axisOn ? "#3D5E8BFF" : "#16FFFFFF"
                border.width: 1
                border.color: axisOn ? "#885E8BFF" : "#1EFFFFFF"
                RowLayout {
                    id: axisPillRow
                    anchors.centerIn: parent
                    spacing: 5
                    Rectangle { width: 6; height: 6; radius: 3; color: parent.parent.axisOn ? "#5E8BFF" : "#2DD4A0" }
                    Text { text: "AXIS"; color: parent.parent.axisOn ? "#F5F6FA" : "#B8C0D6"; font.family: "monospace"; font.pixelSize: 10; font.weight: Font.Bold }
                }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: vortex.toggleAxisSummon() }
            }

            Rectangle {
                height: 22; implicitWidth: searchBadge.implicitWidth + 14; radius: 11
                color: "#16FFFFFF"
                Text { id: searchBadge; anchors.centerIn: parent; text: "Ctrl+K"; color: "#B8C0D6"; font.pixelSize: 10.5; font.weight: Font.DemiBold }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { desk.spotlightOpen = !desk.spotlightOpen; if (desk.spotlightOpen) spotInput.forceActiveFocus() } }
            }

            Image { width: 13; height: 13; source: vortex.uiIconUri("wifi"); opacity: 0.9 }
            Image { width: 13; height: 13; source: vortex.uiIconUri("volume-2"); opacity: 0.9 }
            Text { text: vortex.powerLabel; color: "#E8ECF4"; font.pixelSize: 11.5; font.weight: Font.Medium }

            Rectangle {
                width: 24; height: 24; radius: 12; color: lockHov.containsMouse ? "#28FFFFFF" : "#12FFFFFF"
                Image { anchors.centerIn: parent; width: 12; height: 12; source: vortex.uiIconUri("lock") }
                MouseArea { id: lockHov; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: desk.requestLock() }
            }
        }
    }

    // ==================== FLOATING DESK STAGE ====================
    Item {
        id: stage
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.topMargin: 60

        property string selectedDesktopPath: ""

        MouseArea {
            anchors.fill: parent
            z: 1
            onClicked: {
                stage.selectedDesktopPath = ""
                desk.islandExpanded = false
            }
        }

        Timer {
            interval: 3000
            running: desk.visible
            repeat: true
            onTriggered: vortex.refreshDesktopItems()
        }

        // Live ~/Desktop Folder & File Icon Grid (auto-refreshes when Konsole/Files mutates ~/Desktop)
        Flow {
            id: desktopIconGrid
            anchors.left: parent.left
            anchors.top: parent.top
            anchors.bottom: parent.bottom
            anchors.right: parent.right
            anchors.leftMargin: 18
            anchors.topMargin: 8
            anchors.bottomMargin: 92
            anchors.rightMargin: 120
            flow: Flow.TopToBottom
            spacing: 8
            z: 8
            opacity: vortex.shellDensity === "zen" ? 0.28 : 1.0
            Behavior on opacity { NumberAnimation { duration: 200 } }

            Repeater {
                model: vortex.desktopItems
                delegate: Rectangle {
                    required property var modelData
                    readonly property bool isSel: stage.selectedDesktopPath === modelData.path
                    width: 98
                    height: 86
                    radius: 13
                    color: isSel ? "#3D5E8BFF" : (diMouse.containsMouse ? "#1EFFFFFF" : "transparent")
                    border.width: 1
                    border.color: isSel ? "#9E5E8BFF" : (diMouse.containsMouse ? "#2EFFFFFF" : "transparent")

                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 6
                        spacing: 4

                        Image {
                            Layout.alignment: Qt.AlignHCenter
                            width: 42
                            height: 42
                            source: vortex.appIconUri(modelData.icon || "files")
                            fillMode: Image.PreserveAspectFit
                            asynchronous: true
                        }

                        Text {
                            Layout.fillWidth: true
                            Layout.alignment: Qt.AlignHCenter
                            horizontalAlignment: Text.AlignHCenter
                            text: modelData.name || ""
                            color: "#F5F6FA"
                            font.pixelSize: 11
                            font.weight: Font.Medium
                            elide: Text.ElideRight
                            maximumLineCount: 2
                            wrapMode: Text.WrapAnywhere
                        }
                    }

                    MouseArea {
                        id: diMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: stage.selectedDesktopPath = modelData.path
                        onDoubleClicked: {
                            var handled = vortex.openDesktopItem(modelData.path, modelData.kind)
                            if (!handled && modelData.kind === "dir") {
                                desk.openApp("files", "Files", "files")
                            }
                        }
                    }
                }
            }
        }

        // ==================== BESPOKE INDUSTRIAL WINDOW CHROME ====================
        Rectangle {
            id: appWindow
            visible: desk.windowVisible
            x: desk.windowSnap === "max" ? 12 : (desk.windowSnap === "left" ? 12 : (desk.windowSnap === "right" ? stage.width * 0.5 + 4 : Math.max(128, (stage.width - width) / 2)))
            y: desk.windowSnap === "float" ? 16 : 8
            width: desk.windowSnap === "max" ? (stage.width - 24) : ((desk.windowSnap === "left" || desk.windowSnap === "right") ? (stage.width * 0.5 - 16) : Math.min(860, stage.width - 156))
            height: desk.windowSnap === "float" ? Math.min(540, stage.height - 108) : (stage.height - 96)
            radius: desk.windowSnap === "max" ? 14 : 18
            color: "#E813151B"
            border.width: 1
            border.color: "#2CFFFFFF"
            clip: true
            z: 30

            Behavior on width { NumberAnimation { duration: 200; easing.type: Easing.OutCubic } }
            Behavior on height { NumberAnimation { duration: 200; easing.type: Easing.OutCubic } }

            ColumnLayout {
                anchors.fill: parent
                spacing: 0

                // Bespoke Industrial Titlebar (NO macOS traffic lights!)
                Rectangle {
                    Layout.fillWidth: true
                    height: 44
                    color: "#0CFFFFFF"

                    MouseArea {
                        anchors.fill: parent
                        property real sx: 0
                        property real sy: 0
                        onPressed: function(m) { sx = m.x; sy = m.y }
                        onPositionChanged: function(m) {
                            if (desk.windowSnap === "float" && pressed) {
                                appWindow.x = Math.max(8, Math.min(stage.width - 120, appWindow.x + m.x - sx))
                                appWindow.y = Math.max(4, Math.min(stage.height - 90, appWindow.y + m.y - sy))
                            }
                        }
                        onDoubleClicked: desk.windowSnap = (desk.windowSnap === "max" ? "float" : "max")
                    }

                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 14
                        anchors.rightMargin: 12
                        spacing: 10

                        Image {
                            width: 18; height: 18
                            source: vortex.appIconUri(desk.activeAppIcon)
                            asynchronous: true
                        }
                        Text {
                            text: desk.activeAppName
                            color: "#F5F6FA"
                            font.pixelSize: 13
                            font.weight: Font.Bold
                        }
                        Rectangle {
                            height: 20; implicitWidth: pathLbl.implicitWidth + 14; radius: 6
                            color: "#12FFFFFF"
                            Text {
                                id: pathLbl
                                anchors.centerIn: parent
                                text: desk.openAppId === "settings" ? "vortex://system" : (desk.openAppId === "files" ? "/home/gamer/Games" : (desk.openAppId === "terminal" ? "bash · 7.1.8-ogc" : "waydroid://android14"))
                                color: "#9AA2B8"
                                font.family: "monospace"
                                font.pixelSize: 10.5
                            }
                        }

                        Item { Layout.fillWidth: true }

                        // Industrial Snap & Window Controls (Left 50% | Max | Right 50% | Min | Close)
                        Repeater {
                            model: [
                                { id: "left", sym: "◧" },
                                { id: "max", sym: "□" },
                                { id: "right", sym: "◨" },
                                { id: "min", sym: "—" },
                                { id: "close", sym: "×" }
                            ]
                            delegate: Rectangle {
                                required property var modelData
                                width: 28; height: 26; radius: 7
                                color: wcM.containsMouse ? (modelData.id === "close" ? "#D9EF4444" : "#22FFFFFF") : (desk.windowSnap === modelData.id ? "#335E8BFF" : "transparent")
                                Text {
                                    anchors.centerIn: parent
                                    text: modelData.sym
                                    color: wcM.containsMouse && modelData.id === "close" ? "#FFFFFF" : "#D4DAE8"
                                    font.pixelSize: 12
                                    font.weight: Font.DemiBold
                                }
                                MouseArea {
                                    id: wcM
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: {
                                        if (modelData.id === "close" || modelData.id === "min") desk.windowVisible = false
                                        else desk.windowSnap = (desk.windowSnap === modelData.id ? "float" : modelData.id)
                                    }
                                }
                            }
                        }
                    }

                    Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 1; color: "#18FFFFFF" }
                }

                // Embedded App Content Area
                Item {
                    Layout.fillWidth: true
                    Layout.fillHeight: true

                    SettingsApp {
                        visible: desk.openAppId === "settings"
                        anchors.fill: parent
                        accentColor: desk.accentColor
                        onRequestMode: function(m) {
                            if (m === "gaming") desk.enterGamingMode()
                            else if (m === "energysave") desk.enterEnergySave()
                        }
                        onRequestSwitchOs: desk.requestSwitchOs()
                    }

                    ColumnLayout {
                        visible: desk.openAppId === "files" || desk.openAppId === "games"
                        anchors.fill: parent
                        anchors.margins: 18
                        spacing: 10
                        RowLayout {
                            Layout.fillWidth: true
                            Text {
                                text: desk.openAppId === "files" ? "Drop-In Drive · ~/Games & ~/Apps (Auto-Runs .exe, .AppImage, .apk)" : "Vortex 3-Platform Library"
                                color: "#9AA2B8"; font.pixelSize: 12; font.weight: Font.DemiBold; Layout.fillWidth: true; elide: Text.ElideRight
                            }
                            Rectangle {
                                height: 30; implicitWidth: dropLbl.implicitWidth + 22; radius: 9; color: "#5E8BFF"
                                Text { id: dropLbl; anchors.centerIn: parent; text: "+ Drop & Run File"; color: "#06080E"; font.pixelSize: 11.5; font.weight: Font.Bold }
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: dropinDialog.open() }
                            }
                        }
                        Repeater {
                            model: (vortex.games || []).slice(0, 6)
                            delegate: Rectangle {
                                required property var modelData
                                Layout.fillWidth: true
                                height: 50
                                radius: 12
                                color: "#0DFFFFFF"
                                border.width: 1
                                border.color: "#18FFFFFF"
                                RowLayout {
                                    anchors.fill: parent
                                    anchors.leftMargin: 12
                                    anchors.rightMargin: 10
                                    spacing: 12
                                    Rectangle {
                                        width: 28; height: 34; radius: 5; clip: true; color: "#1B1F2C"
                                        Image { anchors.fill: parent; source: modelData.capsule_uri || ""; fillMode: Image.PreserveAspectCrop; asynchronous: true }
                                    }
                                    Text { text: modelData.title; color: "#F5F6FA"; font.pixelSize: 13; font.weight: Font.Bold; Layout.preferredWidth: 210; elide: Text.ElideRight }
                                    Text { text: modelData.runtime_badge; color: "#9AA2B8"; font.pixelSize: 11.5; Layout.fillWidth: true; elide: Text.ElideRight }
                                    Rectangle {
                                        height: 30; implicitWidth: 78; radius: 9; color: "#F5F6FA"
                                        Text { anchors.centerIn: parent; text: "Launch"; color: "#07090F"; font.pixelSize: 11.5; font.weight: Font.Bold }
                                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: vortex.launchGameById(modelData.id) }
                                    }
                                }
                            }
                        }
                        Item { Layout.fillHeight: true }
                    }

                    Rectangle {
                        visible: desk.openAppId === "terminal"
                        anchors.fill: parent
                        anchors.margins: 14
                        radius: 12
                        color: "#E6080A0F"
                        border.width: 1
                        border.color: "#1CFFFFFF"
                        Text {
                            anchors.fill: parent
                            anchors.margins: 16
                            color: "#D5DCEB"
                            font.family: "monospace"
                            font.pixelSize: 12
                            wrapMode: Text.WordWrap
                            text: "gamer@vortexos:~$ vortex-gpu-probe\n[VortexOS GPU] " + vortex.gpuSummary + "\n[VortexOS GPU] " + vortex.waydroidGpuBadge + "\n\ngamer@vortexos:~$ vortex-mode status\nMode: normal  |  VortexOS 2.0 Aether Tactile (Plasma 6 Wayland)\nKernel: 7.1.8-ogc (ntsync=active, binder_linux=active, sched_ext=scx_lavd)\nRAM: " + vortex.ramSummary + "  |  Power: " + vortex.packagePower
                        }
                    }

                    ColumnLayout {
                        visible: desk.openAppId === "android"
                        anchors.fill: parent
                        anchors.margins: 22
                        spacing: 12
                        Text { text: "Waydroid Android 14 Subsystem (GAPPS)"; color: "#F5F6FA"; font.pixelSize: 17; font.weight: Font.Bold }
                        Text { text: vortex.waydroidGpuBadge + " · libhoudini ARM64 translation · xtmapper keymapper"; color: "#9AA2B8"; font.pixelSize: 12.5 }
                        RowLayout {
                            spacing: 10
                            Rectangle {
                                height: 38; implicitWidth: 164; radius: 11; color: "#2DD4A0"
                                Text { anchors.centerIn: parent; text: vortex.waydroidRunning ? "Freeze Container (0 W)" : "Start Container"; color: "#05070F"; font.pixelSize: 12; font.weight: Font.Bold }
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: vortex.toggleWaydroid() }
                            }
                            Rectangle {
                                height: 38; implicitWidth: 190; radius: 11; color: "#14FFFFFF"; border.width: 1; border.color: "#28FFFFFF"
                                Text { anchors.centerIn: parent; text: "Run GAPPS / ARM Wizard"; color: "#F5F6FA"; font.pixelSize: 12; font.weight: Font.Medium }
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: vortex.runAndroidSetup() }
                            }
                        }
                        Item { Layout.fillHeight: true }
                    }
                }
            }
        }

        // ==================== UNIVERSAL VORTEX SPOTLIGHT (Ctrl+K) ====================
        Rectangle {
            visible: desk.spotlightOpen
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: 54
            width: Math.min(560, parent.width - 40)
            implicitHeight: spotCol.implicitHeight + 24
            radius: 20
            z: 200
            color: "#F211131B"
            border.width: 1
            border.color: "#445E8BFF"

            ColumnLayout {
                id: spotCol
                anchors.fill: parent
                anchors.margins: 14
                spacing: 10

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    Image { width: 16; height: 16; source: vortex.uiIconUri("search"); opacity: 0.85 }
                    TextField {
                        id: spotInput
                        Layout.fillWidth: true
                        text: desk.spotlightQuery
                        onTextChanged: desk.spotlightQuery = text
                        placeholderText: "Search games, apps, or OS commands..."
                        placeholderTextColor: "#7E88A2"
                        color: "#F5F6FA"
                        font.pixelSize: 14
                        background: null
                        Keys.onEscapePressed: desk.spotlightOpen = false
                        Keys.onReturnPressed: {
                            var list = desk.filteredSpotlightItems()
                            if (list.length > 0) desk.executeSpotlightItem(list[0])
                        }
                    }
                    Text { text: "ESC"; color: "#7E88A2"; font.pixelSize: 10; font.weight: Font.Bold }
                }

                Rectangle { Layout.fillWidth: true; height: 1; color: "#18FFFFFF" }

                Repeater {
                    model: desk.filteredSpotlightItems()
                    delegate: Rectangle {
                        required property var modelData
                        Layout.fillWidth: true
                        height: 44
                        radius: 10
                        color: spM.containsMouse ? "#245E8BFF" : "transparent"
                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 10
                            anchors.rightMargin: 10
                            spacing: 10
                            Image { width: 24; height: 24; source: modelData.icon; fillMode: Image.PreserveAspectFit; asynchronous: true }
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 1
                                Text { text: modelData.title; color: "#F5F6FA"; font.pixelSize: 12.5; font.weight: Font.DemiBold; elide: Text.ElideRight; Layout.fillWidth: true }
                                Text { text: modelData.sub; color: "#8E98B4"; font.pixelSize: 10.5; elide: Text.ElideRight; Layout.fillWidth: true }
                            }
                            Rectangle {
                                height: 20; implicitWidth: kLbl.implicitWidth + 12; radius: 6; color: "#18FFFFFF"
                                Text { id: kLbl; anchors.centerIn: parent; text: modelData.kind; color: "#B8C0D6"; font.pixelSize: 9.5; font.weight: Font.Bold }
                            }
                        }
                        MouseArea {
                            id: spM
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: desk.executeSpotlightItem(modelData)
                        }
                    }
                }
            }
        }

        // ==================== "THE SPINE" SPLIT-ZONE BOTTOM CAPSULE ====================
        Rectangle {
            id: spineDock
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 14
            anchors.horizontalCenter: parent.horizontalCenter
            height: 62
            implicitWidth: spineRow.implicitWidth + 24
            radius: 22
            z: 80
            color: "#CC12141C"
            border.width: 1
            border.color: "#2CFFFFFF"

            RowLayout {
                id: spineRow
                anchors.centerIn: parent
                spacing: 10

                // Zone 1: Command Orb (Spotlight Ctrl+K)
                Rectangle {
                    width: 42; height: 42; radius: 14
                    color: orbM.containsMouse ? "#385E8BFF" : "#1C5E8BFF"
                    border.width: 1; border.color: "#555E8BFF"
                    VortexLogo { anchors.centerIn: parent; width: 20; height: 20; accentColor: "#F5F6FA" }
                    MouseArea {
                        id: orbM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: { desk.spotlightOpen = !desk.spotlightOpen; if (desk.spotlightOpen) spotInput.forceActiveFocus() }
                    }
                }

                Rectangle { width: 1; height: 28; color: "#22FFFFFF" }

                // Zone 2: Papirus SVG App Icons with Spring Magnification
                Repeater {
                    model: [
                        { id: "files", name: "Files", icon: "files" },
                        { id: "games", name: "3-Platform Library", icon: "steam" },
                        { id: "android", name: "Waydroid Android", icon: "android" },
                        { id: "terminal", name: "Konsole", icon: "terminal" },
                        { id: "settings", name: "System Settings", icon: "settings" }
                    ]
                    delegate: Item {
                        required property var modelData
                        readonly property bool isOpen: desk.windowVisible && desk.openAppId === modelData.id
                        width: 46; height: 46

                        Image {
                            anchors.centerIn: parent
                            width: dM.containsMouse ? 48 : 40
                            height: dM.containsMouse ? 48 : 40
                            source: vortex.appIconUri(modelData.icon)
                            asynchronous: true
                            Behavior on width { NumberAnimation { duration: 150; easing.type: Easing.OutBack } }
                            Behavior on height { NumberAnimation { duration: 150; easing.type: Easing.OutBack } }
                        }

                        Rectangle {
                            visible: isOpen
                            anchors.bottom: parent.bottom
                            anchors.bottomMargin: -4
                            anchors.horizontalCenter: parent.horizontalCenter
                            width: 14; height: 3; radius: 1.5
                            color: "#5E8BFF"
                        }

                        MouseArea {
                            id: dM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: desk.openApp(modelData.id, modelData.name, modelData.icon)
                        }
                    }
                }

                Rectangle { width: 1; height: 28; color: "#22FFFFFF" }

                // Zone 3: Luminous Gaming Mode Pod
                Rectangle {
                    height: 40
                    implicitWidth: gmRow.implicitWidth + 24
                    radius: 14
                    color: gmM.containsMouse ? "#5E8BFF" : "#265E8BFF"
                    border.width: 1
                    border.color: "#775E8BFF"
                    RowLayout {
                        id: gmRow
                        anchors.centerIn: parent
                        spacing: 7
                        Image { width: 15; height: 15; source: vortex.uiIconUri("gamepad-2") }
                        Text {
                            text: "Gaming"
                            color: gmM.containsMouse ? "#06080E" : "#F5F6FA"
                            font.pixelSize: 12
                            font.weight: Font.Bold
                        }
                    }
                    MouseArea {
                        id: gmM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: desk.enterGamingMode()
                    }
                }
            }
        }
    }
}
