const propertyGrid = document.querySelector("#property-grid");
const searchInput = document.querySelector("#property-search");
const resultsCount = document.querySelector("#results-count");
const emptyState = document.querySelector("#empty-state");
const authDialog = document.querySelector("#auth-dialog");
const visitDialog = document.querySelector("#visit-dialog");
const dashboardDialog = document.querySelector("#dashboard-dialog");
const authForm = document.querySelector("#auth-form");
const toast = document.querySelector("#toast");
const state = {
  properties: [],
  mode: "login",
  visitPropertyId: null,
  activeTab: "favorites",
  chat: {
    socket: null,
    pollTimer: null,
    reconnectTimer: null,
    onlineUsers: [],
    selectedUser: null,
  },
  user: getStoredUser(),
};

function getStoredUser() {
  const token = localStorage.getItem("casa-clara-token");
  if (!token) return null;
  try {
    const payload = JSON.parse(atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/")));
    if (!payload.exp || payload.exp * 1000 <= Date.now()) {
      localStorage.removeItem("casa-clara-token");
      return null;
    }
    return { token, id: payload.id, role: payload.rol, email: payload.sub };
  } catch {
    localStorage.removeItem("casa-clara-token");
    return null;
  }
}

async function api(path, { method = "GET", params, body, token = state.user?.token } = {}) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params || {})) {
    if (value !== "" && value !== null && value !== undefined) query.set(key, value);
  }
  const queryString = query.toString();
  const url = queryString ? `${path}?${queryString}` : path;
  const headers = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  const response = await fetch(url, { method, headers, body });
  let data;
  try {
    data = await response.json();
  } catch {
    data = {};
  }
  if (!response.ok) {
    const detail = Array.isArray(data.detail)
      ? data.detail.map((issue) => {
        const field = (issue.loc || []).filter((part) => part !== "query" && part !== "body").join(".");
        return `${field ? `${field}: ` : ""}${issue.msg || "Dato inválido"}`;
      }).join("; ")
      : data.detail;
    throw new Error(typeof detail === "string" && detail ? detail : "Ocurrió un error. Intenta de nuevo.");
  }
  return data;
}

function formatPrice(value) {
  return new Intl.NumberFormat("es-MX", {
    style: "currency",
    currency: "MXN",
    maximumFractionDigits: 0,
  }).format(Number(value));
}

function safeText(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[character]);
}

