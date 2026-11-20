import React, { useState } from 'react';
import {
  Zap, Clock, Compass, Activity, Shield, Sparkles, Radio, Gauge, ArrowRight,
} from 'lucide-react';
import { computeBlackHoleMarkerPercent } from './deepDiveHelpers';

function LabAskFooter({ onAskQuestion, connected, prompt, label }) {
  if (!onAskQuestion) return null;
  return (
    <div className="lab-ask-footer">
      <button
        type="button"
        className="lab-ask-btn"
        disabled={!connected}
        onClick={() => onAskQuestion(prompt)}
      >
        <span>{label}</span>
        <ArrowRight size={13} aria-hidden="true" />
      </button>
    </div>
  );
}

export default function TopicInteractiveLab({ topicId, onAskQuestion, connected = false }) {
  // 1. Black Holes State
  const [bhPreset, setBhPreset] = useState('sgrA');
  const [bhDistance, setBhDistance] = useState(2.0); // in Schwarzschild radii (Rs)

  // 2. Cosmic Origin State
  const [epochIndex, setEpochIndex] = useState(2); // default Recombination/CMB

  // 3. Search for Life State
  const [worldId, setWorldId] = useState('trappist1e');
  const [gases, setGases] = useState({ h2o: true, ch4: true, o2: true, co2: true });

  // 4. CU Boulder State
  const [cuMission, setCuMission] = useState('maven');

  // 5. Space Travel State
  const [destination, setDestination] = useState('mars');
  const [propulsion, setPropulsion] = useState('ntp');

  // 6. Moon State
  const [moonHemisphere, setMoonHemisphere] = useState('farside');

  // ---------------------------------------------------------------------------
  // LAB 1: SUPERMASSIVE BLACK HOLES
  // ---------------------------------------------------------------------------
  if (topicId === 'black-holes') {
    const bhPresets = {
      sgrA: { name: 'Sagittarius A*', massMsun: '4.15 Million', rsKm: 12.3e6, spanAU: '0.08 AU' },
      m87: { name: 'M87*', massMsun: '6.5 Billion', rsKm: 19.2e9, spanAU: '128 AU' },
      ton618: { name: 'TON 618', massMsun: '66 Billion', rsKm: 195e9, spanAU: '1,300 AU' }
    };
    const currentBh = bhPresets[bhPreset];
    // Time dilation: t / t0 = 1 / sqrt(1 - 1/r)
    const dilationRatio = 1 / Math.sqrt(Math.max(0.01, 1 - 1 / bhDistance));
    const timeSummary = dilationRatio > 50 
      ? 'Extreme dilation: seconds on ship = months on Earth' 
      : `1 hr near horizon = ${dilationRatio.toFixed(1)} hrs on Earth`;
    const orbitalSpeedC = Math.min(0.99, Math.sqrt(1 / (2 * bhDistance))).toFixed(2);

    return (
      <div className="interactive-lab-pane">
        <div className="lab-header">
          <span className="lab-eyebrow"><Gauge size={13} /> Gravitational Relativity Simulator</span>
          <h3>Spacetime Curvature & Event Horizon Scale</h3>
          <p>Model the physical diameter, orbital velocity, and gravitational time dilation of supermassive black holes.</p>
        </div>

        <div className="lab-control-group">
          <span className="control-label">Target Black Hole</span>
          <div className="segmented-control">
            {Object.keys(bhPresets).map(key => (
              <button
                type="button"
                key={key}
                className={`segment-btn ${bhPreset === key ? 'active' : ''}`}
                aria-pressed={bhPreset === key}
                onClick={() => setBhPreset(key)}
              >
                {bhPresets[key].name}
              </button>
            ))}
          </div>
        </div>

        <div className="lab-control-group">
          <div className="control-label-row">
            <label className="control-label" htmlFor="lab-bh-distance">Observer Distance ({bhDistance.toFixed(1)}× Schwarzschild Radius)</label>
            <span className="control-value-tag">{bhDistance <= 1.5 ? 'Inside Photon Sphere' : bhDistance <= 3 ? 'Ergosphere Zone' : 'Stable Orbit'}</span>
          </div>
          <input
            id="lab-bh-distance"
            type="range"
            min="1.1"
            max="8.0"
            step="0.1"
            value={bhDistance}
            onChange={(e) => setBhDistance(parseFloat(e.target.value))}
            className="lab-slider"
          />
        </div>

        <div className="lab-readouts-grid">
          <div className="readout-card">
            <span className="readout-lbl">Horizon Radius (Rs)</span>
            <span className="readout-val">{(currentBh.rsKm / 1e6).toFixed(1)}M km</span>
            <span className="readout-sub">{currentBh.spanAU} across</span>
          </div>
          <div className="readout-card">
            <span className="readout-lbl">Time Dilation</span>
            <span className="readout-val accent">{dilationRatio.toFixed(2)}×</span>
            <span className="readout-sub">{timeSummary}</span>
          </div>
          <div className="readout-card">
            <span className="readout-lbl">Orbital Velocity</span>
            <span className="readout-val">{orbitalSpeedC} c</span>
            <span className="readout-sub">{(parseFloat(orbitalSpeedC) * 300000).toLocaleString()} km/s</span>
          </div>
        </div>

        <div className="lab-horizon-diagram">
          <div className="horizon-circle" style={{ width: '48px', height: '48px' }} title="Event Horizon (1.0 Rs)">
            <span className="horizon-tag">Horizon</span>
          </div>
          <div className="photon-sphere-ring" style={{ width: '72px', height: '72px' }} title="Photon Sphere (1.5 Rs)" />
          <div
            className="observer-marker"
            style={{
              left: `${computeBlackHoleMarkerPercent(bhDistance)}%`,
            }}
            title={`Observer at ${bhDistance.toFixed(1)} Rs`}
          >
            <span className="observer-dot" />
            <span className="observer-text">Observer ({bhDistance.toFixed(1)} Rs)</span>
          </div>
        </div>
        <LabAskFooter
          onAskQuestion={onAskQuestion}
          connected={connected}
          prompt={`At ${bhDistance.toFixed(1)} Schwarzschild radii from ${currentBh.name}, why is time dilation ${dilationRatio.toFixed(2)}x?`}
          label={`Ask AstroSage about ${currentBh.name} at ${bhDistance.toFixed(1)} Rs`}
        />
      </div>
    );
  }

  // ---------------------------------------------------------------------------
  // LAB 2: ORIGIN OF THE COSMOS
  // ---------------------------------------------------------------------------
  if (topicId === 'cosmos-origin') {
    const epochs = [
      {
        name: 'Cosmic Inflation',
        time: 't < 10⁻³² sec',
        temp: '> 10²⁷ Kelvin',
        redshift: 'z ≈ ∞',
        state: 'Exponential Spacetime Expansion',
        desc: 'Quantum fluctuations stretched by 10²⁶ into seeds for future superclusters.'
      },
      {
        name: 'Primordial Nucleosynthesis',
        time: 't = 3 minutes',
        temp: '10⁹ Kelvin',
        redshift: 'z ≈ 10⁸',
        state: 'Formation of Light Nuclei',
        desc: 'Protons and neutrons fuse into 75% Hydrogen, 25% Helium, and trace Lithium.'
      },
      {
        name: 'Recombination (CMB)',
        time: 't = 380,000 years',
        temp: '3,000 K → 2.725 K',
        redshift: 'z = 1100',
        state: 'First Transparent Light',
        desc: 'Electrons bind to nuclei; photons decouple and travel freely as the Cosmic Microwave Background.'
      },
      {
        name: 'Cosmic Dawn & First Stars',
        time: 't = 400 Million years',
        temp: '30 Kelvin',
        redshift: 'z ≈ 10',
        state: 'Population III Stars Ignite',
        desc: 'Pristine metal-free hypergiants light up space, beginning the reionization epoch.'
      },
      {
        name: 'Peak Galaxies & Cosmic Web',
        time: 't = 3.5 Billion years',
        temp: '8 Kelvin',
        redshift: 'z ≈ 2',
        state: 'Cosmic Noon Starbursts',
        desc: 'Quasars blaze, galaxy collisions peak, and massive filaments of dark matter lock into place.'
      },
      {
        name: 'Present Era (Accelerating)',
        time: 't = 13.79 Billion years',
        temp: '2.725 Kelvin',
        redshift: 'z = 0',
        state: 'Dark Energy Dominance (68%)',
        desc: 'Cosmic expansion accelerates toward sparse, chilled thermodynamic equilibrium.'
      }
    ];

    const currentEpoch = epochs[epochIndex];

    return (
      <div className="interactive-lab-pane">
        <div className="lab-header">
          <span className="lab-eyebrow"><Clock size={13} /> 13.8 Billion Year Timeline Scrubber</span>
          <h3>Cosmic Evolution & Big Bang Relics</h3>
          <p>Scrub through 13.8 billion years to examine temperature drops, redshift evolution, and structural transitions.</p>
        </div>

        <div className="lab-control-group">
          <div className="control-label-row">
            <label className="control-label" htmlFor="lab-cosmos-epoch">Cosmic Epoch: <strong>{currentEpoch.name}</strong></label>
            <span className="control-value-tag">{currentEpoch.time}</span>
          </div>
          <input
            id="lab-cosmos-epoch"
            type="range"
            min="0"
            max="5"
            step="1"
            value={epochIndex}
            onChange={(e) => setEpochIndex(parseInt(e.target.value, 10))}
            className="lab-slider"
          />
          <div className="slider-ticks" role="group" aria-label="Jump to cosmic epoch">
            {['Inflation', 'Nuclei', 'CMB', 'Dawn', 'Web', 'Today'].map((tick, idx) => (
              <button
                key={tick}
                type="button"
                className={`tick-btn ${epochIndex === idx ? 'active' : ''}`}
                aria-pressed={epochIndex === idx}
                onClick={() => setEpochIndex(idx)}
              >
                {tick}
              </button>
            ))}
          </div>
        </div>

        <div className="lab-readouts-grid">
          <div className="readout-card">
            <span className="readout-lbl">Temperature (T)</span>
            <span className="readout-val accent">{currentEpoch.temp}</span>
            <span className="readout-sub">Thermal radiation state</span>
          </div>
          <div className="readout-card">
            <span className="readout-lbl">Cosmological Redshift</span>
            <span className="readout-val">{currentEpoch.redshift}</span>
            <span className="readout-sub">Spectral stretch factor</span>
          </div>
          <div className="readout-card">
            <span className="readout-lbl">Cosmic Phase</span>
            <span className="readout-val" style={{ fontSize: '13px' }}>{currentEpoch.state}</span>
            <span className="readout-sub">Dominant physics</span>
          </div>
        </div>

        <div className="lab-epoch-detail">
          <p>{currentEpoch.desc}</p>
        </div>
        <LabAskFooter
          onAskQuestion={onAskQuestion}
          connected={connected}
          prompt={`Explain what happened during the ${currentEpoch.name} cosmic epoch (${currentEpoch.time}).`}
          label={`Ask AstroSage about ${currentEpoch.name}`}
        />
      </div>
    );
  }

  // ---------------------------------------------------------------------------
  // LAB 3: QUEST TO FIND OTHER LIFE
  // ---------------------------------------------------------------------------
  if (topicId === 'other-life') {
    const worlds = {
      trappist1e: {
        name: 'TRAPPIST-1e',
        type: 'Temperate Rocky Exoplanet',
        distance: '39.6 light-years',
        tempRange: '-15°C to 20°C',
        solvent: 'Liquid Surface Water',
        radiation: 'Moderate M-dwarf flares'
      },
      europa: {
        name: 'Europa (Jupiter)',
        type: 'Icy Ocean Moon',
        distance: '628 million km',
        tempRange: '0°C to 4°C (Ocean floor)',
        solvent: 'Subsurface Saltwater Ocean (100 km deep)',
        radiation: 'Shielded by 20 km ice crust'
      },
      enceladus: {
        name: 'Enceladus (Saturn)',
        type: 'Cryovolcanic Ocean World',
        distance: '1.27 billion km',
        tempRange: 'Up to 90°C (Hydrothermal vents)',
        solvent: 'Alkaline Subsurface Ocean',
        radiation: 'Cryovolcanic plumes spray into space'
      },
      titan: {
        name: 'Titan (Saturn)',
        type: 'Hydrocarbon Atmosphere Moon',
        distance: '1.4 billion km',
        tempRange: '-179°C',
        solvent: 'Liquid Methane & Ethane Lakes',
        radiation: 'Dense 1.5 bar N₂ atmosphere'
      }
    };

    const currentWorld = worlds[worldId];
    const hasBiosignaturePair = gases.o2 && gases.ch4;

    return (
      <div className="interactive-lab-pane">
        <div className="lab-header">
          <span className="lab-eyebrow"><Activity size={13} /> Biosignature & Habitability Analyzer</span>
          <h3>Planetary Atmosphere & Chemical Disequilibrium</h3>
          <p>Configure candidate worlds and test spectroscopic gas combinations for thermodynamic disequilibrium.</p>
        </div>

        <div className="lab-control-group">
          <span className="control-label">Candidate Astrobiology World</span>
          <div className="segmented-control">
            {Object.keys(worlds).map(key => (
              <button
                type="button"
                key={key}
                className={`segment-btn ${worldId === key ? 'active' : ''}`}
                aria-pressed={worldId === key}
                onClick={() => setWorldId(key)}
              >
                {worlds[key].name}
              </button>
            ))}
          </div>
        </div>

        <div className="lab-control-group">
          <span className="control-label">Atmospheric Chemical Signatures (Spectroscopy Detection)</span>
          <div className="checkbox-toggles-row">
            <button
              type="button"
              className={`gas-chip ${gases.h2o ? 'active' : ''}`}
              aria-pressed={gases.h2o}
              onClick={() => setGases(prev => ({ ...prev, h2o: !prev.h2o }))}
            >
              H₂O (Water Vapor)
            </button>
            <button
              type="button"
              className={`gas-chip ${gases.ch4 ? 'active' : ''}`}
              aria-pressed={gases.ch4}
              onClick={() => setGases(prev => ({ ...prev, ch4: !prev.ch4 }))}
            >
              CH₄ (Methane)
            </button>
            <button
              type="button"
              className={`gas-chip ${gases.o2 ? 'active' : ''}`}
              aria-pressed={gases.o2}
              onClick={() => setGases(prev => ({ ...prev, o2: !prev.o2 }))}
            >
              O₂ / O₃ (Oxygen/Ozone)
            </button>
            <button
              type="button"
              className={`gas-chip ${gases.co2 ? 'active' : ''}`}
              aria-pressed={gases.co2}
              onClick={() => setGases(prev => ({ ...prev, co2: !prev.co2 }))}
            >
              CO₂ (Carbon Dioxide)
            </button>
          </div>
        </div>

        <div className="lab-readouts-grid">
          <div className="readout-card">
            <span className="readout-lbl">Solvent / Ocean</span>
            <span className="readout-val" style={{ fontSize: '13px' }}>{currentWorld.solvent}</span>
            <span className="readout-sub">Distance: {currentWorld.distance}</span>
          </div>
          <div className="readout-card">
            <span className="readout-lbl">Equilibrium State</span>
            <span className={`readout-val ${hasBiosignaturePair ? 'positive' : ''}`}>
              {hasBiosignaturePair ? 'Disequilibrium' : 'Abiotic Base'}
            </span>
            <span className="readout-sub">
              {hasBiosignaturePair ? 'Potent biological signature' : 'Geological atmospheric balance'}
            </span>
          </div>
        </div>

        <div className={`lab-biosig-banner ${hasBiosignaturePair ? 'detected' : ''}`}>
          {hasBiosignaturePair ? (
            <div className="biosig-msg">
              <Sparkles size={16} />
              <span><strong>Gold Standard Biosignature Detected:</strong> Simultaneous CH₄ and O₂ react rapidly and neutralize unless continuously replenished by biological life.</span>
            </div>
          ) : (
            <div className="biosig-msg">
              <Shield size={16} aria-hidden="true" />
              <span>Gases present can be produced purely by volcanic, hydrothermal, or photochemical abiotic processes.</span>
            </div>
          )}
        </div>
        <LabAskFooter
          onAskQuestion={onAskQuestion}
          connected={connected}
          prompt={`How does JWST or future spectroscopy test ${currentWorld.name} for biosignatures?`}
          label={`Ask AstroSage about ${currentWorld.name}`}
        />
      </div>
    );
  }

  // ---------------------------------------------------------------------------
  // LAB 4: GREAT BUFF ASTRONOMERS (CU BOULDER)
  // ---------------------------------------------------------------------------
  if (topicId === 'buff-astronomers') {
    const missions = {
      maven: {
        title: 'MAVEN Mars Atmospheric Orbiter',
        institute: 'CU Boulder LASP',
        leads: 'Prof. Bruce Jakosky / Dr. Shannon Curry',
        status: 'Active Mars Orbit since 2014',
        achievement: 'Proved solar wind stripped 90%+ of Mars water and atmosphere into space.'
      },
      sdc: {
        title: 'Student Dust Counter (SDC)',
        institute: 'CU Boulder Undergraduates & LASP',
        leads: 'CU Student Engineering Teams',
        status: 'Deep Space (58 AU from Earth)',
        achievement: 'Most distant student-designed, built, and operated instrument in human history (New Horizons).'
      },
      cos: {
        title: 'Cosmic Origins Spectrograph (COS)',
        institute: 'CU Boulder CASA',
        leads: 'Prof. James Green & CASA Team',
        status: 'Operational on Hubble (STS-125)',
        achievement: 'Mapped the large-scale distribution of matter and tracing the cosmic web.'
      },
      jilaClock: {
        title: 'Strontium 3D Optical Lattice Clock',
        institute: 'JILA (CU Boulder & NIST)',
        leads: 'Prof. Jun Ye Lab',
        status: 'World Precision Record',
        achievement: 'Loses less than 1 second in 30 billion years; measures general relativity time dilation across 1 mm height.'
      },
      fiskeDome: {
        title: 'Fiske Planetarium 8K Star Theater',
        institute: 'CU Boulder APS Department',
        leads: 'Wallace Fiske Endowment & Faculty',
        status: 'Active 65-foot Dome Theater',
        achievement: 'Displays 10 million optical stars and 8K digital fulldome astrophysical simulations.'
      }
    };

    const currentMission = missions[cuMission];

    return (
      <div className="interactive-lab-pane">
        <div className="lab-header">
          <span className="lab-eyebrow"><Compass size={13} /> CU Boulder Space Missions Telemetry</span>
          <h3>Colorado Astrophysical Innovations</h3>
          <p>Explore planetary missions, quantum timing breakthroughs, and deep space hardware conceived and built at CU Boulder.</p>
        </div>

        <div className="lab-control-group">
          <span className="control-label">Select CU Mission or Scientific Breakthrough</span>
          <div className="segmented-control vertical-wrap">
            {Object.keys(missions).map(key => (
              <button
                type="button"
                key={key}
                className={`segment-btn ${cuMission === key ? 'active' : ''}`}
                aria-pressed={cuMission === key}
                onClick={() => setCuMission(key)}
              >
                {missions[key].title}
              </button>
            ))}
          </div>
        </div>

        <div className="lab-readouts-grid">
          <div className="readout-card">
            <span className="readout-lbl">Institute / Unit</span>
            <span className="readout-val" style={{ fontSize: '14px' }}>{currentMission.institute}</span>
            <span className="readout-sub">Lead: {currentMission.leads}</span>
          </div>
          <div className="readout-card">
            <span className="readout-lbl">Operational Status</span>
            <span className="readout-val positive" style={{ fontSize: '13px' }}>{currentMission.status}</span>
            <span className="readout-sub">Mission active</span>
          </div>
        </div>

        <div className="lab-epoch-detail">
          <p><strong>Historic Contribution:</strong> {currentMission.achievement}</p>
        </div>
        <LabAskFooter
          onAskQuestion={onAskQuestion}
          connected={connected}
          prompt={`Tell me more about ${currentMission.title} at ${currentMission.institute}.`}
          label={`Ask AstroSage about ${currentMission.title}`}
        />
      </div>
    );
  }

  // ---------------------------------------------------------------------------
  // LAB 5: SPACE TRAVEL IN THE YEARS AHEAD
  // ---------------------------------------------------------------------------
  if (topicId === 'space-travel') {
    const destinations = {
      moon: { name: 'Moon (Artemis Base)', distKm: 384400, chemTime: '3.5 days', ntpTime: '1.8 days', sailTime: '6.4 seconds' },
      mars: { name: 'Mars Outpost', distKm: 225e6, chemTime: '9 months', ntpTime: '100 days', sailTime: '62.5 minutes' },
      europa: { name: 'Europa (Jupiter)', distKm: 628e6, chemTime: '3.5 years', ntpTime: '1.2 years', sailTime: '2.9 hours' },
      proxima: { name: 'Proxima Centauri', distKm: 4.01e13, chemTime: '75,000 years', ntpTime: '32,000 years', sailTime: '21.2 years' }
    };

    const propulsions = {
      chemical: { name: 'Chemical (SLS/Starship)', isp: '450 sec', exhaustVel: '4.4 km/s', fuelMassFrac: '90%' },
      ntp: { name: 'Nuclear Thermal (NTP)', isp: '900 sec', exhaustVel: '8.8 km/s', fuelMassFrac: '55%' },
      lightsail: { name: 'Laser Lightsail (0.2c)', isp: 'Continuous', exhaustVel: '60,000 km/s', fuelMassFrac: '0% (Remotely Driven)' }
    };

    const currentDest = destinations[destination];
    const currentProp = propulsions[propulsion];
    const flightTime = propulsion === 'chemical' 
      ? currentDest.chemTime 
      : propulsion === 'ntp' 
      ? currentDest.ntpTime 
      : currentDest.sailTime;

    return (
      <div className="interactive-lab-pane">
        <div className="lab-header">
          <span className="lab-eyebrow"><Zap size={13} /> Deep Space Propulsion & Transit Calculator</span>
          <h3>Interplanetary Trajectories & Flight Times</h3>
          <p>Compare chemical, nuclear thermal, and relativistic lightsail propulsion across solar system destinations.</p>
        </div>

        <div className="lab-control-group">
          <span className="control-label">Destination</span>
          <div className="segmented-control">
            {Object.keys(destinations).map(key => (
              <button
                type="button"
                key={key}
                className={`segment-btn ${destination === key ? 'active' : ''}`}
                aria-pressed={destination === key}
                onClick={() => setDestination(key)}
              >
                {destinations[key].name}
              </button>
            ))}
          </div>
        </div>

        <div className="lab-control-group">
          <span className="control-label">Propulsion Technology</span>
          <div className="segmented-control">
            {Object.keys(propulsions).map(key => (
              <button
                type="button"
                key={key}
                className={`segment-btn ${propulsion === key ? 'active' : ''}`}
                aria-pressed={propulsion === key}
                onClick={() => setPropulsion(key)}
              >
                {propulsions[key].name}
              </button>
            ))}
          </div>
        </div>

        <div className="lab-readouts-grid">
          <div className="readout-card">
            <span className="readout-lbl">One-Way Transit Time</span>
            <span className="readout-val accent">{flightTime}</span>
            <span className="readout-sub">Trajectory flight duration</span>
          </div>
          <div className="readout-card">
            <span className="readout-lbl">Specific Impulse (Isp)</span>
            <span className="readout-val">{currentProp.isp}</span>
            <span className="readout-sub">Exhaust: {currentProp.exhaustVel}</span>
          </div>
          <div className="readout-card">
            <span className="readout-lbl">Fuel Mass Fraction</span>
            <span className="readout-val">{currentProp.fuelMassFrac}</span>
            <span className="readout-sub">Rocket equation penalty</span>
          </div>
        </div>
        <LabAskFooter
          onAskQuestion={onAskQuestion}
          connected={connected}
          prompt={`Why does ${currentProp.name} reach ${currentDest.name} in ${flightTime}?`}
          label={`Ask AstroSage about ${currentProp.name} to ${currentDest.name}`}
        />
      </div>
    );
  }

  // ---------------------------------------------------------------------------
  // LAB 6: THE DARK SIDE OF THE MOON
  // ---------------------------------------------------------------------------
  if (topicId === 'dark-side-moon') {
    const isFar = moonHemisphere === 'farside';
    return (
      <div className="interactive-lab-pane">
        <div className="lab-header">
          <span className="lab-eyebrow"><Radio size={13} /> Lunar Hemisphere Comparative Station</span>
          <h3>Near Side vs Far Side Geology & Radio Silence</h3>
          <p>Compare crustal thickness, volcanic maria coverage, and terrestrial radio interference between lunar hemispheres.</p>
        </div>

        <div className="lab-control-group">
          <span className="control-label">Hemisphere View</span>
          <div className="segmented-control">
            <button
              type="button"
              className={`segment-btn ${!isFar ? 'active' : ''}`}
              aria-pressed={!isFar}
              onClick={() => setMoonHemisphere('nearside')}
            >
              Near Side (Earth-Facing)
            </button>
            <button
              type="button"
              className={`segment-btn ${isFar ? 'active' : ''}`}
              aria-pressed={isFar}
              onClick={() => setMoonHemisphere('farside')}
            >
              Far Side (Radio Sanctuary)
            </button>
          </div>
        </div>

        <div className="lab-readouts-grid">
          <div className="readout-card">
            <span className="readout-lbl">Volcanic Maria Coverage</span>
            <span className="readout-val">{isFar ? '1.0%' : '31.2%'}</span>
            <span className="readout-sub">{isFar ? 'Rugged anorthosite highland' : 'Dark basalt lava plains'}</span>
          </div>
          <div className="readout-card">
            <span className="readout-lbl">Crust Thickness (GRAIL)</span>
            <span className="readout-val accent">{isFar ? '82 km' : '60 km'}</span>
            <span className="readout-sub">{isFar ? 'Blocked magma ascent' : 'Thinner early mantle'}</span>
          </div>
          <div className="readout-card">
            <span className="readout-lbl">Terrestrial Radio Noise</span>
            <span className={`readout-val ${isFar ? 'positive' : ''}`}>
              {isFar ? '0 dB (Shielded)' : '+80 dB (Blinded)'}
            </span>
            <span className="readout-sub">
              {isFar ? 'Prime 21cm cosmology haven' : 'Humanity telecommunications'}
            </span>
          </div>
        </div>

        <div className="lab-epoch-detail">
          <p>
            {isFar ? (
              <span><strong>The Far Side Advantage:</strong> Shielded by 3,500 km of solid lunar rock, the far side is the only radio-quiet zone in the inner solar system, enabling NASA & CU Boulder’s <em>LuSEE-Night</em> to tune into the cosmic dark ages before the first stars.</span>
            ) : (
              <span><strong>The Near Side Landscape:</strong> Home to all Apollo landing sites and large dark basaltic maria, created by massive impact basins that flooded with liquid lava billions of years ago.</span>
            )}
          </p>
        </div>
        <LabAskFooter
          onAskQuestion={onAskQuestion}
          connected={connected}
          prompt={isFar
            ? 'Why is the lunar far side radio-quiet for 21-cm cosmology?'
            : 'Why does the near side of the Moon have large dark basalt maria while the far side does not?'}
          label={isFar ? 'Ask AstroSage about Far Side radio astronomy' : 'Ask AstroSage about Near Side maria'}
        />
      </div>
    );
  }

  return null;
}
