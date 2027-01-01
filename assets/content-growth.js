/* Student-controlled copy only. No tracking, network requests or saved data. */
(() => {
  'use strict';
  for (const panel of document.querySelectorAll('[data-aem-growth]')) {
    const button = panel.querySelector('[data-aem-copy]');
    const field = panel.querySelector('[data-aem-copy-link]');
    const status = panel.querySelector('[data-aem-copy-status]');
    if (!button || !field || !status) continue;
    button.hidden = false;
    button.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(field.value);
        field.hidden = true;
        status.textContent = 'लिंक कॉपी हो गया।';
      } catch {
        field.hidden = false;
        field.focus();
        field.select();
        status.textContent = 'इस लिंक को चुनकर कॉपी करें।';
      }
    });
  }
})();
