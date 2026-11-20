export const THEME_STORAGE_KEY = 'astrosage-planetarium-theme';

export function readNightPreference() {
  try {
    return localStorage.getItem(THEME_STORAGE_KEY) !== 'day';
  } catch {
    return true;
  }
}

export function applyThemeScheme(night) {
  const isNight = Boolean(night);
  const scheme = isNight ? 'dark' : 'light';
  const themeColor = isNight ? '#101417' : '#eeece5';

  if (typeof document !== 'undefined') {
    document.documentElement.dataset.theme = isNight ? 'night' : 'day';
    document.querySelector('meta[name="color-scheme"]')?.setAttribute('content', scheme);
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', themeColor);
  }

  try {
    localStorage.setItem(THEME_STORAGE_KEY, isNight ? 'night' : 'day');
  } catch {}
}

export function subscribeThemeStorage(onChange) {
  if (typeof window === 'undefined') return () => {};
  const handler = (event) => {
    if (event.key === THEME_STORAGE_KEY) {
      onChange?.(event.newValue !== 'day');
    }
  };
  window.addEventListener('storage', handler);
  return () => window.removeEventListener('storage', handler);
}
