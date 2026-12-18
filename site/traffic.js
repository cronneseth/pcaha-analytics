// Only fixed event labels. Never transmit page URLs, form fields or cookies.
(() => {
  if (navigator.globalPrivacyControl || navigator.doNotTrack === '1') return;
  const events = new Set(['share','preview','signup','confirmed']);
  function count(event) {
    if (!events.has(event)) return;
    fetch('/metrics/' + event + '.txt', {
      credentials: 'omit', referrerPolicy: 'no-referrer', cache: 'no-store', keepalive: true
    }).catch(() => {});
  }
  window.rrCount = count;
  if (document.currentScript?.dataset.confirmed === 'yes') count('confirmed');
  document.addEventListener('click', event => {
    const target = event.target.closest('a,button');
    if (!target) return;
    if (target.hostname === 'api.whatsapp.com' ||
        ['sendcard','wateam'].includes(target.dataset.act)) count('share');
    if (target.pathname?.startsWith('/email-preview/')) count('preview');
  }, true);
})();
