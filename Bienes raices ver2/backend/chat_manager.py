from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        self.conexiones_activas: dict[int, WebSocket] = {}

    async def conectar(self, id_usuario: int, websocket: WebSocket):
        await websocket.accept()
        self.conexiones_activas[id_usuario] = websocket

    def desconectar(self, id_usuario: int):
        if id_usuario in self.conexiones_activas:
            del self.conexiones_activas[id_usuario]

    async def enviar_mensaje_privado(self, mensaje: dict, id_destinatario: int):
        if id_destinatario in self.conexiones_activas:
            websocket_destino = self.conexiones_activas[id_destinatario]
            await websocket_destino.send_json(mensaje)