function imageUrl(value) {
  if (!value) return "";
  if (/^(https?:)?\/\//i.test(value)) return value;
  return value.startsWith("/") ? value : `/${value}`;
}

function renderProperties() {
  const query = searchInput.value.trim().toLocaleLowerCase("es");
  const properties = state.properties.filter((property) =>
    `${property.titulo} ${property.descripcion || ""}`.toLocaleLowerCase("es").includes(query));
  resultsCount.textContent = `${properties.length} ${properties.length === 1 ? "propiedad" : "propiedades"}`;
  emptyState.classList.toggle("is-hidden", properties.length > 0);
  propertyGrid.innerHTML = properties.map((property) => {
    const image = imageUrl(property.imagen);
    const favorite = state.user?.favorites?.has(property.id);
    return `
      <article class="property-card">
        <div class="property-image">
          ${image ? `<img src="${safeText(image)}" alt="${safeText(property.titulo)}" loading="lazy" onerror="this.remove()">` : ""}
          <span class="property-tag">En venta</span>
          <button class="favorite-button ${favorite ? "is-favorite" : ""}" type="button" data-favorite="${property.id}" aria-label="${favorite ? "Quitar de favoritos" : "Guardar en favoritos"}">${favorite ? "♥" : "♡"}</button>
        </div>
        <div class="property-info">
          <div class="property-title-row">
            <h3 class="property-title">${safeText(property.titulo)}</h3>
            <span class="property-price">${formatPrice(property.precio)}</span>
          </div>
          <p class="property-description">${safeText(property.descripcion || "Un espacio listo para convertirse en tu próximo hogar.")}</p>
          <div class="property-meta">
            <span class="meta-beds">${Number(property.habitaciones) || 0} recámaras</span>
            <span class="meta-baths">${Number(property.wc) || 0} baños</span>
            <span class="meta-parking">${Number(property.estacionamientos) || 0} estacionamientos</span>
          </div>
          <button class="card-action" type="button" data-visit="${property.id}" data-title="${safeText(property.titulo)}">Agendar una visita <span aria-hidden="true">↗</span></button>
        </div>
      </article>`;
  }).join("");
}

async function loadProperties() {
  try {
    const data = await api("/propiedades", { token: null });
    state.properties = data.propiedades || [];
    renderProperties();
  } catch (error) {
    propertyGrid.innerHTML = `<p class="loading-state">${safeText(error.message)} Revisa que el backend esté iniciado.</p>`;
  }
}

function showAuth(mode = "login") {
  state.mode = mode;
  const registering = mode === "register";
  document.querySelector("#auth-title").textContent = registering ? "Crea tu cuenta" : "Inicia sesión";
  document.querySelector("#auth-copy").textContent = registering
    ? "Cuéntanos un poco de ti para empezar."
    : "Ingresa para guardar propiedades y coordinar visitas.";
  document.querySelector("#auth-submit").textContent = registering ? "Crear cuenta" : "Iniciar sesión";
  document.querySelector("#auth-switch-text").textContent = registering ? "¿Ya tienes cuenta?" : "¿Aún no tienes cuenta?";
  document.querySelector("#auth-switch").textContent = registering ? "Inicia sesión" : "Regístrate";
  document.querySelector("#name-fields").classList.toggle("is-hidden", !registering);
  document.querySelector("#register-fields").classList.toggle("is-hidden", !registering);
  document.querySelector("#auth-form [name=password]").autocomplete = registering ? "new-password" : "current-password";
  document.querySelector("#auth-form [name=nombre]").required = registering;
  document.querySelector("#auth-form [name=apellido]").required = registering;
  document.querySelector(".address-field").classList.toggle("is-hidden", document.querySelector("#auth-form [name=rol]").value !== "cliente");
  document.querySelector("#auth-message").textContent = "";
  authForm.reset();
  authDialog.showModal();
}

function updateHeader() {
  const accountButton = document.querySelector("#account-button");
  accountButton.textContent = state.user ? "Mi cuenta" : "Iniciar sesión";
  document.querySelector("#register-button").classList.toggle("is-hidden", Boolean(state.user));
  document.querySelector("#logout-button").classList.toggle("is-hidden", !state.user);
  renderOnlineContacts();
}

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("is-visible");
  window.setTimeout(() => toast.classList.remove("is-visible"), 3200);
}

function setChatConnectionStatus(message) {
  document.querySelector("#chat-connection-status").textContent = message;
}

function renderOnlineContacts() {
  const list = document.querySelector("#chat-contact-list");
  const count = document.querySelector("#chat-online-count");
  const launcherCount = document.querySelector("#chat-launcher-count");
  const onlineUsers = state.chat.onlineUsers;
  count.textContent = String(onlineUsers.length);
  launcherCount.textContent = String(onlineUsers.length);

  if (!state.user) {
    list.innerHTML = '<p class="chat-empty-list">Inicia sesión para ver quién está conectado.</p><button class="text-button chat-login-button" type="button" data-chat-login>Iniciar sesión</button>';
    return;
  }
  if (onlineUsers.length === 0) {
    list.innerHTML = '<p class="chat-empty-list">No hay otras personas conectadas en este momento.</p>';
    return;
  }
  list.innerHTML = onlineUsers.map((person) => `
    <button class="chat-contact ${state.chat.selectedUser?.id === person.id ? "is-selected" : ""}" type="button" data-chat-contact-id="${person.id}" aria-pressed="${state.chat.selectedUser?.id === person.id}">
      <span class="chat-contact-avatar" aria-hidden="true">${safeText(person.nombre.slice(0, 1).toLocaleUpperCase("es"))}</span>
      <span class="chat-contact-info"><strong>${safeText(person.nombre)}</strong><small>${safeText(person.rol)}</small></span>
    </button>`).join("");
}

