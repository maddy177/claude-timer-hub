import QtQuick
import QtQuick.Window
import QtQuick.Shapes
import QtQuick.Effects

Window {
    id: win
    width: collapsed ? 76 : 320
    height: 432
    visible: true
    color: "transparent"
    title: "Claude Timer Hub"
    flags: Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint

    property bool collapsed: false

    Behavior on width {
        NumberAnimation { duration: 220; easing.type: Easing.OutCubic }
    }

    Component.onCompleted: {
        x = 80
        y = 120
    }

    Shortcut {
        sequence: "Escape"
        onActivated: Qt.quit()
    }

    component AccountRow: Rectangle {
        id: row
        property string name
        property string status
        property real progress: 0
        property color accent: "white"
        property bool ready: false
        property bool collapsed: false

        width: parent.width
        height: 56
        radius: 20
        color: ready ? Qt.rgba(1, 1, 1, 0.16)
                     : (hover.hovered ? Qt.rgba(1, 1, 1, 0.08) : "transparent")
        Behavior on color { ColorAnimation { duration: 150 } }

        HoverHandler { id: hover }

        Item {
            x: 8
            y: 8
            width: 40
            height: 40

            Shape {
                anchors.fill: parent
                layer.enabled: true
                layer.samples: 4

                ShapePath {
                    strokeColor: Qt.rgba(1, 1, 1, 0.14)
                    strokeWidth: 3
                    fillColor: "transparent"
                    PathAngleArc {
                        centerX: 20; centerY: 20
                        radiusX: 18; radiusY: 18
                        startAngle: 0
                        sweepAngle: 360
                    }
                }
                ShapePath {
                    strokeColor: row.accent
                    strokeWidth: 3
                    fillColor: "transparent"
                    capStyle: ShapePath.RoundCap
                    PathAngleArc {
                        centerX: 20; centerY: 20
                        radiusX: 18; radiusY: 18
                        startAngle: -90
                        sweepAngle: Math.min(359.9, 360 * row.progress)
                    }
                }
            }

            Text {
                anchors.centerIn: parent
                text: row.name.charAt(row.name.length - 1)
                color: "white"
                font.pixelSize: 15
                font.weight: Font.DemiBold
            }
        }

        Column {
            x: 60
            anchors.verticalCenter: parent.verticalCenter
            spacing: 2
            opacity: row.collapsed ? 0 : 1
            visible: opacity > 0.01
            Behavior on opacity { NumberAnimation { duration: 120 } }

            Text {
                text: row.name
                color: "white"
                font.pixelSize: 14
                font.weight: Font.DemiBold
            }
            Text {
                text: row.status
                color: row.ready ? row.accent : Qt.rgba(1, 1, 1, 0.62)
                font.pixelSize: 12
            }
        }
    }

    Item {
        id: panel
        anchors.fill: parent

        Item {
            id: glass
            anchors.fill: parent
            layer.enabled: true
            layer.effect: MultiEffect {
                maskEnabled: true
                maskSource: glassMask
                maskThresholdMin: 0.5
                maskSpreadAtMin: 1.0
            }

            Rectangle {
                anchors.fill: parent
                gradient: Gradient {
                    GradientStop { position: 0.0; color: "#1b2433" }
                    GradientStop { position: 1.0; color: "#0b0f17" }
                }
            }

            Image {
                anchors.fill: parent
                source: glassFeed.frame > 0 ? "image://glass/" + glassFeed.frame : ""
                fillMode: Image.Stretch
                smooth: true
                cache: false
            }

            Rectangle {
                anchors.fill: parent
                color: Qt.rgba(0.03, 0.05, 0.09, 0.42)
            }

            Rectangle {
                anchors.fill: parent
                gradient: Gradient {
                    GradientStop { position: 0.0; color: Qt.rgba(1, 1, 1, 0.10) }
                    GradientStop { position: 0.35; color: Qt.rgba(1, 1, 1, 0.0) }
                }
            }
        }

        Item {
            id: glassMask
            anchors.fill: parent
            layer.enabled: true
            visible: false
            Rectangle {
                anchors.fill: parent
                radius: 28
                color: "black"
            }
        }

        Rectangle {
            anchors.fill: parent
            radius: 28
            color: "transparent"
            border.width: 1
            border.color: Qt.rgba(1, 1, 1, 0.14)
        }

        Item {
            id: header
            width: parent.width
            height: 88

            DragHandler {
                target: null
                onActiveChanged: if (active) win.startSystemMove()
            }

            Column {
                x: 22
                y: 20
                spacing: 2
                opacity: win.collapsed ? 0 : 1
                visible: opacity > 0.01
                Behavior on opacity { NumberAnimation { duration: 120 } }

                Text {
                    text: "NEXT READY"
                    color: Qt.rgba(1, 1, 1, 0.5)
                    font.pixelSize: 11
                    font.weight: Font.DemiBold
                    font.letterSpacing: 1.4
                }
                Text {
                    text: "1h 12m"
                    color: "white"
                    font.pixelSize: 30
                    font.weight: Font.DemiBold
                }
            }

            Rectangle {
                x: parent.width - 54
                y: 28
                width: 32
                height: 32
                radius: 16
                color: chevronHover.hovered ? Qt.rgba(1, 1, 1, 0.16) : Qt.rgba(1, 1, 1, 0.08)
                Behavior on color { ColorAnimation { duration: 150 } }

                HoverHandler { id: chevronHover }
                TapHandler { onTapped: win.collapsed = !win.collapsed }

                Text {
                    anchors.centerIn: parent
                    anchors.verticalCenterOffset: -1
                    text: win.collapsed ? "\u203A" : "\u2039"
                    color: "white"
                    font.pixelSize: 20
                }
            }
        }

        Rectangle {
            x: 22
            y: 88
            width: parent.width - 44
            height: 1
            color: Qt.rgba(1, 1, 1, 0.10)
        }

        Column {
            x: 10
            y: 100
            width: parent.width - 20
            spacing: 6

            AccountRow {
                name: "Project A"; status: "Ready"
                progress: 1.0; accent: "#FF8A65"; ready: true
                collapsed: win.collapsed
            }
            AccountRow {
                name: "Project B"; status: "Ready in 1h 12m"
                progress: 0.76; accent: "#4DD0C4"
                collapsed: win.collapsed
            }
            AccountRow {
                name: "Project C"; status: "Ready in 3h 40m"
                progress: 0.27; accent: "#FFC857"
                collapsed: win.collapsed
            }
            AccountRow {
                name: "Project D"; status: "Ready in 4h 55m"
                progress: 0.02; accent: "#8AB4FF"
                collapsed: win.collapsed
            }
        }

        Rectangle {
            x: 22
            y: 352
            width: parent.width - 44
            height: 1
            color: Qt.rgba(1, 1, 1, 0.10)
        }

        Rectangle {
            x: 10
            y: 364
            width: parent.width - 20
            height: 56
            radius: 20
            color: addHover.hovered ? Qt.rgba(1, 1, 1, 0.08) : "transparent"
            Behavior on color { ColorAnimation { duration: 150 } }

            HoverHandler { id: addHover }

            Rectangle {
                x: 8
                y: 8
                width: 40
                height: 40
                radius: 20
                color: Qt.rgba(1, 1, 1, 0.14)

                Text {
                    anchors.centerIn: parent
                    anchors.verticalCenterOffset: -1
                    text: "+"
                    color: "white"
                    font.pixelSize: 22
                }
            }

            Text {
                x: 60
                anchors.verticalCenter: parent.verticalCenter
                text: "Add account"
                color: Qt.rgba(1, 1, 1, 0.8)
                font.pixelSize: 14
                font.weight: Font.DemiBold
                opacity: win.collapsed ? 0 : 1
                visible: opacity > 0.01
                Behavior on opacity { NumberAnimation { duration: 120 } }
            }
        }
    }
}