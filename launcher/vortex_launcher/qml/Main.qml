import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: root
    width: 1440
    height: 900
    minimumWidth: 1080
    minimumHeight: 700
    visible: true
    visibility: vortex.isFullscreen ? Window.FullScreen : Window.Windowed
    title: "VortexOS 2.0 — Aether Tactile Gaming & Desktop OS"
    color: "#030407"

    property bool quickMenuOpen: false
    property bool addModalOpen: false
    property bool switchOsOpen: false
    property int armedOsIndex: -1
    property bool handoffActive: false
    property string handoffTitle: ""
    property string handoffSub: ""
    property string pendingMode: ""

    property color accent: vortex.accentColor
    Behavior on accent { ColorAnimation { duration: 360 } }

    function triggerModeSwitch(targetMode) {
        if (targetMode === vortex.activeMode) return
        root.pendingMode = targetMode
        root.handoffTitle = targetMode === "gaming" ? "Entering Gaming Mode" : (targetMode === "energysave" ? "Activating Eco Horizon" : "Returning to Aether Desktop")
        root.handoffSub = targetMode === "gaming" ? "Handing DRM master to Gamescope · scx_lavd performance" : (targetMode === "energysave" ? "Freezing Waydroid (0 W) · Turbo Off · 60 Hz" : "KDE Plasma 6 Wayland · VortexOS 2.0 Aether Tactile")
        root.handoffActive = true
        handoffMidTimer.restart()
        handoffEndTimer.restart()
    }

    Timer {
        id: handoffMidTimer
        interval: 320
        onTriggered: vortex.switchMode(root.pendingMode, false)
    }
    Timer {
        id: handoffEndTimer
        interval: 760
        onTriggered: root.handoffActive = false
    }

    // Wire Linux evdev Gamepad signals (Xbox/DualSense/8BitDo D-pad, A, B, LB/RB, Guide)
    Connections {
        target: vortex
        function onGamepadAction(act) {
            if (act === "toggle_hud") root.quickMenuOpen = !root.quickMenuOpen
            else if (act === "back") {
                if (root.addModalOpen) root.addModalOpen = false
                else if (root.quickMenuOpen) root.quickMenuOpen = false
            } else if (act === "confirm" && vortex.activeMode === "gaming" && !root.quickMenuOpen && !root.addModalOpen) {
                vortex.launchSelected()
            } else if (act === "left" || act === "right" || act === "up" || act === "down") {
                if (vortex.activeMode === "gaming" && gameGrid.count > 0) {
                    var step = act === "left" ? -1 : (act === "right" ? 1 : (act === "up" ? -gameGrid.columns : gameGrid.columns))
                    var nextIdx = Math.max(0, Math.min(gameGrid.count - 1, gameGrid.currentIndex + step))
                    gameGrid.currentIndex = nextIdx
                }
            } else if (act === "prev_tab" || act === "next_tab") {
                var tabs = ["all", "windows", "linux", "android"]
                var cur = tabs.indexOf(vortex.platformFilter)
                var nxt = (cur + (act === "next_tab" ? 1 : -1) + tabs.length) % tabs.length
                vortex.setPlatformFilter(tabs[nxt])
            }
        }
    }

    Shortcut {
        sequence: "F1"
        onActivated: root.quickMenuOpen = !root.quickMenuOpen
    }

    Timer {
        id: armedOsTimer
        interval: 3000
        onTriggered: root.armedOsIndex = -1
    }

    Shortcut {
        sequence: "Escape"
        onActivated: {
            if (desktopWorkspace.radialOpen) { desktopWorkspace.radialOpen = false }
            else if (root.switchOsOpen) { root.switchOsOpen = false; root.armedOsIndex = -1 }
            else if (root.addModalOpen) root.addModalOpen = false
            else if (root.quickMenuOpen) root.quickMenuOpen = false
        }
    }

    ColumnLayout {
        id: shellContainer
        anchors.fill: parent
        spacing: 0

        TopBar {
            visible: vortex.activeMode !== "normal"
            Layout.fillWidth: true
            Layout.leftMargin: 20
            Layout.rightMargin: 20
            accentColor: root.accent
            onToggleQuickMenu: root.quickMenuOpen = !root.quickMenuOpen
        }

        // ==================== 1. GAMING CONSOLE ENVIRONMENT ====================
        RowLayout {
            visible: vortex.activeMode === "gaming"
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0

            OsRail {
                Layout.fillHeight: true
                Layout.margins: 16
                Layout.rightMargin: 0
                accentColor: root.accent
                activeNav: vortex.platformFilter
                onNavSelected: function(k) { vortex.setPlatformFilter(k) }
                onSwitchDesktop: root.triggerModeSwitch("normal")
                onOpenHud: root.quickMenuOpen = true
            }

            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.leftMargin: 22
                Layout.rightMargin: 22
                Layout.topMargin: 12
                Layout.bottomMargin: 12
                spacing: 16

                HeroBanner {
                    Layout.fillWidth: true
                    game: vortex.selectedGame
                    accentColor: root.accent
                    onLaunchRequested: vortex.launchSelected()
                    onOpenPerformance: root.quickMenuOpen = true
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10

                    SegmentedControl {
                        accentColor: root.accent
                        currentValue: vortex.platformFilter
                        items: [
                            { value: "all", label: "ALL" },
                            { value: "windows", label: "WINDOWS" },
                            { value: "linux", label: "LINUX" },
                            { value: "android", label: "ANDROID" }
                        ]
                        onSelected: function(val) { vortex.setPlatformFilter(String(val)) }
                    }

                    Item { Layout.fillWidth: true }

                    TextField {
                        id: searchField
                        Layout.preferredWidth: 244
                        height: 38
                        placeholderText: "Search library..."
                        placeholderTextColor: "#7E88A2"
                        color: "#F5F6FA"
                        font.pixelSize: 13
                        leftPadding: 14
                        rightPadding: 14
                        onTextChanged: vortex.setSearchQuery(text)
                        background: Rectangle {
                            radius: 12
                            color: "#BD13151B"
                            border.width: searchField.activeFocus ? 2 : 1
                            border.color: searchField.activeFocus ? "#5E8BFF" : "#20FFFFFF"
                        }
                    }

                    Rectangle {
                        height: 38
                        implicitWidth: addBtnTxt.implicitWidth + 28
                        radius: 12
                        color: addBtnMouse.containsMouse ? "#CC222634" : "#BD13151B"
                        border.width: 1
                        border.color: "#28FFFFFF"
                        Text { id: addBtnTxt; anchors.centerIn: parent; text: "+ ADD GAME"; color: "#F5F6FA"; font.pixelSize: 12; font.weight: Font.Bold }
                        MouseArea { id: addBtnMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.addModalOpen = true }
                    }
                }

                GridView {
                    id: gameGrid
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    focus: true

                    readonly property int columns: Math.max(3, Math.floor((width + 14) / 172))
                    cellWidth: Math.floor(width / columns)
                    cellHeight: 234
                    model: vortex.games

                    delegate: Item {
                        width: gameGrid.cellWidth
                        height: gameGrid.cellHeight

                        GameCard {
                            anchors.fill: parent
                            anchors.margins: 7
                            gameData: modelData
                            accentColor: root.accent
                            selected: modelData && modelData.id === vortex.selectedGameId
                            onActivated: { gameGrid.currentIndex = index; vortex.selectGame(modelData.id) }
                            onLaunched: { gameGrid.currentIndex = index; vortex.launchGameById(modelData.id) }
                        }
                    }

                    onCurrentIndexChanged: {
                        if (currentIndex >= 0 && currentIndex < vortex.games.length) {
                            vortex.selectGame(vortex.games[currentIndex].id)
                        }
                    }
                    Keys.onReturnPressed: vortex.launchSelected()
                    Keys.onEnterPressed: vortex.launchSelected()
                }
            }
        }

        // ==================== 2. NORMAL DESKTOP ENVIRONMENT (AETHER TACTILE) ====================
        DesktopWorkspace {
            id: desktopWorkspace
            visible: vortex.activeMode === "normal"
            Layout.fillWidth: true
            Layout.fillHeight: true
            accentColor: root.accent
            onEnterGamingMode: root.triggerModeSwitch("gaming")
            onEnterEnergySave: root.triggerModeSwitch("energysave")
            onOpenHud: root.quickMenuOpen = true
            onRequestLock: vortex.lockSession()
            onRequestSwitchOs: { root.armedOsIndex = -1; root.switchOsOpen = true }
            onRequestMinimize: root.showMinimized()
        }

        // ==================== 3. ENERGY SAVE COCKPIT (ECO HORIZON) ====================
        EnergyCockpit {
            visible: vortex.activeMode === "energysave"
            Layout.fillWidth: true
            Layout.fillHeight: true
            accentColor: root.accent
            onSwitchToGaming: root.triggerModeSwitch("gaming")
        }

        // Subtle Bottom Telemetry Strip (Gaming & Energy modes only)
        Rectangle {
            visible: vortex.activeMode !== "normal"
            Layout.fillWidth: true
            height: 32
            color: "#CC07090E"
            Rectangle { anchors.top: parent.top; anchors.left: parent.left; anchors.right: parent.right; height: 1; color: "#18FFFFFF" }

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 24
                anchors.rightMargin: 24
                spacing: 10
                Rectangle { width: 6; height: 6; radius: 3; color: root.accent }
                Text { Layout.fillWidth: true; text: vortex.toastMessage; color: "#9AA2B8"; font.pixelSize: 12; elide: Text.ElideRight }
                Text { text: vortex.waydroidGpuBadge + "  ·  F1 Quick HUD"; color: "#8E98B4"; font.pixelSize: 11 }
            }
        }
    }

    QuickMenu {
        opened: root.quickMenuOpen
        accentColor: root.accent
        blurSourceItem: shellContainer
        onRequestClose: root.quickMenuOpen = false
        onRequestSwitchOs: { root.armedOsIndex = -1; root.switchOsOpen = true }
    }

    AddGameDialog {
        opened: root.addModalOpen
        accentColor: root.accent
        onRequestClose: root.addModalOpen = false
    }

    // First-Boot Guided OOBE Wizard (Hardware, Name/Username/Password Account Setup, Boot Policy)
    OobeWizard {
        active: vortex.oobePending && !vortex.isBooting
        accentColor: root.accent
        onFinished: vortex.completeOobe()
    }

    // Post-OOBE Initialization & Welcome Screen -> Direct entry into Desktop (never dumps to Lock Screen!)
    InitSplash {
        active: vortex.isInitializing && !vortex.isBooting
        accentColor: root.accent
        onFinished: vortex.finishOobeInit()
    }

    // Editorial Asymmetric Lock Screen Layer (subsequent boots & manual Lock only)
    LockScreen {
        locked: vortex.isLocked && !vortex.oobePending && !vortex.isInitializing
        onUnlocked: function(mode) { vortex.unlockToMode(mode) }
        onRequestSwitchOs: { root.armedOsIndex = -1; root.switchOsOpen = true }
    }

    // Unified Axis Companion Layer (Active in Desktop Mode AND Lock Screen Security Sentinel; paused in Gaming/Eco)
    AxisCompanion {
        z: 840
        accentColor: root.accent
    }

    // Universal Switch OS Modal (Windows, Linux, macOS, UEFI Firmware)
    Item {
        visible: root.switchOsOpen
        anchors.fill: parent
        z: 860

        Rectangle {
            anchors.fill: parent
            color: "#A8030407"
            MouseArea { anchors.fill: parent; onClicked: { root.switchOsOpen = false; root.armedOsIndex = -1 } }
        }

        Rectangle {
            anchors.centerIn: parent
            width: Math.min(460, parent.width - 36)
            implicitHeight: swCol.implicitHeight + 36
            radius: 22
            color: "#F213151B"
            border.width: 1
            border.color: "#385E8BFF"

            ColumnLayout {
                id: swCol
                anchors.fill: parent
                anchors.margins: 18
                spacing: 12

                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2
                        Text { text: "Switch OS"; color: "#F5F6FA"; font.pixelSize: 18; font.weight: Font.Bold }
                        Text { text: "One-time UEFI BootNext reboot — VortexOS stays default"; color: "#9AA2B8"; font.pixelSize: 12 }
                    }
                    Rectangle {
                        height: 30; implicitWidth: 64; radius: 15; color: "#18FFFFFF"
                        Text { anchors.centerIn: parent; text: "Close"; color: "#F5F6FA"; font.pixelSize: 12; font.weight: Font.Medium }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { root.switchOsOpen = false; root.armedOsIndex = -1 } }
                    }
                }

                Repeater {
                    model: vortex.bootEntries
                    delegate: Rectangle {
                        required property var modelData
                        required property int index
                        readonly property bool isArmed: root.armedOsIndex === index
                        Layout.fillWidth: true
                        height: 56
                        radius: 14
                        color: isArmed ? "#33F87171" : (osM.containsMouse ? "#245E8BFF" : "#0DFFFFFF")
                        border.width: 1
                        border.color: isArmed ? "#88F87171" : (osM.containsMouse ? "#665E8BFF" : "#1CFFFFFF")

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 14
                            anchors.rightMargin: 14
                            spacing: 12
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 2
                                Text { text: modelData.label; color: "#F5F6FA"; font.pixelSize: 14; font.weight: Font.Bold }
                                Text {
                                    text: isArmed ? "Click again within 3s to confirm reboot" : modelData.detail
                                    color: isArmed ? "#FCA5A5" : "#8E98B4"
                                    font.pixelSize: 11
                                }
                            }
                            Rectangle {
                                height: 24; implicitWidth: tagT.implicitWidth + 16; radius: 8
                                color: isArmed ? "#44F87171" : "#18FFFFFF"
                                Text {
                                    id: tagT; anchors.centerIn: parent
                                    text: isArmed ? "Confirm ->" : String(modelData.os_family || "os").toUpperCase()
                                    color: isArmed ? "#FCA5A5" : "#C4CBE0"
                                    font.pixelSize: 10; font.weight: Font.Bold
                                }
                            }
                        }

                        MouseArea {
                            id: osM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                if (isArmed) {
                                    armedOsTimer.stop()
                                    root.armedOsIndex = -1
                                    root.switchOsOpen = false
                                    vortex.switchOs(modelData.bootnum, modelData.label)
                                } else {
                                    root.armedOsIndex = index
                                    armedOsTimer.restart()
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    // Kinetic Radar Boot Splash & Mode-Switch Hardware Handoff Layer
    BootSplash {
        active: vortex.isBooting || root.handoffActive
        isBootMode: vortex.isBooting
        titleText: vortex.isBooting ? "VORTEX OS" : root.handoffTitle
        statusText: vortex.isBooting ? "Starting Fedora Atomic bootc kernel 7.1.8-ogc..." : root.handoffSub
        onCompleted: vortex.finishBoot()
    }
}
