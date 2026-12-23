from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        # diccionario que guarda el uduario y el objeto websocket
        self.conexiones_activas: dict[int, WebSocket] = {}

    # Cuando un usuario entra al chat, aceptamos la llamada y lo agregamos al diccionario
    async def conectar(self, id_usuario: int, websocket: WebSocket):
        await websocket.accept()
        self.conexiones_activas[id_usuario] = websocket

    # Borramos el diccionario si se pierde la conexion por internet o cierre de pestaña
    def desconectar(self, id_usuario: int):
        if id_usuario in self.conexiones_activas:
            del self.conexiones_activas[id_usuario]

    # envia un mensaje privado a un destinatario si esta conectado
    async def enviar_mensaje_privado(self, mensaje: dict, id_destinatario: int):
        if id_destinatario in self.conexiones_activas:
            websocket_destino = self.conexiones_activas[id_destinatario]
            await websocket_destino.send_json(mensaje)