// These small forms save synchronously so even the last keystroke survives navigation.
export function localDraft(key: string, status: HTMLElement) {
  function report(message: string, error = false) {
    if (status.textContent !== message) status.textContent = message;
    status.toggleAttribute('data-error', error);
  }
  return {
    restore(apply: (value: unknown) => void) {
      try {
        const raw = localStorage.getItem(key);
        if (raw === null) return;
        apply(JSON.parse(raw));
        report('Saved in this browser');
      } catch {
        report('Could not load the saved draft. Export your work before leaving.', true);
      }
    },
    save(value: object) {
      try {
        localStorage.setItem(key, JSON.stringify(value));
        report('Saved in this browser');
      } catch {
        report('Not saved. Copy or download your work before leaving.', true);
      }
    },
    clear() {
      try {
        localStorage.removeItem(key);
        report('Draft cleared');
        return true;
      } catch {
        report('Could not clear browser storage. A previous draft may return on reload.', true);
        return false;
      }
    },
  };
}

export function downloadMarkdown(text: string, filename: string) {
  const anchor = document.createElement('a');
  try {
    anchor.download = filename;
    anchor.href = URL.createObjectURL(new Blob([text], { type: 'text/markdown;charset=utf-8' }));
    document.body.append(anchor);
    anchor.click();
    return true;
  } catch {
    return false;
  } finally {
    anchor.remove();
    if (anchor.href) window.setTimeout(() => URL.revokeObjectURL(anchor.href), 1000);
  }
}
