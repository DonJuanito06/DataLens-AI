// Variable global para almacenar el token de identidad de Google (JWT)
let tokenUsuario = null;

/**
 * 1. Inicialización Robusta del Botón de Google
 * Se ejecuta cuando todo el árbol HTML y fuentes asíncronas se acoplan.
 * Esto soluciona el error de que no cargaba el botón en 'Inicio' y 'Nosotros'.
 */
function inicializarGoogleBoton() {
    const contenedorBtn = document.getElementById("googleBtn");
    
    // Verificamos si el contenedor existe en el HTML de la pestaña actual antes de pintar
    if (contenedorBtn && typeof google !== 'undefined') {
        google.accounts.id.initialize({
            // Reemplaza esta cadena con tu Client ID real de Google Cloud Console
            client_id: "472476131589-o4vo6s5virms0073lga9ek9bg4h63tgs.apps.googleusercontent.com", 
            callback: manejarLogueoGoogle
        });

        google.accounts.id.renderButton(
            contenedorBtn,
            { theme: "outline", size: "medium", text: "signin_with" }
        );
    }

    // Comprobar si ya había una sesión activa guardada en el navegador al cambiar de pestaña
    const tokenGuardado = localStorage.getItem("token_datalens");
    if (tokenGuardado) {
        // Un pequeño delay para asegurar que el DOM esté completamente mapeado
        setTimeout(() => {
            reconstruirInterfazUsuario(tokenGuardado);
        }, 300);
    }
}

// Escuchamos el evento de carga completa de la ventana
window.addEventListener('load', inicializarGoogleBoton);


/**
 * 2. Manejo del Logueo y Transformación Dinámica de la Navbar
 * Reemplaza el botón de "Acceder con Google" por la foto de perfil del estudiante/usuario.
 */
function manejarLogueoGoogle(response) {
    tokenUsuario = response.credential;
    console.log("¡Usuario autenticado con éxito ante Google!");
    
    // Guardar en el almacenamiento local para persistencia entre pestañas
    localStorage.setItem("token_datalens", tokenUsuario);
    
    // Cambiar la vista de la Navbar de forma inmediata
    reconstruirInterfazUsuario(tokenUsuario);
    alert("Sesión iniciada correctamente.");
}

/**
 * Función auxiliar para decodificar el token JWT y pintar el Avatar
 */
function reconstruirInterfazUsuario(token) {
    tokenUsuario = token;
    try {
        // Validamos que la librería jwt_decode esté cargada en el HTML
        if (typeof jwt_decode !== 'undefined') {
            const datosUsuario = jwt_decode(token);
            
            const nombre = datosUsuario.name;
            const fotoUrl = datosUsuario.picture;
            
            const botonGoogle = document.getElementById("googleBtn");
            const contenedorPerfil = document.getElementById("usuarioContenedor");
            const avatarImg = document.getElementById("usuarioFoto");
            const nombreTxt = document.getElementById("usuarioNombre");

            // Ocultar botón oficial e inyectar el diseño personalizado del perfil
            if (botonGoogle) botonGoogle.style.display = "none";
            
            if (contenedorPerfil && avatarImg && nombreTxt) {
                avatarImg.src = fotoUrl;
                nombreTxt.textContent = nombre.split(" ")[0]; // Extrae solo el primer nombre
                contenedorPerfil.style.display = "flex"; // Lo hace visible en la Navbar
            }
        }
    } catch (error) {
        console.error("Error al procesar el perfil del usuario:", error);
        // Si el token es corrupto o expiró, limpiamos el almacenamiento
        localStorage.removeItem("token_datalens");
    }
}

/**
 * Función encargada de redirigir al usuario al dar clic en su foto de perfil
 */
function redirigirPerfil() {
    // Te redirige a la vista de perfil para gestionar análisis futuros
    window.location.href = "perfil.html"; 
}


/**
 * 3. Procesamiento y Envío Seguro del Archivo Excel al Backend
 */
// Verificamos si el botón de subida existe (solo está en personas.html y economia.html)
const uploadBtn = document.getElementById('uploadBtn');
if (uploadBtn) {
    uploadBtn.addEventListener('click', async function () {
        const fileInput = document.getElementById('excelFile');
        const resultArea = document.getElementById('resultArea');
        const btnContext = this;

        // Validar que el archivo haya sido seleccionado
        if (!fileInput.files || fileInput.files.length === 0) {
            alert("Por favor, selecciona un archivo Excel primero.");
            return;
        }

        const file = fileInput.files[0];
        const esEconomia = btnContext.classList.contains('btn-finance');
        const tipoAnalisis = esEconomia ? "financiero" : "poblacional";
        const color = esEconomia ? 'var(--green-mid)' : 'var(--blue-mid)';

        // Estado visual de carga (Spinner activo)
        resultArea.innerHTML = `
            <div class=\"loading-state\">
                <div class=\"spinner\" style=\"border-top-color: ${color}\"></div>
                <p>Iniciando análisis <strong>${tipoAnalisis}</strong>…</p>\n                <p style=\"font-size:0.8rem;opacity:0.6\">Procesando datos con IA</p>
            </div>
        `;

        btnContext.disabled = true;
        const originalText = btnContext.innerText;
        btnContext.innerText = "Analizando…";

        const formData = new FormData();
        formData.append('file', file);
        formData.append('contexto', tipoAnalisis);

        // Configurar cabeceras HTTP de forma dinámica
        const headers = {};
        if (tokenUsuario) {
            // Adjuntamos de forma invisible el token Bearer para pasar el filtro de Flask
            headers['Authorization'] = `Bearer ${tokenUsuario}`;
        }

        try {
            // Cambiado a ruta relativa para que funcione tanto en local como en Azure
            const response = await fetch('/analizar', {
                method: 'POST',
                headers: headers, // <-- Cabeceras de seguridad inyectadas
                body: formData
            });

            const data = await response.json();

            if (response.ok) {
                // Renderizar el reporte limpio en pantalla devuelto por Gemini
                resultArea.innerHTML = `
                    <div class=\"result-inner\">
                        <h2>Reporte ${tipoAnalisis.charAt(0).toUpperCase() + tipoAnalisis.slice(1)}</h2>
                        <div class=\"content\" style=\"white-space: pre-wrap;\">${data.analysis}</div>
                    </div>
                `;
            } else {
                // Captura el bloqueo 401 del backend si el usuario no tiene sesión activa
                resultArea.innerHTML = `
                    <div class=\"result-inner\">
                        <p style=\"color:#dc2626;font-size:0.9rem;font-weight:600;\">⚠ Error en el servidor: ${data.error}</p>
                    </div>`;
            }

        } catch (error) {
            resultArea.innerHTML = `
                <div class=\"result-inner\">
                    <p style=\"color:#dc2626;font-weight:600;margin-bottom:0.5rem;\">Error de conexión</p>\n                    <p style=\"font-size:0.875rem;color:var(--ink-muted)\">No se pudo contactar con el servidor de Python.<br>\n                    Verifica que la terminal esté corriendo en <code style=\"background:#f3f4f6;padding:2px 6px;border-radius:4px;\">http://127.0.0.1:5000</code>.</p>
                </div>`;
        } finally {
            // Restaurar el botón a su estado original
            btnContext.disabled = false;
            btnContext.innerText = originalText;
        }
    });
}