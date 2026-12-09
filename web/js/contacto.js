// Contacto: el botón «Copiar» copia el correo, para quien no tiene un programa de correo configurado.
// Solo aparece si el navegador deja copiar; sin JS queda el enlace mailto.
const boton = document.querySelector('[data-copiar]');
if (boton && navigator.clipboard) {
  boton.hidden = false;
  let vuelta;
  boton.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(boton.dataset.copiar);
      boton.textContent = 'Copiado';
    } catch {
      boton.textContent = 'No se ha podido copiar';
    }
    clearTimeout(vuelta);
    vuelta = setTimeout(() => (boton.textContent = 'Copiar'), 2200);
  });
}
