import React, { useState, useEffect, useRef } from 'react';
import { Expand, X, ArrowUpRight, ExternalLink } from 'lucide-react';
import {
  shouldStartProxied,
  canProxyHttpsUrl,
  resolveVisualSrc,
} from '../visuals/proxyUrl';

const DEFAULT_VISUAL = {
  title: 'Cosmic Cliffs', target: 'NGC 3324', agency: 'NASA / ESA / CSA',
  observatory: 'James Webb Space Telescope', distance: '7,600 light-years',
  caption: 'A landscape of gas and dust at the edge of a stellar nursery. Webb’s infrared view reveals stars taking shape within the Carina Nebula.',
  image_url: '/space-bg.jpg',
  source_url: 'https://science.nasa.gov/asset/webb/cosmic-cliffs-in-the-carina-nebula-nircam-image/'
};

export default function ObservatoryViewport({ visual, streamingText, onExplore, connected }) {
  const current = visual || DEFAULT_VISUAL;
  const rawUrl = current.image_url || '';
  const initialProxy = shouldStartProxied(rawUrl);

  const [loadState, setLoadState] = useState(() => ({
    url: rawUrl,
    status: rawUrl ? 'loading' : 'error',
    useProxy: initialProxy,
    proxyTried: initialProxy,
  }));

  const dialogRef = useRef(null);
  const expandRef = useRef(null);
  const stageImgRef = useRef(null);

  useEffect(() => {
    const startProxied = shouldStartProxied(rawUrl);
    setLoadState({
      url: rawUrl,
      status: rawUrl ? 'loading' : 'error',
      useProxy: startProxied,
      proxyTried: startProxied,
    });
  }, [rawUrl]);

  const synced = loadState.url === rawUrl;
  const imageState = synced ? loadState.status : (rawUrl ? 'loading' : 'error');
  const useProxy = synced ? loadState.useProxy : initialProxy;

  const resolvedSrc = resolveVisualSrc(rawUrl, useProxy);

  useEffect(() => {
    const img = stageImgRef.current;
    if (rawUrl && img && img.complete && img.naturalWidth > 0) {
      setLoadState((prev) => (prev.url === rawUrl ? { ...prev, status: 'ready' } : prev));
    }
  }, [rawUrl, resolvedSrc]);

  const handleImageLoad = () => {
    setLoadState((prev) => (prev.url === rawUrl ? { ...prev, status: 'ready' } : prev));
  };

  const handleImageError = (failedViaProxy) => {
    if (!rawUrl) return;
    setLoadState((prev) => {
      if (prev.url !== rawUrl) return prev;
      if (prev.useProxy && !failedViaProxy) return prev;
      if (!prev.proxyTried && canProxyHttpsUrl(rawUrl)) {
        return { url: rawUrl, status: 'loading', useProxy: true, proxyTried: true };
      }
      return { ...prev, status: 'error', proxyTried: true };
    });
  };

  const openImage = () => dialogRef.current?.showModal();
  const closeImage = () => { dialogRef.current?.close(); expandRef.current?.focus(); };
  const image = (expanded = false) => <>
    {rawUrl && imageState !== 'error' ? (
      <img
        key={resolvedSrc}
        ref={expanded ? undefined : stageImgRef}
        src={resolvedSrc}
        alt={current.title || 'Astronomy observation'}
        width="1920"
        height="1111"
        style={{
          objectFit: expanded ? 'contain' : (current.image_fit || 'cover'),
          objectPosition: current.image_position || 'center',
          opacity: imageState === 'ready' ? 1 : 0,
          transition: 'opacity 0.2s ease',
        }}
        onLoad={handleImageLoad}
        onError={() => handleImageError(useProxy)}
        className={expanded ? 'expanded-image' : 'observation-image'}
      />
    ) : (
      <div className="image-placeholder">
        <p>Image unavailable</p>
        <span>{rawUrl ? 'The observatory image could not be loaded. You can still explore it in the conversation.' : 'No image met the relevance check for this question.'}</span>
      </div>
    )}
    {imageState === 'loading' && rawUrl && <span className="image-loading" role="status">Loading observation…</span>}
  </>;
  return <section className="observation" aria-labelledby="observation-heading">
    <div className="panel-heading"><h2 id="observation-heading">Observatory</h2><span>{current.target || 'Deep space'}</span></div>
    <div className="image-stage">
      <span className="image-corner corner-tl" aria-hidden="true" /><span className="image-corner corner-br" aria-hidden="true" />
      {image()}
      <button className="expand-button" onClick={openImage} disabled={!rawUrl || imageState === 'error'} ref={expandRef} aria-label="Expand astronomy image"><Expand size={17} aria-hidden="true" /></button>
      <div className="image-overlay"><span className="image-credit">{current.agency || current.observatory || 'Astronomy observation'}</span><h3>{current.title || 'Deep space'}</h3></div>
    </div>
    <div className="observation-caption">
      <div className="observation-title"><span>{current.observatory || current.agency || 'Space imagery'}</span>{current.distance && <span>{current.distance}</span>}</div>
      {current.caption && <p>{current.caption}</p>}
      <div className="observation-bottom">{current.source_url ? <a className="source-link" href={current.source_url} target="_blank" rel="noreferrer">Image source <ExternalLink size={12} aria-hidden="true" /></a> : <span>{current.instrument || 'Astronomy imagery'}</span>}<button className="text-button" disabled={!connected || !rawUrl} onClick={() => onExplore(`Tell me about ${current.title || current.target}`)}>Explore this observation <ArrowUpRight size={15} aria-hidden="true" /></button></div>
    </div>
    <dialog ref={dialogRef} className="image-dialog" onClick={e => { if(e.target === e.currentTarget) closeImage(); }} onClose={() => expandRef.current?.focus()}>
      <div className="dialog-heading"><h2>{current.title || 'Astronomy observation'}</h2><button className="icon-button" aria-label="Close expanded image" onClick={closeImage}><X size={22} /></button></div>
      <div className="expanded-stage">{image(true)}</div>
      <p>{streamingText || current.caption}</p>
    </dialog>
  </section>;
}
