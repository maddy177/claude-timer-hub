import QtQuick
import QtQuick.Window
import QtQuick.Shapes
import QtQuick.Effects
import QtQuick.Controls.Basic

Window {
    id: win

    readonly property int maxVisibleRows: 5
    readonly property int rowHeight: 56
    readonly property int rowGap: 6
    readonly property int listTop: 100
    readonly property int shownRows: Math.max(1, Math.min(list.count, maxVisibleRows))

    property int listHeight: shownRows * rowHeight + (shownRows - 1) * rowGap
    property bool collapsed: uiSettings.startCollapsed
    property bool settled: false

    width: collapsed ? 76 : 320
    height: listTop + listHeight + 90
    visible: true
    color: "transparent"
    title: "Claude Timer Hub"
    flags: Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint

    Behavior on width {
        NumberAnimation { duration: 220; easing.type: Easing.OutCubic }
    }
    Behavior on listHeight {
        enabled: win.settled
        NumberAnimation { duration: 220; easing.type: Easing.OutCubic }
    }

    Component.onCompleted: {
        x = uiSettings.startX
        y = uiSettings.startY
        settled = true
    }

    Timer {
        id: saveTimer
        interval: 600
        onTriggered: uiSettings.save(win.x, win.y, win.collapsed)
    }
    onXChanged: saveTimer.restart()
    onYChanged: saveTimer.restart()
    onCollapsedChanged: saveTimer.restart()

    Connections {
        target: Qt.application
        function onAboutToQuit() {
            uiSettings.save(win.x, win.y, win.collapsed)
        }
    }

    Shortcut {
        sequence: "Ctrl+Q"
        onActivated: Qt.quit()
    }

    component AccountRow: Rectangle {
        id: row

        property int rowIndex: 0
        property string name
        property string initial
        property string status
        property real progress: 0
        property color accent: "white"
        property bool ready: false
        property bool collapsed: false
        property bool editing: false
        property string errorText: ""

        readonly property int btnSize: 28
        readonly property int limitX: width - 10 - btnSize
        readonly property int editX: limitX - 4 - btnSize
        readonly property int btnY: (height - btnSize) / 2
        readonly property bool iconsShown: rowMouse.containsMouse && !collapsed && !editing
        readonly property bool overEdit: iconsShown && rowMouse.mouseX >= editX
                                         && rowMouse.mouseX < editX + btnSize
        readonly property bool overLimit: iconsShown && rowMouse.mouseX >= limitX
                                          && rowMouse.mouseX < limitX + btnSize

        function startEditing() {
            errorText = ""
            editing = true
            editor.text = ""
            win.requestActivate()
            editor.forceActiveFocus()
        }

        height: win.rowHeight
        radius: 20
        color: ready ? Qt.rgba(1, 1, 1, 0.16)
                     : (rowMouse.containsMouse ? Qt.rgba(1, 1, 1, 0.08) : "transparent")
        Behavior on color { ColorAnimation { duration: 150 } }

        Timer {
            id: errorTimer
            interval: 3000
            onTriggered: row.errorText = ""
        }

        MouseArea {
            id: rowMouse
            anchors.fill: parent
            hoverEnabled: true
            enabled: !row.editing
            cursorShape: Qt.PointingHandCursor
            onClicked: {
                if (row.overEdit) row.startEditing()
                else if (row.overLimit) accountModel.limitHit(row.rowIndex)
                else accountModel.openAccount(row.rowIndex)
            }
        }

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
                text: row.initial
                color: "white"
                font.pixelSize: 15
                font.weight: Font.DemiBold
            }
        }

        Column {
            x: 60
            width: row.width - 136
            anchors.verticalCenter: parent.verticalCenter
            spacing: 2
            opacity: row.collapsed ? 0 : 1
            visible: opacity > 0.01
            Behavior on opacity { NumberAnimation { duration: 120 } }

            Text {
                width: parent.width
                text: row.name
                elide: Text.ElideRight
                color: "white"
                font.pixelSize: 14
                font.weight: Font.DemiBold
            }

            Text {
                width: parent.width
                visible: !row.editing
                elide: Text.ElideRight
                text: row.errorText !== "" ? row.errorText
                      : (row.overEdit ? "Edit timer"
                      : (row.overLimit ? "Limit hit - start timer" : row.status))
                color: row.errorText !== "" ? "#FF8A80"
                       : (row.ready ? row.accent : Qt.rgba(1, 1, 1, 0.62))
                font.pixelSize: 12
            }

            TextField {
                id: editor
                width: parent.width
                height: 24
                visible: row.editing
                color: "white"
                font.pixelSize: 12
                placeholderText: "2h 30m, 90m, 3:30pm"
                placeholderTextColor: Qt.rgba(1, 1, 1, 0.4)
                selectByMouse: true
                leftPadding: 8
                rightPadding: 8
                topPadding: 0
                bottomPadding: 0
                verticalAlignment: TextInput.AlignVCenter
                background: Rectangle {
                    radius: 8
                    color: Qt.rgba(1, 1, 1, 0.14)
                    border.width: 1
                    border.color: Qt.rgba(1, 1, 1, 0.22)
                }

                onAccepted: {
                    const err = accountModel.editTimer(row.rowIndex, text)
                    row.editing = false
                    if (err !== "") {
                        row.errorText = err
                        errorTimer.restart()
                    }
                }
                Keys.onEscapePressed: row.editing = false
                onActiveFocusChanged: if (!activeFocus) row.editing = false
            }
        }

        Rectangle {
            x: row.editX
            y: row.btnY
            width: row.btnSize
            height: row.btnSize
            radius: row.btnSize / 2
            color: row.overEdit ? Qt.rgba(1, 1, 1, 0.24) : Qt.rgba(1, 1, 1, 0.10)
            opacity: row.iconsShown ? 1 : 0
            visible: opacity > 0.01
            Behavior on opacity { NumberAnimation { duration: 120 } }
            Behavior on color { ColorAnimation { duration: 120 } }

            Text {
                anchors.centerIn: parent
                text: "\uE70F"
                color: "white"
                font.family: "Segoe Fluent Icons"
                font.pixelSize: 13
            }
        }

        Rectangle {
            x: row.limitX
            y: row.btnY
            width: row.btnSize
            height: row.btnSize
            radius: row.btnSize / 2
            color: row.overLimit ? Qt.rgba(1, 1, 1, 0.24) : Qt.rgba(1, 1, 1, 0.10)
            opacity: row.iconsShown ? 1 : 0
            visible: opacity > 0.01
            Behavior on opacity { NumberAnimation { duration: 120 } }
            Behavior on color { ColorAnimation { duration: 120 } }

            Text {
                anchors.centerIn: parent
                text: "\uE823"
                color: "white"
                font.family: "Segoe Fluent Icons"
                font.pixelSize: 13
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
                x: glassFeed.capX / Screen.devicePixelRatio - win.x
                y: glassFeed.capY / Screen.devicePixelRatio - win.y
                width: glassFeed.capW / Screen.devicePixelRatio
                height: glassFeed.capH / Screen.devicePixelRatio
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
                    text: accountModel.summaryLabel
                    color: Qt.rgba(1, 1, 1, 0.5)
                    font.pixelSize: 11
                    font.weight: Font.DemiBold
                    font.letterSpacing: 1.4
                }
                Text {
                    text: accountModel.summaryValue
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

        ListView {
            id: list
            x: 10
            y: win.listTop
            width: parent.width - 20
            height: win.listHeight
            spacing: win.rowGap
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            model: accountModel

            delegate: AccountRow {
                width: list.width
                rowIndex: index
                name: model.name
                initial: model.initial
                status: model.status
                progress: model.progress
                accent: model.accent
                ready: model.ready
                collapsed: win.collapsed
            }

            ScrollBar.vertical: ScrollBar {
                policy: ScrollBar.AsNeeded
                contentItem: Rectangle {
                    implicitWidth: 3
                    radius: 1.5
                    color: Qt.rgba(1, 1, 1, 0.35)
                }
            }
        }

        Text {
            visible: list.count === 0
            x: 10
            y: win.listTop
            width: parent.width - 20
            height: win.rowHeight
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            text: "No accounts yet"
            color: Qt.rgba(1, 1, 1, 0.5)
            font.pixelSize: 13
            opacity: win.collapsed ? 0 : 1
        }

        Rectangle {
            x: 22
            y: win.listTop + win.listHeight + 10
            width: parent.width - 44
            height: 1
            color: Qt.rgba(1, 1, 1, 0.10)
        }

        Rectangle {
            x: 10
            y: win.listTop + win.listHeight + 22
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