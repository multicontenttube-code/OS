import QtQuick

// VortexOS 2.0 ("Aether Tactile") Elevated Steam Cover Capsule Card (600x900)
Item {
    id: wrapper
    property var gameData
    property bool selected: false
    property color accentColor: "#5E8BFF"
    signal activated()
    signal launched()

    readonly property bool hasCapsule: Boolean(gameData && gameData.capsule_uri && gameData.capsule_uri.length > 0)
    property bool hovered: mouseArea.containsMouse

    scale: (hovered || selected) ? 1.035 : 1.0
    z: (hovered || selected) ? 4 : 1
    Behavior on scale { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }

    Rectangle {
        id: cardBody
        anchors.fill: parent
        radius: 15
        color: "#13151B"
        border.width: wrapper.selected ? 2 : 1
        border.color: wrapper.selected ? "#F5F6FA" : (wrapper.hovered ? "#775E8BFF" : "#1FFFFFFF")
        clip: true

        Image {
            visible: wrapper.hasCapsule
            anchors.fill: parent
            anchors.margins: wrapper.selected ? 2 : 1
            source: wrapper.hasCapsule ? wrapper.gameData.capsule_uri : ""
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
        }

        GameArt {
            visible: !wrapper.hasCapsule
            anchors.fill: parent
            anchors.margins: 1
            motif: wrapper.gameData && wrapper.gameData.art_motif ? wrapper.gameData.art_motif : "grid"
            artColor: wrapper.gameData && wrapper.gameData.art_color ? wrapper.gameData.art_color : "#4633B8"
        }

        // Platform badge pill top-left
        Rectangle {
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.margins: 8
            height: 22
            implicitWidth: platLbl.implicitWidth + 14
            radius: 7
            color: "#CC090B11"
            border.width: 1
            border.color: "#28FFFFFF"
            Text {
                id: platLbl
                anchors.centerIn: parent
                text: wrapper.gameData && wrapper.gameData.platform_label ? wrapper.gameData.platform_label.toUpperCase() : "GAME"
                color: "#F5F6FA"
                font.pixelSize: 9.5
                font.weight: Font.Bold
                font.letterSpacing: 0.6
            }
        }

        // Clean bottom title caption on hover/focus or fallback art
        Rectangle {
            visible: !wrapper.hasCapsule || wrapper.hovered || wrapper.selected
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            height: 48
            gradient: Gradient {
                GradientStop { position: 0.0; color: "#00000000" }
                GradientStop { position: 1.0; color: "#E604050A" }
            }
            Text {
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                anchors.margins: 10
                text: wrapper.gameData ? wrapper.gameData.title : ""
                color: "#F5F6FA"
                font.pixelSize: 12
                font.weight: Font.Bold
                elide: Text.ElideRight
            }
        }

        MouseArea {
            id: mouseArea
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: wrapper.activated()
            onDoubleClicked: wrapper.launched()
        }
    }
}
