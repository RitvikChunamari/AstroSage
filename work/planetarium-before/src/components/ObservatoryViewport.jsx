import React, { useState, useEffect, useRef } from 'react';
import { Expand, X, ArrowUpRight } from 'lucide-react';

const DEFAULT_VISUAL = {
  title: 'Cosmic Cliffs', target: 'NGC 3324', agency: 'NASA / ESA / CSA',
  observatory: 'James Webb Space Telescope', distance: '7,600 light-years',
  caption: 'A landscape of gas and dust at the edge of a stellar nursery. Webb’s infrared view reveals stars taking shape within the Carina Nebula.',
  image_url: '/space-bg.jpg',
  source_url: 'https://science.nasa.gov/asset/webb/cosmic-cliffs-in-the-carina-nebula-nircam-image/'
};

export default function ObservatoryViewport({ visual, streamingText, onExplore, connected }) {
  const current = visual || DEFAULT_VISUAL;
  const [imageState, setImageState] = useState('loading');
  const dialogRef = useRef(null);
  const expandRef = useRef(null);
  useEffect(() => setImageState('loading'), [current.image_url]);
  const openImage = () => dialogRef.current?.showModal();
  const closeImage = () => { dialogRef.current?.close(); expandRef.current?.focus(); };
  const image = (expanded = false) => <>
    {current.image_url && imageState !== 'error' ? <img src={current.image_url} alt={current.title || 'Astronomy observation'} width="1920" height="1111" onLoad={() => setImageState('ready')} onError={() => setImageState('error')} className={expanded ? 'expanded-image' : 'observation-image'} /> : <div className="image-placeholder"><p>Image unavailable</p><span>The observatory image could not be loaded. You can still explore it in the conversation.</span></div>}
    {imageState === 'loading' && current.image_url && <span className="image-loading" role="status">Loading observation…</span>}
  </>;
  return <section className="observation" aria-labelledby="observation-heading">
    <div className="panel-heading"><h2 id="observation-heading">In view</h2><span>{current.target || 'Deep space'}</span></div>
    <div className="image-stage">
      {image()}
      <button className="expand-button" onClick={openImage} ref={expandRef} aria-label="Expand astronomy image"><Expand size={17} aria-hidden="true" /></button>
      <span className="image-credit">{current.agency || current.observatory || 'Astronomy observation'}</span>
    </div>
    <div className="observation-caption">
      <div className="observation-title"><h3>{current.title || 'Deep space'}</h3>{current.distance && <span>{current.distance}</span>}</div>
      {current.caption && <p>{current.caption}</p>}
      <div className="observation-bottom"><span>{current.observatory || current.agency || 'Space imagery'}</span><button className="text-button" disabled={!connected} onClick={() => onExplore(`Tell me about ${current.title || current.target}`)}>Explore this <ArrowUpRight size={15} aria-hidden="true" /></button></div>
    </div>
    <dialog ref={dialogRef} className="image-dialog" onClick={e => { if(e.target === e.currentTarget) closeImage(); }} onClose={() => expandRef.current?.focus()}>
      <div className="dialog-heading"><h2>{current.title || 'Astronomy observation'}</h2><button className="icon-button" aria-label="Close expanded image" onClick={closeImage}><X size={22} /></button></div>
      <div className="expanded-stage">{image(true)}</div>
      <p>{streamingText || current.caption}</p>
    </dialog>
  </section>;
}
