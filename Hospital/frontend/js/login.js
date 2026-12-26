document.getElementById('btn-login').addEventListener('click', async () => {
    const email = document.getElementById("email").value;
    const password = document.getElementById("password").value;
    const textoError = document.getElementById("error-login");

    const params = new URLSearchParams({ email: email, password: password });

    const respuesta = await fetch("http://127.0.0.1:8000/login?" + params, {
        method: "POST"
    });


    const datos = await respuesta.json();

    if (respuesta.ok) {
        localStorage.setItem("token", datos.access_token);

        window.location.href = "inicio.html";
    } else {
        textoError.innerText = datos.detail || "Error al iniciar sesión";
    }
});