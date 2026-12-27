// 1. Guardia de seguridad: Si no hay token, regresamos al login
const token = localStorage.getItem("token");
if (!token) {
    window.location.href = "login.html";
}

// 2. Cargamos los módulos reutilizables
async function cargarInterfaz() {
    // --- Header ---
    const respHeader = await fetch("modulos/header.html");
    document.getElementById("contenedor-header").innerHTML = await respHeader.text();

    // Mostramos correo y rol decodificando el Token JWT
    const datosToken = JSON.parse(atob(token.split(".")[1]));
    document.getElementById("info-usuario").innerText = `${datosToken.sub} (${datosToken.rol})`;

    // Botón Salir
    document.getElementById("btn-salir").addEventListener("click", () => {
        localStorage.removeItem("token");
        window.location.href = "login.html";
    });

    // --- Menú Lateral ---
    const respMenu = await fetch("modulos/menu_lateral.html");
    document.getElementById("contenedor-menu").innerHTML = await respMenu.text();

    // 3. Escuchamos el clic en "Mis Citas" (adentro de cargarInterfaz, porque el menú ya existe)
    document.getElementById("nav-citas").addEventListener("click", cargarMisCitas);

    document.getElementById("nav-chat").addEventListener("click", abrirVistaChat);

}

// 4. Función que consulta tu API protegida GET /mis-citas enviando el Token JWT
async function cargarMisCitas() {
    const area = document.getElementById("contenido-dinamico");
    area.innerHTML = "<h2>📅 Mis Citas</h2><p>Cargando citas...</p>";

    const respuesta = await fetch("/mis-citas", {
        method: "GET",
        headers: {
            "Authorization": "Bearer " + token
        }
    });


    const datos = await respuesta.json();

    if (respuesta.ok) {
        let html = "<h2>📅 Mis Citas</h2><br>";
        if (datos.citas.length === 0) {
            html += "<p>No tienes citas registradas.</p>";
        } else {
            datos.citas.forEach(c => {
                html += `
                    <div style="background: white; padding: 1rem; margin-bottom: 1rem; border-radius: 8px; box-shadow: 0 2px 5px rgba(0,0,0,0.05);">
                        <strong>Paciente:</strong> ${c.paciente} | <strong>Doctor:</strong> ${c.doctor}<br>
                        <strong>Fecha:</strong> ${c.fecha_hora} | <strong>Motivo:</strong> ${c.motivo}<br>
                        <strong>Estado:</strong> ${c.estado}
                    </div>
                `;
            });
        }
        area.innerHTML = html;
    } else {
        area.innerHTML = `<p class="error">Error: ${datos.detail}</p>`;
    }
}

let ws = null;

function abrirVistaChat() {
    const area = document.getElementById("contenido-dinamico");
    const datosToken = JSON.parse(atob(token.split(".")[1]));
    const miId = datosToken.id;

    // Dibujamos la interfaz del chat en el panel derecho
    area.innerHTML = `
        <h2>💬 Chat Médico en Tiempo Real</h2>
        <p style="margin-bottom: 1rem;">Conectado como ID: <strong>${miId}</strong> (${datosToken.sub})</p>

        <div style="margin-bottom: 1rem;">
            <input type="number" id="chat-destinatario" placeholder="ID del Doctor o Paciente" style="padding: 0.5rem; border-radius: 6px; border: 1px solid #cbd5e1;">
            <button id="btn-cargar-historial" style="padding: 0.5rem 1rem; background: #0284c7; color: white; border: none; border-radius: 6px; cursor: pointer;">Abrir Conversación</button>
        </div>

        <div id="caja-mensajes" style="background: white; border: 1px solid #cbd5e1; height: 300px; overflow-y: auto; padding: 1rem; border-radius: 8px; margin-bottom: 1rem;">
            <p style="color: #94a3b8;">Escribe el ID de la otra persona y presiona "Abrir Conversación".</p>
        </div>

        <div style="display: flex; gap: 0.5rem;">
            <input type="text" id="input-mensaje" placeholder="Escribe un mensaje..." style="flex: 1; padding: 0.7rem; border-radius: 6px; border: 1px solid #cbd5e1;">
            <button id="btn-enviar-msg" style="padding: 0.7rem 1.5rem; background: #16a34a; color: white; border: none; border-radius: 6px; cursor: pointer;">Enviar</button>
        </div>
    `;

    // Conectamos el WebSocket usando tu ID sacado del Token JWT
    const protocolo = window.location.protocol === "https:" ? "wss:" : "ws:";
    ws = new WebSocket(`${protocolo}//${window.location.host}/ws/${miId}`);

    ws.onmessage = (evento) => {
        const msg = JSON.parse(evento.data);
        const caja = document.getElementById("caja-mensajes");
        caja.innerHTML += `<p style="margin-bottom: 0.5rem;"><strong>Usuario ${msg.de}:</strong> ${msg.contenido}</p>`;
        caja.scrollTop = caja.scrollHeight;
    };

    // Activamos los botones
    document.getElementById("btn-cargar-historial").addEventListener("click", cargarHistorialChat);
    document.getElementById("btn-enviar-msg").addEventListener("click", enviarMensajeChat);
}

async function cargarHistorialChat() {
    const otroId = document.getElementById("chat-destinatario").value;
    if (!otroId) return alert("Ingresa el ID de la otra persona");

    const caja = document.getElementById("caja-mensajes");
    caja.innerHTML = "<p>Cargando historial...</p>";

    // Llamamos a tu ruta protegida GET /historial-chat/{id_otro_usuario}
    const resp = await fetch(`/historial-chat/${otroId}`, {
        headers: { "Authorization": "Bearer " + token }
    });
    const datos = await resp.json();

    caja.innerHTML = "";
    if (resp.ok && datos.mensajes) {
        datos.mensajes.forEach(m => {
            caja.innerHTML += `<p style="margin-bottom: 0.5rem;"><strong>${m.de}:</strong> ${m.contenido}</p>`;
        });
        caja.scrollTop = caja.scrollHeight;
    }
}

function enviarMensajeChat() {
    const otroId = parseInt(document.getElementById("chat-destinatario").value);
    const input = document.getElementById("input-mensaje");
    if (!otroId || !input.value.trim()) return;

    ws.send(JSON.stringify({
        id_destinatario: otroId,
        contenido: input.value
    }));

    const caja = document.getElementById("caja-mensajes");
    caja.innerHTML += `<p style="margin-bottom: 0.5rem; color: #0284c7;"><strong>Tú:</strong> ${input.value}</p>`;
    caja.scrollTop = caja.scrollHeight;
    input.value = "";
}


cargarInterfaz();