async function refreshOnlineUsers() {
  if (!state.user) return;
  try {
    const data = await api("/chat/conectados");
    state.chat.onlineUsers = data.usuarios || [];
    renderOnlineContacts();
    if (state.chat.selectedUser && !state.chat.onlineUsers.some((person) => person.id === state.chat.selectedUser.id)) {
      state.chat.selectedUser = null;
      document.querySelector("#chat-thread").classList.add("is-hidden");
      document.querySelector("#chat-empty-state").classList.remove("is-hidden");
      document.querySelector("#chat-empty-state").textContent = "Esa persona se desconectó. Elige a alguien que aparezca conectado.";
    }
  } catch (error) {
    document.querySelector("#chat-contact-list").innerHTML = `<p class="chat-empty-list">${safeText(error.message)}</p>`;
    setChatConnectionStatus("No se pudo actualizar la lista");
  }
}

function renderChatMessages(messages) {
  const container = document.querySelector("#chat-messages");
  container.innerHTML = messages.map((message) => {
    const timestamp = new Date(message.fecha);
    const time = Number.isNaN(timestamp.getTime())
      ? ""
      : timestamp.toLocaleTimeString("es-MX", { hour: "2-digit", minute: "2-digit" });
    const mine = Number(message.id_remitente) === Number(state.user.id);
    return `<article class="chat-message ${mine ? "is-mine" : ""}"><p>${safeText(message.contenido)}</p><time>${safeText(time)}</time></article>`;
  }).join("");
  container.scrollTop = container.scrollHeight;
}

async function selectChatContact(userId) {
  const person = state.chat.onlineUsers.find((onlineUser) => onlineUser.id === userId);
  if (!person) return;
  state.chat.selectedUser = person;
  renderOnlineContacts();
  document.querySelector("#chat-selected-name").textContent = person.nombre;
  document.querySelector("#chat-selected-role").textContent = person.rol;
  document.querySelector("#chat-empty-state").classList.add("is-hidden");
  document.querySelector("#chat-thread").classList.remove("is-hidden");
  document.querySelector("#chat-messages").innerHTML = '<p class="chat-empty-list">Cargando conversación...</p>';
  document.querySelector("#chat-form-message").textContent = "";
  try {
    const data = await api(`/historial-chat/${person.id}`);
    if (state.chat.selectedUser?.id === person.id) renderChatMessages(data.mensajes || []);
  } catch (error) {
    document.querySelector("#chat-messages").innerHTML = `<p class="chat-empty-list">${safeText(error.message)}</p>`;
  }
}

function addChatMessage(message) {
  const container = document.querySelector("#chat-messages");
  const timestamp = new Date(message.fecha);
  const time = Number.isNaN(timestamp.getTime())
    ? ""
    : timestamp.toLocaleTimeString("es-MX", { hour: "2-digit", minute: "2-digit" });
  const mine = Number(message.id_remitente) === Number(state.user.id);
  container.insertAdjacentHTML(
    "beforeend",
    `<article class="chat-message ${mine ? "is-mine" : ""}"><p>${safeText(message.contenido)}</p><time>${safeText(time)}</time></article>`,
  );
  container.scrollTop = container.scrollHeight;
}

function handleChatMessage(event) {
  let message;
  try {
    message = JSON.parse(event.data);
  } catch {
    showToast("Se recibió un mensaje inválido.");
    return;
  }
  if (message.tipo === "error") {
    document.querySelector("#chat-form-message").textContent = message.mensaje;
    return;
  }
  const selectedId = state.chat.selectedUser?.id;
  if (message.tipo === "enviado" && Number(message.id_destinatario) === Number(selectedId)) {
    document.querySelector("#chat-form-message").textContent = "";
    addChatMessage(message);
  } else if (message.tipo === "mensaje" && Number(message.de) === Number(selectedId)) {
    addChatMessage(message);
  } else if (message.tipo === "mensaje") {
    const sender = state.chat.onlineUsers.find((person) => person.id === Number(message.de));
    showToast(sender ? `${sender.nombre} te envió un mensaje.` : "Tienes un mensaje nuevo.");
    refreshOnlineUsers();
  }
}

