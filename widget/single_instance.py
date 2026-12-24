from PySide6.QtNetwork import QLocalServer, QLocalSocket

SERVER_NAME = "ClaudeTimerHub.single-instance"


def notify_running_instance():
    socket = QLocalSocket()
    socket.connectToServer(SERVER_NAME)
    if not socket.waitForConnected(300):
        return False
    socket.write(b"show")
    socket.flush()
    socket.waitForBytesWritten(300)
    socket.disconnectFromServer()
    return True


def start_server(on_show):
    QLocalServer.removeServer(SERVER_NAME)
    server = QLocalServer()
    if not server.listen(SERVER_NAME):
        return None

    def on_connection():
        while server.hasPendingConnections():
            client = server.nextPendingConnection()

            def on_ready(client=client):
                client.readAll()
                on_show()

            client.readyRead.connect(on_ready)
            client.disconnected.connect(client.deleteLater)

    server.newConnection.connect(on_connection)
    return server