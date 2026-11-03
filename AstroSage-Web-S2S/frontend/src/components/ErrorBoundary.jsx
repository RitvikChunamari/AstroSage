import React, { Component } from 'react';
import { AlertCircle, RefreshCw, Home } from 'lucide-react';

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null, errorInfo: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    console.error('[AstroSage ErrorBoundary] Unhandled component error:', error, errorInfo);
    this.setState({ errorInfo });
    this.props.onError?.(error, errorInfo);
  }

  handleReset = () => {
    this.setState({ hasError: false, error: null, errorInfo: null });
    if (this.props.onReset) {
      this.props.onReset();
    } else {
      window.location.hash = '';
    }
  };

  render() {
    if (this.state.hasError) {
      if (this.props.fallback) {
        return this.props.fallback;
      }

      return (
        <div className="error-boundary-screen" role="alert" style={{
          minHeight: '100vh',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '32px 24px',
          background: 'var(--paper, #101417)',
          color: 'var(--ink, #f0eee7)',
          textAlign: 'center',
          fontFamily: "Archivo, 'Helvetica Neue', sans-serif"
        }}>
          <div style={{
            maxWidth: '520px',
            background: 'var(--surface, #1c2429)',
            border: '1px solid var(--line, #343d42)',
            borderRadius: '12px',
            padding: '36px 32px',
            boxShadow: '0 20px 40px rgba(0,0,0,0.45)'
          }}>
            <div style={{
              display: 'inline-flex',
              padding: '12px',
              borderRadius: '50%',
              background: 'rgba(229, 183, 123, 0.12)',
              color: 'var(--accent, #e5b77b)',
              marginBottom: '20px'
            }}>
              <AlertCircle size={32} strokeWidth={1.8} />
            </div>

            <h2 style={{
              fontSize: '22px',
              fontWeight: 600,
              letterSpacing: '-0.02em',
              margin: '0 0 12px 0',
              color: 'var(--ink, #f0eee7)'
            }}>
              Cosmic Sensor Interruption
            </h2>

            <p style={{
              fontSize: '14px',
              lineHeight: 1.6,
              color: 'var(--muted, #a1aaae)',
              margin: '0 0 24px 0'
            }}>
              A temporary display telemetry glitch occurred, but your session and exploration data are protected.
            </p>

            <div style={{
              display: 'flex',
              gap: '12px',
              justifyContent: 'center',
              flexWrap: 'wrap'
            }}>
              <button
                type="button"
                onClick={this.handleReset}
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '8px',
                  background: 'var(--accent, #e5b77b)',
                  color: 'var(--paper, #101417)',
                  border: 'none',
                  borderRadius: '6px',
                  padding: '10px 18px',
                  fontWeight: 600,
                  fontSize: '13px',
                  cursor: 'pointer'
                }}
              >
                <RefreshCw size={15} /> Resume Exploration
              </button>

              <button
                type="button"
                onClick={() => {
                  this.setState({ hasError: false, error: null });
                  window.location.reload();
                }}
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '8px',
                  background: 'transparent',
                  color: 'var(--ink, #f0eee7)',
                  border: '1px solid var(--line, #343d42)',
                  borderRadius: '6px',
                  padding: '10px 18px',
                  fontWeight: 500,
                  fontSize: '13px',
                  cursor: 'pointer'
                }}
              >
                <Home size={15} /> Reload Interface
              </button>
            </div>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