function connectChatSocket() {
  if (!state.user) return;
  window.clearInterval(state.chat.pollTimer);
  window.clearTimeout(state.chat.reconnectTimer);
  const token = state.user.token;
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const socket = new WebSocket(`${protocol}//${window.location.host}/ws/${state.user.id}?token=${encodeURIComponent(token)}`);
  state.chat.socket = socket;
  setChatConnectionStatus("Conectando...");

  socket.addEventListener("open", () => {
    if (state.chat.socket !== socket) return;
    setChatConnectionStatus("Conectado");
    refreshOnlineUsers();
    state.chat.pollTimer = window.setInterval(refreshOnlineUsers, 5000);
  });
  socket.addEventListener("message", handleChatMessage);
  socket.addEventListener("close", (event) => {
    if (state.chat.socket !== socket) return;
    state.chat.socket = null;
    window.clearInterval(state.chat.pollTimer);
    setChatConnectionStatus(event.code === 1008 ? "Inicia sesión nuevamente" : "Reconectando...");
    if (event.code !== 1008 && state.user?.token === token) {
      state.chat.reconnectTimer = window.setTimeout(connectChatSocket, 3000);
    }
  });
  socket.addEventListener("error", () => setChatConnectionStatus("Error de conexión"));
}

function stopChatConnection() {
  window.clearInterval(state.chat.pollTimer);
  window.clearTimeout(state.chat.reconnectTimer);
  state.chat.pollTimer = null;
  state.chat.reconnectTimer = null;
  const socket = state.chat.socket;
  state.chat.socket = null;
  if (socket) socket.close(1000, "Sesión cerrada");
  state.chat.onlineUsers = [];
  state.chat.selectedUser = null;
  document.querySelector("#chat-thread").classList.add("is-hidden");
  document.querySelector("#chat-empty-state").classList.remove("is-hidden");
  document.querySelector("#chat-empty-state").textContent = "Elige a alguien conectado para comenzar a chatear.";
  setChatConnectionStatus("Inicia sesión para conectarte");
  renderOnlineContacts();
}

function submitChatMessage(event) {
  event.preventDefault();
  const input = document.querySelector("#chat-message-input");
  const content = input.value.trim();
  const formMessage = document.querySelector("#chat-form-message");
  if (!content || !state.chat.selectedUser) return;
  if (!state.chat.socket || state.chat.socket.readyState !== WebSocket.OPEN) {
    formMessage.textContent = "Reconectando al chat. Intenta de nuevo en unos segundos.";
    return;
  }
  state.chat.socket.send(JSON.stringify({
    id_destinatario: state.chat.selectedUser.id,
    contenido: content,
  }));
  input.value = "";
  formMessage.textContent = "Enviando...";
}

