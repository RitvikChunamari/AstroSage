export function createInitialTurnContext() {
  return {
    appState: 'IDLE',
    micActive: false,
    manual: false,
    activeAssistantTurnId: 0,
    ignoredTurnId: 0,
    recordingTurn: false,
    acceptingAudio: false,
    playbackEndedAt: 0,
  };
}

export function canAcceptSpeechTrigger(
  ctx,
  { now = Date.now(), isPlayingAudio = false, allowBargeIn = true, echoGuardMs = 300 } = {}
) {
  if (!ctx.micActive || ctx.appState === 'IDLE') return false;
  if (ctx.appState === 'PROCESSING') return false;
  if (ctx.recordingTurn || ctx.appState === 'RECORDING') return true;
  if (ctx.appState === 'SPEAKING' || ctx.appState === 'SPEAKING_TAIL' || isPlayingAudio) {
    return Boolean(allowBargeIn);
  }
  if (!allowBargeIn && ctx.playbackEndedAt > 0 && now - ctx.playbackEndedAt < echoGuardMs) {
    return false;
  }
  return true;
}

function isProtectedUserTurn(ctx) {
  return (
    ctx.recordingTurn ||
    ctx.appState === 'RECORDING' ||
    ctx.appState === 'PROCESSING'
  );
}

export function reduceTurnEvent(ctx, event) {
  if (!event || !event.type) return ctx;

  switch (event.type) {
    case 'MIC_STARTED':
      return {
        ...ctx,
        micActive: true,
        recordingTurn: false,
        acceptingAudio: false,
        appState: 'LISTENING',
      };

    case 'MIC_STOPPED':
      return {
        ...ctx,
        micActive: false,
        recordingTurn: false,
        acceptingAudio: false,
        appState: 'IDLE',
      };

    case 'PLAYBACK_ENDED': {
      const nextAppState =
        event.drained && (ctx.appState === 'SPEAKING_TAIL' || ctx.appState === 'SPEAKING')
          ? ctx.micActive
            ? 'LISTENING'
            : 'IDLE'
          : ctx.appState;
      return {
        ...ctx,
        appState: nextAppState,
        acceptingAudio: event.drained ? false : ctx.acceptingAudio,
        playbackEndedAt: event.now ?? Date.now(),
      };
    }

    case 'LOCAL_START_MANUAL_RECORDING':
      return {
        ...ctx,
        recordingTurn: true,
        acceptingAudio: false,
        ignoredTurnId: Math.max(ctx.ignoredTurnId, ctx.activeAssistantTurnId),
        appState: 'RECORDING',
      };

    case 'LOCAL_COMMIT_TURN':
    case 'LOCAL_TEXT_QUERY':
      return {
        ...ctx,
        recordingTurn: false,
        acceptingAudio: false,
        ignoredTurnId: Math.max(ctx.ignoredTurnId, ctx.activeAssistantTurnId),
        appState: 'PROCESSING',
      };

    case 'LOCAL_INTERRUPT':
      return {
        ...ctx,
        recordingTurn: false,
        acceptingAudio: false,
        ignoredTurnId: Math.max(ctx.ignoredTurnId, ctx.activeAssistantTurnId),
        appState: ctx.micActive ? 'LISTENING' : 'IDLE',
      };

    case 'vad_state': {
      if (event.state === 'speech_start') {
        if (isProtectedUserTurn(ctx) && ctx.appState === 'PROCESSING') {
          return ctx;
        }
        if (ctx.appState === 'SPEAKING' || ctx.appState === 'SPEAKING_TAIL') {
          if (event.allowBargeIn === false) {
            return ctx;
          }
          return {
            ...ctx,
            ignoredTurnId: Math.max(ctx.ignoredTurnId, ctx.activeAssistantTurnId),
            recordingTurn: true,
            acceptingAudio: false,
            appState: 'RECORDING',
          };
        }
        return {
          ...ctx,
          recordingTurn: true,
          acceptingAudio: false,
          appState: 'RECORDING',
        };
      }
      if (event.state === 'speech_end') {
        return {
          ...ctx,
          recordingTurn: false,
          appState: 'PROCESSING',
        };
      }
      if (event.state === 'speech_discarded') {
        return {
          ...ctx,
          recordingTurn: false,
          appState: ctx.micActive ? 'LISTENING' : 'IDLE',
        };
      }
      return ctx;
    }

    case 'transcript_start': {
      const turnId = event.turn_id;
      if (turnId != null && turnId <= ctx.ignoredTurnId) {
        return ctx;
      }
      if (ctx.recordingTurn || ctx.appState === 'RECORDING') {
        return ctx;
      }
      return {
        ...ctx,
        activeAssistantTurnId: turnId ?? (ctx.activeAssistantTurnId + 1),
        acceptingAudio: true,
        appState: 'SPEAKING',
      };
    }

    case 'interrupted': {
      const turnId = event.turn_id;
      const nextIgnored =
        turnId != null ? Math.max(ctx.ignoredTurnId, turnId) : ctx.ignoredTurnId;
      if (isProtectedUserTurn(ctx)) {
        return {
          ...ctx,
          ignoredTurnId: nextIgnored,
        };
      }
      return {
        ...ctx,
        ignoredTurnId: nextIgnored,
        acceptingAudio: false,
        appState: ctx.micActive ? 'LISTENING' : 'IDLE',
      };
    }

    case 'audio_done': {
      const turnId = event.turn_id;
      if (
        turnId != null &&
        (turnId <= ctx.ignoredTurnId ||
          (ctx.activeAssistantTurnId > 0 && turnId !== ctx.activeAssistantTurnId))
      ) {
        return ctx;
      }
      if (isProtectedUserTurn(ctx)) {
        return ctx;
      }
      return {
        ...ctx,
        acceptingAudio: Boolean(event.isPlayingAudio),
        appState: event.isPlayingAudio
          ? 'SPEAKING_TAIL'
          : ctx.micActive
            ? 'LISTENING'
            : 'IDLE',
      };
    }

    case 'speech_rejected':
    case 'speech_review':
    case 'error': {
      const turnId = event.turn_id;
      if (turnId != null && turnId <= ctx.ignoredTurnId) {
        return ctx;
      }
      if (ctx.recordingTurn || ctx.appState === 'RECORDING') {
        return ctx;
      }
      return {
        ...ctx,
        recordingTurn: false,
        appState: ctx.micActive ? 'LISTENING' : 'IDLE',
      };
    }

    default:
      return ctx;
  }
}
