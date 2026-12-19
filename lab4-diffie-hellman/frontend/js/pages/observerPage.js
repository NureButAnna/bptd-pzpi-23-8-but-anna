// Сторінка «Канал зв'язку»: погляд противника на обмін ключами.

import { SocketClient } from '../network/socketClient.js';
import { fetchConfig, findPrivateKey, regenerateParameters, setMitmEnabled } from '../network/channelApi.js';
import { renderParametersValues, setupParametersControl } from '../ui/observer/parametersControl.js';
import { renderMitmState, setupMitmToggle } from '../ui/observer/mitmControl.js';
import { renderParticipantsTable } from '../ui/observer/participantsTable.js';
import { renderDiscreteLogTargets, setupDiscreteLogPanel } from '../ui/observer/discreteLogPanel.js';
import { ChannelLog } from '../ui/observer/channelLog.js';

const elements = {
  connectionStatus: document.getElementById('connection-status'),
  parametersValues: document.getElementById('parameters-values'),
  bitsSelect: document.getElementById('bits-select'),
  regenerateButton: document.getElementById('regenerate-button'),
  mitmCheckbox: document.getElementById('mitm-checkbox'),
  mitmStatus: document.getElementById('mitm-status'),
  mitmChannels: document.getElementById('mitm-channels'),
  participantsTable: document.getElementById('participants-table'),
  discreteLogSelect: document.getElementById('discrete-log-select'),
  discreteLogButton: document.getElementById('discrete-log-button'),
  discreteLogHint: document.getElementById('discrete-log-hint'),
  discreteLogResult: document.getElementById('discrete-log-result'),
  channelLog: document.getElementById('channel-log'),
  eventCounter: document.getElementById('event-counter'),
};

const channelLog = new ChannelLog(elements.channelLog, elements.eventCounter);
let config = null;

function renderState(state) {
  renderParametersValues(elements.parametersValues, elements.bitsSelect, state.parameters);
  renderMitmState(
    { checkbox: elements.mitmCheckbox, statusElement: elements.mitmStatus, channelsContainer: elements.mitmChannels },
    { enabled: state.mitm_enabled, channels: state.mitm_channels },
  );
  renderParticipantsTable(elements.participantsTable, {
    participants: state.participants,
    mitmEnabled: state.mitm_enabled,
  });
  renderDiscreteLogTargets(
    { select: elements.discreteLogSelect, button: elements.discreteLogButton, hint: elements.discreteLogHint },
    { participants: state.participants, parameters: state.parameters, maxBits: config.discrete_log_max_bits },
  );
}

async function start() {
  config = await fetchConfig();

  setupParametersControl({
    select: elements.bitsSelect,
    button: elements.regenerateButton,
    supportedBits: config.supported_bits,
    onRegenerate: regenerateParameters,
  });
  setupMitmToggle({ checkbox: elements.mitmCheckbox, onToggle: setMitmEnabled });
  setupDiscreteLogPanel({
    select: elements.discreteLogSelect,
    button: elements.discreteLogButton,
    resultContainer: elements.discreteLogResult,
    onSolve: findPrivateKey,
  });

  const socket = new SocketClient('/ws/observer')
    .onStatusChange((status) => {
      elements.connectionStatus.dataset.status = status;
      elements.connectionStatus.textContent = status === 'online' ? 'прослуховування' : 'немає з\u2019єднання';
    })
    .on('state', renderState)
    .on('events', ({ events }) => channelLog.replaceAll(events))
    .on('event', ({ event }) => channelLog.add(event));
  socket.connect();
}

start();
