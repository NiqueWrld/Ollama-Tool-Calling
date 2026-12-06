// Live agent status in the sidebar, read from /api/activity while a request runs.
document.addEventListener('DOMContentLoaded', () => {
  const form = document.querySelector('form');
  const messages = document.querySelector('#messages');
  const rows = [...document.querySelectorAll('aside li[data-agent]')];
  if (!form || !messages || !rows.length) return;

  const STYLES = {
    idle: 'text-slate-500',
    queued: 'text-slate-500',
    working: 'text-amber-300',
    done: 'text-emerald-300',
    skipped: 'text-slate-600',
  };

  rows.forEach(row => {
    const badge = document.createElement('span');
    badge.className = 'agent-status ml-1 text-xs';
    row.append(badge);
  });

  function show(row, state, text) {
    const badge = row.querySelector('.agent-status');
    badge.className = 'agent-status ml-1 text-xs ' + STYLES[state];
    badge.textContent = text;
    row.classList.toggle('text-cyan-300', state === 'working');
  }

  function resetAll(state) {
    rows.forEach(row => {
      if (state === 'idle') show(row, 'idle', row.hasAttribute('data-on-call') ? 'on call' : 'waiting');
      else show(row, 'queued', row.hasAttribute('data-on-call') ? 'on call' : 'queued');
    });
  }

  function apply(data, finished) {
    const agents = data.agents || {};
    rows.forEach(row => {
      const info = agents[row.dataset.agent];
      if (info) {
        show(row, info.status, info.status === 'working' ? (info.detail || 'working...') : 'done');
      } else if (finished) {
        show(row, 'skipped', 'not needed');
      }
    });
  }

  let timer = null;
  async function poll(finished = false) {
    try {
      const response = await fetch('/api/activity', { cache: 'no-store' });
      if (response.ok) apply(await response.json(), finished);
    } catch (error) {
      // Ignore polling errors; the next poll will retry.
    }
  }

  function stop() {
    if (!timer) return;
    clearInterval(timer);
    timer = null;
    poll(true);
  }

  resetAll('idle');

  // Also follow runs started elsewhere (another tab, or the API): check every 2 s,
  // and switch to fast polling while the server says a run is going.
  let wasRunning = false;
  setInterval(async () => {
    if (timer) return;
    try {
      const response = await fetch('/api/activity', { cache: 'no-store' });
      if (!response.ok) return;
      const data = await response.json();
      if (data.running) {
        if (!wasRunning) resetAll('queued');
        apply(data, false);
      } else if (wasRunning) {
        apply(data, true);
      }
      wasRunning = !!data.running;
    } catch (error) {
      // Ignore; retry on the next tick.
    }
  }, 2000);

  form.addEventListener('submit', () => {
    resetAll('queued');
    clearInterval(timer);
    timer = setInterval(poll, 700);
  }, true);

  // A new reply bubble from the Project Manager means the request has finished.
  new MutationObserver(records => {
    const replied = records.some(r => [...r.addedNodes].some(
      node => node.nodeType === 1 && !node.className.includes('ml-auto')
    ));
    if (replied) stop();
  }).observe(messages, { childList: true });
});
