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
    readonly property int formHeight: 72 + formCol.height + 24

    property int listHeight: shownRows * rowHeight + (shownRows - 1) * rowGap
    property bool settled: false

    property bool formOpen: false
    property real formProgress: formOpen ? 1 : 0
    property int formEditRow: -1
    property var profileOptions: []
    property string formProfile: ""
    property string formColor: "#FF8A65"
    property string formError: ""

    width: 320
    height: Math.round((1 - formProgress) * (listTop + listHeight + 90)
                       + formProgress * formHeight)
    visibility: startMinimized ? Window.Minimized : Window.Windowed
    color: "transparent"
    title: "Claude Timer Hub"
    flags: Qt.Window | Qt.FramelessWindowHint

    Behavior on listHeight {
        enabled: win.settled
        NumberAnimation { duration: 220; easing.type: Easing.OutCubic }
    }
    Behavior on formProgress {
        NumberAnimation { duration: 240; easing.type: Easing.OutCubic }
    }

    function savePlace() {
        if (win.visibility === Window.Windowed) {
            uiSettings.save(win.x, win.y)
        }
    }

    function closeWindow() {
        if (trayAvailable) win.hide()
        else Qt.quit()
    }

    function firstFreeProfile() {
        for (let i = 0; i < profileOptions.length; i++) {
            if (profileOptions[i].usedBy === "") return profileOptions[i].folder
        }
        return ""
    }

    function openForm(row) {
        formEditRow = row
        formError = ""
        profileOptions = accountModel.chromeProfiles(row)

        if (row >= 0) {
            const info = accountModel.accountInfo(row)
            nameField.text = info.name
            urlField.text = info.url
            manualField.text = info.profile
            formProfile = info.profile
            formColor = info.color
        } else {
            nameField.text = ""
            urlField.text = ""
            manualField.text = ""
            formProfile = firstFreeProfile()
            formColor = accountModel.nextColor()
        }

        const maxY = Screen.desktopAvailableHeight - formHeight - 10
        if (y > maxY) y = Math.max(0, maxY)

        formOpen = true
        requestActivate()
        nameField.forceActiveFocus()
    }

    function closeForm() {
        formOpen = false
        formError = ""
    }

    function saveForm() {
        const profile = profileOptions.length > 0 ? formProfile : manualField.text
        const err = formEditRow < 0
            ? accountModel.addAccount(nameField.text, profile, urlField.text, formColor)
            : accountModel.updateAccount(formEditRow, nameField.text, profile, urlField.text, formColor)
        if (err === "") closeForm()
        else formError = err
    }

    Component.onCompleted: {
        x = uiSettings.startX
        y = uiSettings.startY
        settled = true
    }

    onClosing: function(close) {
        close.accepted = false
        win.closeWindow()
    }

    Timer {
        id: saveTimer
        interval: 600
        onTriggered: win.savePlace()
    }
    onXChanged: saveTimer.restart()
    onYChanged: saveTimer.restart()

    Connections {
        target: Qt.application
        function onAboutToQuit() {
            win.savePlace()
        }
    }

    Shortcut {
        sequence: "Ctrl+Q"
        onActivated: Qt.quit()
    }

    component FormLabel: Text {
        color: Qt.rgba(1, 1, 1, 0.5)
        font.pixelSize: 11
        font.weight: Font.DemiBold
        font.letterSpacing: 1.2
    }

    component GlassField: TextField {
        height: 34
        color: "white"
        font.pixelSize: 13
        placeholderTextColor: Qt.rgba(1, 1, 1, 0.38)
        selectByMouse: true
        leftPadding: 12
        rightPadding: 12
        topPadding: 0
        bottomPadding: 0
        verticalAlignment: TextInput.AlignVCenter
        background: Rectangle {
            radius: 12
            color: Qt.rgba(1, 1, 1, 0.10)
            border.width: 1
            border.color: parent.activeFocus ? Qt.rgba(1, 1, 1, 0.45) : Qt.rgba(1, 1, 1, 0.16)
        }
        Keys.onEscapePressed: win.closeForm()
    }

    component GlassButton: Rectangle {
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

    component AccountRow: Rectangle {
        id: row

        property int rowIndex: 0
        property string name
        property string initial
        property string status
        property real progress: 0
        property color accent: "white"
        property bool ready: false
        property bool editing: false
        property bool menuOpen: false
        property bool confirmRemove: false
        property string errorText: ""

        readonly property int btnSize: 28
        readonly property int limitX: width - 10 - btnSize
        readonly property int editX: limitX - 4 - btnSize
        readonly property int btnY: (height - btnSize) / 2
        readonly property real pillW: (width - 76) / 2
        readonly property real menuSplitX: 60 + pillW + 3
        readonly property bool iconsShown: rowMouse.containsMouse && !editing && !menuOpen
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
        Timer {
            id: confirmTimer
            interval: 3000
            onTriggered: row.confirmRemove = false
        }

        MouseArea {
            id: rowMouse
            anchors.fill: parent
            hoverEnabled: true
            enabled: !row.editing
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            cursorShape: Qt.PointingHandCursor

            onContainsMouseChanged: {
                if (!containsMouse) {
                    row.menuOpen = false
                    row.confirmRemove = false
                }
            }

            onClicked: function(mouse) {
                if (mouse.button === Qt.RightButton) {
                    row.menuOpen = !row.menuOpen
                    row.confirmRemove = false
                    return
                }
                if (row.menuOpen) {
                    if (mouse.x >= row.menuSplitX) {
                        if (row.confirmRemove) {
                            accountModel.removeAccount(row.rowIndex)
                        } else {
                            row.confirmRemove = true
                            confirmTimer.restart()
                        }
                    } else if (mouse.x >= 60) {
                        row.menuOpen = false
                        win.openForm(row.rowIndex)
                    } else {
                        row.menuOpen = false
                    }
                    return
                }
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
            opacity: row.menuOpen ? 0 : 1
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

        Row {
            x: 60
            width: row.width - 70
            anchors.verticalCenter: parent.verticalCenter
            spacing: 6
            opacity: row.menuOpen ? 1 : 0
            visible: opacity > 0.01
            Behavior on opacity { NumberAnimation { duration: 120 } }

            Rectangle {
                width: row.pillW
                height: 34
                radius: 12
                color: (rowMouse.mouseX >= 60 && rowMouse.mouseX < row.menuSplitX)
                       ? Qt.rgba(1, 1, 1, 0.22) : Qt.rgba(1, 1, 1, 0.10)
                Behavior on color { ColorAnimation { duration: 120 } }

                Text {
                    anchors.centerIn: parent
                    text: "Edit account"
                    color: "white"
                    font.pixelSize: 12
                    font.weight: Font.DemiBold
                }
            }

            Rectangle {
                width: row.pillW
                height: 34
                radius: 12
                color: row.confirmRemove ? Qt.rgba(1, 0.35, 0.35, 0.45)
                       : (rowMouse.mouseX >= row.menuSplitX ? Qt.rgba(1, 0.35, 0.35, 0.28)
                                                            : Qt.rgba(1, 1, 1, 0.10))
                Behavior on color { ColorAnimation { duration: 120 } }

                Text {
                    anchors.centerIn: parent
                    text: row.confirmRemove ? "Sure?" : "Remove"
                    color: "white"
                    font.pixelSize: 12
                    font.weight: Font.DemiBold
                }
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

        // ---------- list mode ----------
        Item {
            id: listMode
            anchors.fill: parent
            opacity: 1 - win.formProgress
            visible: opacity > 0.01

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
                    x: parent.width - 94
                    y: 28
                    width: 32
                    height: 32
                    radius: 16
                    color: uiSettings.desktop ? Qt.rgba(1, 1, 1, 0.24)
                           : (pinHover.hovered ? Qt.rgba(1, 1, 1, 0.16) : Qt.rgba(1, 1, 1, 0.08))
                    Behavior on color { ColorAnimation { duration: 150 } }

                    HoverHandler { id: pinHover }
                    TapHandler { onTapped: uiSettings.toggleDesktop() }

                    ToolTip.visible: pinHover.hovered
                    ToolTip.delay: 500
                    ToolTip.text: uiSettings.desktop
                                  ? "Stuck to desktop. Click to float on top"
                                  : "Stick to desktop"

                    Text {
                        anchors.centerIn: parent
                        text: uiSettings.desktop ? "\uE841" : "\uE718"
                        color: "white"
                        font.family: "Segoe Fluent Icons"
                        font.pixelSize: 14
                    }
                }

                Rectangle {
                    x: parent.width - 54
                    y: 28
                    width: 32
                    height: 32
                    radius: 16
                    color: closeHover.hovered ? Qt.rgba(1, 0.35, 0.35, 0.40) : Qt.rgba(1, 1, 1, 0.08)
                    Behavior on color { ColorAnimation { duration: 150 } }

                    HoverHandler { id: closeHover }
                    TapHandler { onTapped: win.closeWindow() }

                    ToolTip.visible: closeHover.hovered
                    ToolTip.delay: 500
                    ToolTip.text: trayAvailable ? "Close (keeps running in the tray)" : "Quit"

                    Text {
                        anchors.centerIn: parent
                        text: "\u2715"
                        color: "white"
                        font.pixelSize: 12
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
                text: "Add your first account below"
                color: Qt.rgba(1, 1, 1, 0.5)
                font.pixelSize: 13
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
                color: addMouse.containsMouse ? Qt.rgba(1, 1, 1, 0.08) : "transparent"
                Behavior on color { ColorAnimation { duration: 150 } }

                MouseArea {
                    id: addMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: win.openForm(-1)
                }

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
                }
            }
        }

        // ---------- form mode ----------
        Item {
            id: formMode
            anchors.fill: parent
            opacity: win.formProgress
            visible: opacity > 0.01

            Item {
                width: parent.width
                height: 64

                DragHandler {
                    target: null
                    onActiveChanged: if (active) win.startSystemMove()
                }

                Text {
                    x: 22
                    y: 22
                    text: win.formEditRow < 0 ? "Add account" : "Edit account"
                    color: "white"
                    font.pixelSize: 22
                    font.weight: Font.DemiBold
                }
            }

            Rectangle {
                x: 22
                y: 64
                width: parent.width - 44
                height: 1
                color: Qt.rgba(1, 1, 1, 0.10)
            }

            Column {
                id: formCol
                x: 22
                y: 72
                width: parent.width - 44
                spacing: 6

                FormLabel { text: "NAME" }
                GlassField {
                    id: nameField
                    width: parent.width
                    maximumLength: 24
                    placeholderText: "e.g. Thesis project"
                    onAccepted: urlField.forceActiveFocus()
                }

                Item { width: 1; height: 6 }

                FormLabel { text: "CHROME PROFILE" }
                ListView {
                    id: profileList
                    width: parent.width
                    visible: win.profileOptions.length > 0
                    height: visible ? Math.min(count, 3) * 40 + (Math.min(count, 3) - 1) * 4 : 0
                    spacing: 4
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds
                    model: win.profileOptions

                    delegate: Rectangle {
                        width: profileList.width
                        height: 40
                        radius: 14
                        readonly property bool taken: modelData.usedBy !== ""
                        readonly property bool selected: modelData.folder === win.formProfile
                        color: selected ? Qt.rgba(1, 1, 1, 0.20)
                               : ((profMouse.containsMouse && !taken) ? Qt.rgba(1, 1, 1, 0.10)
                                                                      : Qt.rgba(1, 1, 1, 0.05))
                        opacity: taken ? 0.45 : 1
                        Behavior on color { ColorAnimation { duration: 120 } }

                        Column {
                            x: 12
                            width: parent.width - 24
                            anchors.verticalCenter: parent.verticalCenter

                            Text {
                                width: parent.width
                                elide: Text.ElideRight
                                text: modelData.title
                                color: "white"
                                font.pixelSize: 13
                                font.weight: Font.DemiBold
                            }
                            Text {
                                width: parent.width
                                elide: Text.ElideRight
                                text: parent.parent.taken ? "In use by " + modelData.usedBy
                                                          : modelData.subtitle
                                color: Qt.rgba(1, 1, 1, 0.55)
                                font.pixelSize: 11
                            }
                        }

                        MouseArea {
                            id: profMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            enabled: !parent.taken
                            cursorShape: Qt.PointingHandCursor
                            onClicked: win.formProfile = modelData.folder
                        }
                    }
                }
                GlassField {
                    id: manualField
                    width: parent.width
                    visible: win.profileOptions.length === 0
                    placeholderText: "Profile folder, e.g. Profile 1"
                }

                Item { width: 1; height: 6 }

                FormLabel { text: "CHAT LINK (OPTIONAL)" }
                GlassField {
                    id: urlField
                    width: parent.width
                    placeholderText: "https://claude.ai"
                    onAccepted: win.saveForm()
                }

                Item { width: 1; height: 6 }

                FormLabel { text: "COLOR" }
                Row {
                    spacing: 10

                    Repeater {
                        model: accountModel.swatches

                        delegate: Rectangle {
                            width: 28
                            height: 28
                            radius: 14
                            color: modelData
                            border.width: String(win.formColor).toLowerCase() === modelData.toLowerCase() ? 2 : 0
                            border.color: "white"

                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: win.formColor = modelData
                            }
                        }
                    }
                }

                Item {
                    width: parent.width
                    height: 16

                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        width: parent.width
                        elide: Text.ElideRight
                        text: win.formError
                        color: "#FF8A80"
                        font.pixelSize: 12
                    }
                }

                Row {
                    width: parent.width
                    spacing: 10

                    GlassButton {
                        width: (parent.width - 10) / 2
                        label: "Cancel"
                        onClicked: win.closeForm()
                    }
                    GlassButton {
                        width: (parent.width - 10) / 2
                        label: win.formEditRow < 0 ? "Add" : "Save"
                        primary: true
                        onClicked: win.saveForm()
                    }
                }
            }
        }
    }
}