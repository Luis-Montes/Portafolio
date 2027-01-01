from fastapi import WebSocket, WebSocketDisconnect

class ConnectionManager:
    def __init__(self):
        self.conexiones_activas: dict[int, WebSocket] = {}

    async def conectar(self, id_usuario: int, websocket: WebSocket):
        anterior = self.conexiones_activas.get(id_usuario)
        if anterior is not None:
            await anterior.close(code=1000, reason="Nueva conexión abierta")
        await websocket.accept()
        self.conexiones_activas[id_usuario] = websocket

    def desconectar(self, id_usuario: int, websocket: WebSocket):
        if self.conexiones_activas.get(id_usuario) is websocket:
            del self.conexiones_activas[id_usuario]

    def usuarios_conectados(self) -> set[int]:
        return set(self.conexiones_activas)

    async def enviar_mensaje_privado(self, mensaje: dict, id_destinatario: int) -> bool:
        websocket_destino = self.conexiones_activas.get(id_destinatario)
        if websocket_destino is None:
            return False
        try:
            await websocket_destino.send_json(mensaje)
        except (WebSocketDisconnect, OSError, RuntimeError):
            self.desconectar(id_destinatario, websocket_destino)
            return False
        return True