// Load before paint. Only an explicit color choice travels between the two sites.
(() => {
  const root = document.documentElement;
  const system = window.matchMedia('(prefers-color-scheme: dark)');
  const key = 'rv-lab-theme';
  const shared = ['russvaccaro.com', 'lab.russvaccaro.com'].includes(location.hostname);
  let preference;
  let button;

  function render() {
    const theme = preference || (system.matches ? 'dark' : 'light');
    root.dataset.theme = theme;
    if (button) {
      const next = theme === 'light' ? 'Dark' : 'Light';
      button.textContent = next;
      button.setAttribute('aria-label', next + ' theme');
      button.hidden = false;
    }
  }

  function read() {
    let value;
    try {
      if (shared) value = document.cookie.match(/(?:^|;\s*)rv-theme=(dark|light)(?:;|$)/)?.[1];
    } catch { /* Cookies may be blocked. */ }
    try { value ||= localStorage.getItem(key); } catch { /* Use system preference. */ }
    preference = value === 'dark' || value === 'light' ? value : undefined;
    render();
  }

  read();
  system.addEventListener('change', render);
  window.addEventListener('pageshow', event => { if (event.persisted) read(); });
  document.addEventListener('DOMContentLoaded', () => {
    button = document.querySelector('.theme-toggle');
    if (!button) return;
    render();
    button.addEventListener('click', () => {
      preference = root.dataset.theme === 'dark' ? 'light' : 'dark';
      render();
      try { localStorage.setItem(key, preference); } catch { /* This page still works. */ }
      if (shared) {
        try {
          document.cookie = 'rv-theme=' + preference + '; Domain=russvaccaro.com; Path=/; Max-Age=31536000; SameSite=Lax; Secure';
        } catch { /* Use the per-site fallback. */ }
      }
    });
  });
})();
