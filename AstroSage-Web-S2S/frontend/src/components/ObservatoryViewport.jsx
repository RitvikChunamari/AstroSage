import React, { useState, useEffect, useId, useRef } from 'react';
import { bindDialogLightDismiss } from './dialogLightDismiss';
import { Expand, X, ArrowUpRight, ExternalLink, Crosshair, RotateCcw } from 'lucide-react';
import {
  shouldStartProxied,
  canProxyHttpsUrl,
  resolveVisualSrc,
} from '../visuals/proxyUrl';

const DEFAULT_VISUAL = {
  id: 'default_cosmic_cliffs',
  title: 'Cosmic Cliffs', target: 'NGC 3324', agency: 'NASA / ESA / CSA',
  observatory: 'James Webb Space Telescope', distance: '7,600 light-years',
  caption: 'A landscape of gas and dust at the edge of a stellar nursery. Webb’s infrared view reveals stars taking shape within the Carina Nebula.',
  image_url: '/space-bg.jpg',
  source_url: 'https://science.nasa.gov/asset/webb/cosmic-cliffs-in-the-carina-nebula-nircam-image/',
  regions: [
    {
      id: 'cliff_peak',
      label: 'Ionized Dust Cliff Peak',
      x: 18,
      y: 31,
      radius: 11,
      zoom: 1.85,
      position_hint: 'upper-left ridge',
      detail: 'Fierce ultraviolet radiation from hot newborn stars carves this seven-light-year-tall mountain of gas and dust.',
    },
    {
      id: 'uv_cavity',
      label: 'Ionized Blue Cavity & Diffraction Stars',
      x: 42,
      y: 21,
      radius: 13,
      zoom: 1.75,
      position_hint: 'upper center sky',
      detail: 'Massive young blue stars off-frame above sweep away thin gas and flash iconic six-pointed Webb telescope spikes.',
    },
    {
      id: 'protostar_canyon',
      label: 'Golden Stellar Nursery Ridge',
      x: 54,
      y: 54,
      radius: 14,
      zoom: 1.8,
      position_hint: 'center amber canyon',
      detail: 'Deep inside these glowing orange dust cocoons, baby stars ignite for the first time and blast twin jets outward.',
    },
  ],
};

const clampVal = (value, min, max) => Math.max(min, Math.min(max, value));

