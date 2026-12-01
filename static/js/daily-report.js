(() => {
  const status = document.getElementById('daily-report-status');
  const output = document.getElementById('daily-report-output');
  if (!status || !output) return;
  let timer = null;
  const api = async (path, options) => {
    const response = await fetch(path, options);
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Email report unavailable.');
    return data;
  };
  const post = (path, body) => api(path, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
  const refresh = async () => {
    clearTimeout(timer);
    try {
      const data = await api('/api/v1/daily-report/status');
      const schedule = data.scheduled === true ? 'task present' : data.scheduled === false ? 'not active' : 'status unknown';
      const delivery = data.last_delivery ? ` Last scheduled result: ${data.last_delivery.state} at ${data.last_delivery.updated_at}.` : '';
      status.textContent = `${data.message} Mail settings: ${data.configured ? 'configured' : 'not configured'}. Scheduled delivery: ${schedule}.${delivery}`;
      document.getElementById('daily-report-enable').disabled = !data.schedule_controls_enabled || !data.configured || data.scheduled !== false;
      document.getElementById('daily-report-disable').disabled = !data.schedule_controls_enabled || data.scheduled !== true;
      if (data.preview_available) {
        const preview = await api('/api/v1/daily-report/preview');
        output.textContent = preview.text || 'No preview yet.';
      }
      if (data.status === 'RUNNING') timer = setTimeout(refresh, 2000);
    } catch (error) {
      status.textContent = error.message;
    }
  };
  document.getElementById('daily-report-configure').addEventListener('click', async () => {
    try {
      const field = document.getElementById('daily-report-env-file');
      await post('/api/v1/daily-report/config', {env_file: field.value.trim()});
      field.value = '';
      await refresh();
    } catch (error) { status.textContent = error.message; }
  });
  for (const [id, action] of [['daily-report-preview', 'preview'], ['daily-report-test', 'test']]) {
    document.getElementById(id).addEventListener('click', async () => {
      try {
        await post('/api/v1/daily-report/run', {action});
        await refresh();
      } catch (error) { status.textContent = error.message; }
    });
  }
  for (const [id, enabled] of [['daily-report-enable', true], ['daily-report-disable', false]]) {
    document.getElementById(id).addEventListener('click', async () => {
      try {
        await post('/api/v1/daily-report/schedule', {enabled});
        await refresh();
      } catch (error) { status.textContent = error.message; }
    });
  }
  const tierSetting = document.getElementById('tier-popup-min');
  const tierStatus = document.getElementById('tier-popup-status');
  const tierEndpoint = '/api/v1/strategy-radar/monitor/tier-popup';
  if (tierSetting && tierStatus) {
    api(tierEndpoint).then(data => { tierSetting.value = data.minimum; })
      .catch(() => { tierStatus.textContent = 'Alert threshold unavailable.'; });
    document.getElementById('tier-popup-save').addEventListener('click', async () => {
      try {
        const data = await post(tierEndpoint, {minimum: tierSetting.value});
        tierStatus.textContent = `Tier-upgrade threshold: ${data.minimum}. Monitor desktop notifications must also be enabled.`;
      } catch (error) { tierStatus.textContent = error.message; }
    });
  }
  refresh();
})();