async function handleAuth(event) {
  event.preventDefault();
  const form = new FormData(authForm);
  const message = document.querySelector("#auth-message");
  const params = Object.fromEntries(form.entries());
  message.textContent = "";
  try {
    if (state.mode === "register") {
      await api("/registro", { method: "POST", params, token: null });
      state.mode = "login";
      authForm.reset();
      showAuth("login");
      document.querySelector("#auth-message").textContent = "Cuenta creada. Ahora puedes iniciar sesión.";
      return;
    }
    const result = await api("/login", {
      method: "POST",
      params: { email: params.email, password: params.password },
      token: null,
    });
    const payload = JSON.parse(atob(result.access_token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/")));
    state.user = { token: result.access_token, id: payload.id, role: payload.rol, email: payload.sub, favorites: new Set() };
    localStorage.setItem("casa-clara-token", result.access_token);
    updateHeader();
    connectChatSocket();
    authDialog.close();
    renderProperties();
    showToast(`Hola, ${params.email}. ¡Qué gusto tenerte aquí!`);
  } catch (error) {
    message.textContent = error.message;
  }
}

async function toggleFavorite(propertyId) {
  if (!state.user) {
    showAuth("login");
    return;
  }
  if (state.user.role !== "cliente") {
    showToast("Los favoritos están disponibles para cuentas de cliente.");
    return;
  }
  try {
    await api(`/mis-propiedades/${propertyId}`, { method: "POST" });
    state.user.favorites = state.user.favorites || new Set();
    state.user.favorites.add(propertyId);
    renderProperties();
    showToast("Propiedad guardada en tus favoritos.");
  } catch (error) {
    showToast(error.message);
  }
}

function openVisit(propertyId, title) {
  if (!state.user) {
    showAuth("login");
    return;
  }
  if (state.user.role !== "cliente") {
    showToast("Solo las cuentas de cliente pueden agendar visitas.");
    return;
  }
  state.visitPropertyId = propertyId;
  document.querySelector("#visit-property").textContent = title;
  document.querySelector("#visit-message").textContent = "";
  const localNow = new Date(Date.now() - new Date().getTimezoneOffset() * 60000);
  document.querySelector("#visit-form [name=fecha_hora]").min = localNow.toISOString().slice(0, 16);
  visitDialog.showModal();
}

async function handleVisit(event) {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const message = document.querySelector("#visit-message");
  const localDate = new Date(form.get("fecha_hora"));
  try {
    const fechaHora = localDate.toISOString();
    await api(`/visitas/${state.visitPropertyId}`, {
      method: "POST",
      params: { fecha_hora: fechaHora, notas: form.get("notas") },
    });
    visitDialog.close();
    event.currentTarget.reset();
    showToast("Tu solicitud de visita quedó agendada.");
  } catch (error) {
    message.textContent = error.message;
  }
}

async function showDashboard(tab = "favorites") {
  if (!state.user) {
    showAuth("login");
    return;
  }
  state.activeTab = tab;
  const seller = state.user.role === "vendedor";
  document.querySelector('[data-tab="favorites"]').classList.toggle("is-hidden", seller);
  document.querySelector('[data-tab="publish"]').classList.toggle("is-hidden", !seller);
  if (seller && tab === "favorites") tab = "publish";
  setDashboardTab(tab);
  dashboardDialog.showModal();
  await loadDashboardTab(tab);
}

function setDashboardTab(tab) {
  state.activeTab = tab;
  document.querySelector("#dashboard-title").textContent = tab === "appointments"
    ? "Mis visitas" : tab === "publish" ? "Publicar propiedad" : "Mis favoritos";
  document.querySelectorAll(".tab-button").forEach((button) => {
    button.classList.toggle("is-active", button.dataset.tab === tab);
  });
}

async function loadDashboardTab(tab) {
  const content = document.querySelector("#dashboard-content");
  content.innerHTML = '<p class="loading-state">Cargando...</p>';
  if (tab === "publish") {
    content.innerHTML = `
      <form class="publish-form" id="publish-form">
        <label>Título<input name="titulo" maxlength="45" required></label>
        <div class="form-grid">
          <label>Precio (MXN)<input name="precio" type="number" min="1" step="0.01" required></label>
          <label>Habitaciones<input name="habitaciones" type="number" min="0" required></label>
          <label>Baños<input name="banos" type="number" min="0" required></label>
          <label>Estacionamientos<input name="estacionamientos" type="number" min="0" required></label>
        </div>
        <label>Descripción<textarea name="descripcion" maxlength="250" rows="3"></textarea></label>
        <label>Imagen desde tu dispositivo <span class="optional">(opcional)</span><input name="imagen" type="file" accept="image/*"><span class="optional" id="image-selection">Elige una imagen desde tu computadora.</span></label>
        <p class="form-message" id="publish-message" role="status"></p>
        <button class="button button-dark" type="submit">Publicar propiedad</button>
      </form>`;
    return;
  }
  try {
    const data = await api(tab === "appointments" ? "/mis-citas" : "/mis-favoritos");
    const items = tab === "appointments" ? data.citas || [] : data.favoritos || [];
    if (tab === "favorites") {
      state.user.favorites = new Set(items.map((item) => item.propiedad_id));
      renderProperties();
    }
    if (items.length === 0) {
      content.innerHTML = `<p class="dashboard-empty">${tab === "appointments" ? "Todavía no tienes visitas agendadas." : "Aún no guardas propiedades. Explora y marca tus favoritas."}</p>`;
      return;
    }
    content.innerHTML = `<div class="dashboard-list">${items.map((item) => tab === "appointments"
      ? `<article class="dashboard-item appointment-item"><div class="appointment-details"><h3>${safeText(item.titulo)}</h3><p>${safeText(item.cliente)} · ${safeText(new Date(item.fecha).toLocaleString("es-MX", { dateStyle: "medium", timeStyle: "short" }))}</p><p>Estado: <span class="appointment-status status-${safeText(item.estado)}">${safeText(item.estado)}</span>${item.notas ? ` · ${safeText(item.notas)}` : ""}</p></div><div class="appointment-actions">${getAppointmentActions(item)}</div></article>`
      : `<article class="dashboard-item"><div><h3>${safeText(item.titulo)}</h3><p>${formatPrice(item.precio)}</p></div></article>`).join("")}</div>`;
  } catch (error) {
    content.innerHTML = `<p class="dashboard-empty">${safeText(error.message)}</p>`;
  }
}

function getAppointmentActions(appointment) {
  if (state.user.role === "vendedor" && appointment.estado === "pendiente") {
    return `
      <button class="button button-dark" type="button" data-appointment-id="${appointment.id_visita}" data-appointment-state="confirmada">Confirmar</button>
      <button class="button button-reject" type="button" data-appointment-id="${appointment.id_visita}" data-appointment-state="rechazada">Rechazar</button>`;
  }
  if (state.user.role === "cliente" && appointment.estado === "confirmada") {
    return `<button class="button button-reject" type="button" data-appointment-id="${appointment.id_visita}" data-appointment-state="cancelada">Cancelar cita</button>`;
  }
  return "";
}

async function updateAppointment(appointmentId, status, button) {
  button.disabled = true;
  try {
    await api(`/visitas/${appointmentId}/estado`, {
      method: "PATCH",
      params: { estado: status },
    });
    showToast(status === "confirmada" ? "La cita quedó confirmada."
      : status === "rechazada" ? "La cita fue rechazada."
        : "La cita confirmada fue cancelada.");
    await loadDashboardTab("appointments");
  } catch (error) {
    button.disabled = false;
    showToast(error.message);
  }
}

async function publishProperty(formElement) {
  const form = new FormData(formElement);
  const image = form.get("imagen");
  const values = Object.fromEntries([...form.entries()].filter(([key]) => key !== "imagen"));
  const message = document.querySelector("#publish-message");
  const submitButton = formElement.querySelector('button[type="submit"]');
  if (image instanceof File && image.size > 0 && !image.type.startsWith("image/")) {
    message.textContent = "Selecciona un archivo de imagen válido.";
    return;
  }
  submitButton.disabled = true;
  message.textContent = "Guardando propiedad...";
  try {
    const created = await api("/registro_propiedades", { method: "POST", params: values });
    if (image instanceof File && image.size > 0) {
      const upload = new FormData();
      upload.append("archivo", image);
      try {
        await api(`/propiedades/${created.id}/imagen`, {
          method: "POST",
          body: upload,
        });
      } catch (error) {
        dashboardDialog.close();
        await loadProperties();
        showToast(`La propiedad se guardó, pero no se pudo cargar la imagen: ${error.message}`);
        return;
      }
    }
    showToast("Tu propiedad se publicó correctamente.");
    dashboardDialog.close();
    await loadProperties();
  } catch (error) {
    message.textContent = error.message;
  } finally {
    if (submitButton.isConnected) submitButton.disabled = false;
  }
}

document.querySelector("#dashboard-content").addEventListener("change", (event) => {
  if (event.target.name === "imagen") {
    const file = event.target.files?.[0];
    document.querySelector("#image-selection").textContent = file
      ? `${file.name} · ${(file.size / (1024 * 1024)).toFixed(2)} MB`
      : "Elige una imagen desde tu computadora.";
  }
});
document.querySelector("#dashboard-content").addEventListener("click", (event) => {
  const button = event.target.closest("[data-appointment-id]");
  if (button) {
    updateAppointment(
      Number(button.dataset.appointmentId),
      button.dataset.appointmentState,
      button,
    );
  }
});

document.querySelector("#account-button").addEventListener("click", () => {
  if (state.user) showDashboard(state.user.role === "vendedor" ? "publish" : "favorites");
  else showAuth("login");
});
document.querySelector("#register-button").addEventListener("click", () => showAuth("register"));
document.querySelector("#logout-button").addEventListener("click", () => {
  localStorage.removeItem("casa-clara-token");
  state.user = null;
  stopChatConnection();
  updateHeader();
  renderProperties();
  showToast("Sesión cerrada.");
});
document.querySelector("#auth-switch").addEventListener("click", () => showAuth(state.mode === "login" ? "register" : "login"));
document.querySelector("#auth-form [name=rol]").addEventListener("change", (event) => {
  document.querySelector(".address-field").classList.toggle("is-hidden", event.target.value !== "cliente");
});
document.querySelector("#auth-form [name=rol]").addEventListener("change", (event) => {
  document.querySelector(".address-field input").required = false;
});
document.querySelectorAll(".dialog-close").forEach((button) => button.addEventListener("click", () => button.closest("dialog").close()));
authForm.addEventListener("submit", handleAuth);
document.querySelector("#visit-form").addEventListener("submit", handleVisit);
searchInput.addEventListener("input", renderProperties);
propertyGrid.addEventListener("click", (event) => {
  const favoriteButton = event.target.closest("[data-favorite]");
  const visitButton = event.target.closest("[data-visit]");
  if (favoriteButton) toggleFavorite(Number(favoriteButton.dataset.favorite));
  if (visitButton) openVisit(Number(visitButton.dataset.visit), visitButton.dataset.title);
});
document.querySelector("#dashboard-tabs").addEventListener("click", (event) => {
  const button = event.target.closest("[data-tab]");
  if (button && !button.classList.contains("is-hidden")) {
    setDashboardTab(button.dataset.tab);
    loadDashboardTab(button.dataset.tab);
  }
});
document.querySelector("#dashboard-content").addEventListener("submit", (event) => {
  if (event.target.id === "publish-form") {
    event.preventDefault();
    publishProperty(event.target);
  }
});
document.querySelector("#chat-launcher").addEventListener("click", () => {
  const panel = document.querySelector("#chat-panel");
  const isOpen = panel.classList.toggle("is-open");
  panel.setAttribute("aria-hidden", String(!isOpen));
  document.querySelector("#chat-launcher").setAttribute("aria-expanded", String(isOpen));
  if (!isOpen) return;
  if (state.user) refreshOnlineUsers();
  else renderOnlineContacts();
});
document.querySelector("#chat-close").addEventListener("click", () => {
  document.querySelector("#chat-panel").classList.remove("is-open");
  document.querySelector("#chat-panel").setAttribute("aria-hidden", "true");
  document.querySelector("#chat-launcher").setAttribute("aria-expanded", "false");
});
document.querySelector("#chat-contact-list").addEventListener("click", (event) => {
  if (event.target.closest("[data-chat-login]")) {
    showAuth("login");
    return;
  }
  const contact = event.target.closest("[data-chat-contact-id]");
  if (contact) selectChatContact(Number(contact.dataset.chatContactId));
});
document.querySelector("#chat-form").addEventListener("submit", submitChatMessage);
document.querySelector("#account-button").setAttribute("aria-haspopup", "dialog");
updateHeader();
if (state.user) connectChatSocket();
loadProperties();