export default function ObservatoryViewport({
  visual,
  streamingText,
  onExplore,
  connected,
  activeCallout = null,
  onClearCallout,
  onInspectRegion,
}) {
  const current = visual || DEFAULT_VISUAL;
  const regions = Array.isArray(current.regions) && current.regions.length > 0
    ? current.regions
    : (current.image_url === '/space-bg.jpg' ? DEFAULT_VISUAL.regions : []);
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

  const titleId = useId();
  useEffect(() => bindDialogLightDismiss(dialogRef.current), []);
  const openImage = () => dialogRef.current?.showModal();
  const closeImage = () => { dialogRef.current?.close(); expandRef.current?.focus(); };

  const hasCallout = Boolean(activeCallout && rawUrl && imageState !== 'error');
  const zoomScale = hasCallout ? clampVal(Number(activeCallout.zoom) || 1.8, 1.3, 2.0) : 1;
  const maxShift = zoomScale > 1 ? ((zoomScale - 1) / (2 * zoomScale)) * 100 : 0;
  const txPct = hasCallout ? clampVal(50 - Number(activeCallout.x ?? 50), -maxShift, maxShift) : 0;
  const tyPct = hasCallout ? clampVal(50 - Number(activeCallout.y ?? 50), -maxShift, maxShift) : 0;
  const canvasStyle = hasCallout
    ? {
        transform: `scale(${zoomScale}) translate(${txPct.toFixed(2)}%, ${tyPct.toFixed(2)}%)`,
        '--stage-zoom': String(zoomScale),
      }
    : undefined;

  const triggerRegion = (region) => {
    if (!connected || !onInspectRegion) return;
    onInspectRegion({
      regionId: region.id,
      label: region.label,
      x: region.x,
      y: region.y,
      detail: region.detail,
      position_hint: region.position_hint,
      zoom: region.zoom,
      radius: region.radius,
      prompt: `Point out ${region.label} in this image and tell me what is happening there.`,
    });
  };

  const handleCanvasClick = (e) => {
    if (!connected || !rawUrl || imageState === 'error' || !onInspectRegion) return;
    const rect = e.currentTarget.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const x = clampVal(((e.clientX - rect.left) / rect.width) * 100, 2, 98);
    const y = clampVal(((e.clientY - rect.top) / rect.height) * 100, 2, 98);
    onInspectRegion({
      x: Number(x.toFixed(1)),
      y: Number(y.toFixed(1)),
      prompt: 'What is right here in this part of the image? Point it out and tell me more about it.',
    });
  };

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
    <div className="panel-heading">
      <h2 id="observation-heading">Observatory</h2>
      <span>{hasCallout ? `Focused · ${activeCallout.label}` : (current.target || 'Deep space')}</span>
    </div>
    <div className="image-stage">
      <span className="image-corner corner-tl" aria-hidden="true" /><span className="image-corner corner-br" aria-hidden="true" />
      <div
        className={`image-stage-canvas ${hasCallout ? 'is-zoomed' : ''} ${connected && rawUrl && imageState !== 'error' ? 'is-inspectable' : ''}`}
        style={canvasStyle}
        onClick={handleCanvasClick}
      >
        {image()}
        {rawUrl && imageState !== 'error' && regions.map((region) => {
          const isSelected = hasCallout && activeCallout.region_id === region.id;
          return (
            <button
              key={region.id}
              type="button"
              className={`hotspot-pin ${isSelected ? 'is-active' : ''}`}
              style={{ left: `${region.x}%`, top: `${region.y}%` }}
              disabled={!connected}
              aria-label={`Point out ${region.label} in the image`}
              title={`Ask AstroSage about ${region.label}`}
              onClick={(e) => {
                e.stopPropagation();
                triggerRegion(region);
              }}
            >
              <span className="hotspot-dot" />
            </button>
          );
        })}
        {hasCallout && (
          <div
            className="observatory-reticle"
            style={{ left: `${activeCallout.x}%`, top: `${activeCallout.y}%` }}
            aria-hidden="true"
          >
            <span className="reticle-ring" />
            <span className="reticle-core" />
          </div>
        )}
      </div>
      {hasCallout && (
        <button
          type="button"
          className="reset-zoom-btn"
          onClick={() => onClearCallout?.()}
          aria-label="Reset observation zoom"
        >
          <RotateCcw size={13} aria-hidden="true" />
          <span>Reset view</span>
        </button>
      )}
      <button className="expand-button" onClick={openImage} disabled={!rawUrl || imageState === 'error'} ref={expandRef} aria-label="Expand astronomy image"><Expand size={17} aria-hidden="true" /></button>
      {hasCallout && (
        <div className="callout-hud-card" role="status">
          <div className="callout-hud-head">
            <Crosshair size={13} aria-hidden="true" />
            <strong>{activeCallout.label}</strong>
            {activeCallout.position_hint && <span>{activeCallout.position_hint}</span>}
          </div>
          {activeCallout.detail && <p>{activeCallout.detail}</p>}
        </div>
      )}
      <div className="image-overlay"><span className="image-credit">{current.agency || current.observatory || 'Astronomy observation'}</span><h3>{current.title || 'Deep space'}</h3></div>
    </div>
    <div className="observation-caption">
      <div className="observation-title"><span>{current.observatory || current.agency || 'Space imagery'}</span>{current.distance && <span>{current.distance}</span>}</div>
      {current.caption && <p>{current.caption}</p>}
      {regions.length > 0 && (
        <div className="region-chip-bar" role="group" aria-label="Point out features in this image">
          <span className="region-chip-label"><Crosshair size={12} aria-hidden="true" /> Point out:</span>
          {regions.map((region) => {
            const isSelected = hasCallout && activeCallout.region_id === region.id;
            return (
              <button
                key={region.id}
                type="button"
                className={`region-chip ${isSelected ? 'is-active' : ''}`}
                disabled={!connected}
                onClick={() => triggerRegion(region)}
              >
                {region.label}
              </button>
            );
          })}
        </div>
      )}
      <div className="observation-bottom">{current.source_url ? <a className="source-link" href={current.source_url} target="_blank" rel="noreferrer">Image source <ExternalLink size={12} aria-hidden="true" /></a> : <span>{current.instrument || 'Astronomy imagery'}</span>}<button className="text-button" disabled={!connected || !rawUrl} onClick={() => onExplore(`Tell me about ${current.title || current.target}`)}>Explore this observation <ArrowUpRight size={15} aria-hidden="true" /></button></div>
    </div>
    <dialog ref={dialogRef} closedby="any" aria-labelledby={titleId} className="image-dialog" onClose={() => expandRef.current?.focus()}>
      <div className="dialog-heading"><h2 id={titleId}>{current.title || 'Astronomy observation'}</h2><button className="icon-button" aria-label="Close expanded image" onClick={closeImage}><X size={22} /></button></div>
      <div className="expanded-stage">{image(true)}</div>
      <p>{streamingText || current.caption}</p>
    </dialog>
  </section>;
}
