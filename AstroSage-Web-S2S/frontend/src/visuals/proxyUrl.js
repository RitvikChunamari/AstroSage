const WIKIMEDIA_HOSTS = new Set(['upload.wikimedia.org', 'thumb.wikimedia.org']);
const PROXY_HOSTS = new Set([
  'images-assets.nasa.gov',
  'upload.wikimedia.org',
  'thumb.wikimedia.org',
  'www.isro.gov.in',
]);

export function getUrlHostname(url) {
  if (!url || typeof url !== 'string' || !url.startsWith('https://')) return '';
  try {
    return new URL(url).hostname.toLowerCase();
  } catch {
    return '';
  }
}

export function shouldStartProxied(url) {
  return WIKIMEDIA_HOSTS.has(getUrlHostname(url));
}

export function canProxyHttpsUrl(url) {
  return PROXY_HOSTS.has(getUrlHostname(url));
}

export function resolveApiUrl(path, locationLike) {
  const loc = locationLike || (typeof window !== 'undefined' ? window.location : null);
  const apiOrigin = loc?.port === '5173' ? 'http://127.0.0.1:8000' : '';
  return `${apiOrigin}${path}`;
}

export function buildProxySrc(url, locationLike) {
  return resolveApiUrl(`/api/visual/proxy?url=${encodeURIComponent(url)}`, locationLike);
}

export function resolveVisualSrc(rawUrl, useProxy = false, locationLike) {
  if (!rawUrl) return '';
  if (useProxy && rawUrl.startsWith('https://') && canProxyHttpsUrl(rawUrl)) {
    return buildProxySrc(rawUrl, locationLike);
  }
  return rawUrl;
}
