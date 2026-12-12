(() => {
  const status = document.getElementById('viewpoint-collector-status');
  const refresh = document.getElementById('viewpoint-collector-refresh');
  const recover = document.getElementById('viewpoint-collector-recover');
  if (!status || !refresh || !recover) return;

  let csrfToken = '';
  let busy = false;

  function show(data) {
    if (data.state === 'STATUS_UNAVAILABLE') {
      status.textContent = 'Collector status is unavailable; no recovery was requested.';
      recover.disabled = true;
      return;
    }
    const fields = [
      `Lifecycle: ${data.state || 'unknown'}`,
      `Authentication: ${data.broker_authentication_state || 'UNVERIFIED'}`,
      `Heartbeat: ${data.heartbeat || 'unknown'}`,
      `Supervisor: ${data.last_supervisor_state || 'unknown'}`,
      `Automatic starts today: ${data.automatic_attempts_today ?? 'unknown'}`,
      `Operator recoveries today: ${data.failed_recovery_attempts_today ?? 'unknown'}`,
      `Queued exports: ${data.pending_requests ?? 'unknown'}`,
    ];
    if (data.exit_reason) fields.push(`Last exit: ${data.exit_reason} (${data.error_type || 'no error type'})`);
    if (data.recovery_request_state) fields.push(`Recovery request: ${data.recovery_request_state}`);
    status.textContent = fields.join(' · ');
    const authenticationFormFailure = data.exit_reason === 'VIEWPOINT_PANEL_NOT_VERIFIED'
      && data.startup_failure_class === 'AUTHENTICATION_FORM_VISIBLE'
      && data.broker_authentication_state === 'AUTHENTICATION_REQUIRED';
    recover.disabled = busy || data.state !== 'EXITED'
      || (data.exit_reason !== 'COLLECTOR_ERROR' && !authenticationFormFailure)
      || (data.failed_recovery_attempts_today || 0) >= 1
      || !!data.recovery_request_state
      || (data.pending_requests || 0) > 0;
  }

  async function loadStatus() {
    if (busy) return;
    try {
      const response = await fetch('/api/system/control/viewpoint', {
        cache: 'no-store', credentials: 'same-origin',
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || `Status failed (${response.status})`);
      csrfToken = data.csrf_token || '';
      show(data);
    } catch (error) {
      csrfToken = '';
      status.textContent = `Collector status unavailable: ${error.message}`;
      recover.disabled = true;
    }
  }

  async function requestRecovery() {
    if (busy || !csrfToken || recover.disabled) return;
    const accepted = window.confirm(
      'Request one recovery for the failed ViewPoint collector? The existing supervisor will recheck ownership, profile, heartbeat and queued exports before it can launch. No orders will be submitted.');
    if (!accepted) return;
    busy = true;
    recover.disabled = true;
    status.textContent = 'Sending the one-time recovery request to the existing supervisor…';
    try {
      const response = await fetch('/api/system/control/viewpoint/recover', {
        method: 'POST',
        credentials: 'same-origin',
        headers: {
          'Content-Type': 'application/json',
          'X-ViewPoint-Recovery-CSRF': csrfToken,
        },
        body: JSON.stringify({action: 'recover_failed_collector'}),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.state || data.error || `Request failed (${response.status})`);
      status.textContent = 'Recovery request queued. The existing supervisor will check it on its next scheduled run; the automatic attempt count is unchanged.';
    } catch (error) {
      status.textContent = `Recovery was not accepted: ${error.message}`;
    } finally {
      busy = false;
      await loadStatus();
    }
  }

  refresh.addEventListener('click', loadStatus);
  recover.addEventListener('click', requestRecovery);
  void loadStatus();
  window.setInterval(() => {
    if (document.getElementById('system')?.classList.contains('active')) void loadStatus();
  }, 30000);
})();
