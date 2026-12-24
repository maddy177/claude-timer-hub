import QtQuick
import QtQuick.Window

Window {
    id: alertWin

    property real appear: alertCenter.active ? 1 : 0

    width: 400
    height: 164
    x: Screen.virtualX + Math.round((Screen.width - width) / 2)
    y: Screen.virtualY + 24
    visible: alertCenter.active || appear > 0.01
    color: "transparent"
    title: "Claude Timer Hub alert"
    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
           | Qt.WindowDoesNotAcceptFocus

    Behavior on appear {
        NumberAnimation { duration: 260; easing.type: Easing.OutCubic }
    }

    component AlertButton: Rectangle {
        id: btn
        property string label
        property bool primary: false
        signal clicked()

        height: 38
        radius: 14
        color: primary ? (area.containsMouse ? Qt.rgba(1, 1, 1, 0.34) : Qt.rgba(1, 1, 1, 0.26))
                       : (area.containsMouse ? Qt.rgba(1, 1, 1, 0.14) : Qt.rgba(1, 1, 1, 0.08))
        Behavior on color { ColorAnimation { duration: 120 } }

        Text {
            anchors.centerIn: parent
            text: btn.label
            color: "white"
            font.pixelSize: 13
            font.weight: Font.DemiBold
        }
        MouseArea {
            id: area
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: btn.clicked()
        }
    }

    Item {
        id: card
        x: 12
        y: 18 - (1 - alertWin.appear) * 22
        width: parent.width - 24
        height: 128
        opacity: alertWin.appear

        Rectangle {
            anchors.fill: parent
            radius: 26
            gradient: Gradient {
                GradientStop { position: 0.0; color: Qt.rgba(0.14, 0.18, 0.26, 0.96) }
                GradientStop { position: 1.0; color: Qt.rgba(0.05, 0.07, 0.11, 0.96) }
            }
            border.width: 1
            border.color: Qt.rgba(1, 1, 1, 0.16)
        }

        Rectangle {
            anchors.fill: parent
            radius: 26
            gradient: Gradient {
                GradientStop { position: 0.0; color: Qt.rgba(1, 1, 1, 0.10) }
                GradientStop { position: 0.4; color: Qt.rgba(1, 1, 1, 0.0) }
            }
        }

        Rectangle {
            x: 20
            y: 18
            width: 44
            height: 44
            radius: 22
            color: "transparent"
            border.width: 3
            border.color: alertCenter.accent

            Text {
                anchors.centerIn: parent
                text: alertCenter.initial
                color: "white"
                font.pixelSize: 17
                font.weight: Font.DemiBold
            }
        }

        Column {
            x: 76
            y: 20
            width: parent.width - 76 - 52
            spacing: 3

            Text {
                width: parent.width
                text: alertCenter.title
                elide: Text.ElideRight
                color: "white"
                font.pixelSize: 17
                font.weight: Font.DemiBold
            }
            Text {
                width: parent.width
                elide: Text.ElideRight
                text: alertCenter.more > 0
                      ? "Pick up where you left off  \u00B7  +" + alertCenter.more + " more waiting"
                      : "Pick up where you left off"
                color: Qt.rgba(1, 1, 1, 0.62)
                font.pixelSize: 12
            }
        }

        Rectangle {
            x: parent.width - 26 - 14
            y: 14
            width: 26
            height: 26
            radius: 13
            color: closeArea.containsMouse ? Qt.rgba(1, 1, 1, 0.20) : Qt.rgba(1, 1, 1, 0.08)
            Behavior on color { ColorAnimation { duration: 120 } }

            Text {
                anchors.centerIn: parent
                text: "\u2715"
                color: "white"
                font.pixelSize: 11
            }
            MouseArea {
                id: closeArea
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: alertCenter.dismissCurrent()
            }
        }

        Row {
            x: 20
            y: 74
            spacing: 10

            AlertButton {
                width: 140
                label: "Open"
                primary: true
                onClicked: alertCenter.openCurrent()
            }
            AlertButton {
                width: 196
                label: alertCenter.snoozeLabel
                onClicked: alertCenter.snoozeCurrent()
            }
        }
    }
}