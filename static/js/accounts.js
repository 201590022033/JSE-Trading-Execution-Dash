/* Broker cash is a display aggregate. This journal never places orders. */
let connected=null, selectedAccount=null, entryId=crypto.randomUUID(), accountsBusy=false, accountsRefreshPending=false;
let portfolioCaptureBusy=false;
const portfolioCaptureUrl='/api/portfolio/accounts/standard-bank/refresh';
const portfolioCaptureMessages={
  PORTFOLIO_CONTROL_UNAVAILABLE:'The collector could not find the OST Portfolio link.',
  PORTFOLIO_PANEL_UNAVAILABLE:'The collector could not open the OST Portfolio page.',
  PORTFOLIO_TARGET_NOT_CONFIGURED:'The designated Standard Bank portfolio is not configured.',
  PORTFOLIO_TARGET_INVALID:'The designated Standard Bank portfolio configuration could not be read.',
  PORTFOLIO_ACCOUNT_NOT_VERIFIED:'The collector could not verify the designated Standard Bank portfolio.',
  OST_PORTFOLIO_ACCOUNT_UNVERIFIED:'The selected OST account did not match FUT-JACKSON.',
  OST_PORTFOLIO_LINK_UNVERIFIED:'The collector could not verify the recorded OST Portfolio link.',
  OST_MENU_TIMEOUT:'The OST account menu did not open in time.',
  OST_PORTFOLIO_NAVIGATION_TIMEOUT:'The OST Portfolio frame did not finish opening.',
  OST_PORTFOLIO_NAVIGATION_FAILED:'The OST Portfolio page could not be opened in the existing frame.',
  OST_PORTFOLIO_ACCOUNT_TIMEOUT:'The OST account selector did not respond in time.',
  OST_PORTFOLIO_TABLE_TIMEOUT:'The OST Portfolio table did not finish loading.',
  OST_PAGE_CLOSED:'The OST page closed during the read.',
  OST_FRAME_CHANGED:'The OST worksheet changed while it was being read.',
  OST_PORTFOLIO_TABLE_UNVERIFIED:'The OST Portfolio table could not be verified.',
  OST_WORKSHEET_RESTORE_FAILED:'The collector could not restore the original OST worksheet.',
  OST_ACCOUNT_RESTORE_FAILED:'OST could not confirm the original account after the read.',
  OST_PORTFOLIO_CHANGED_DURING_READ:'The selected OST portfolio changed during collection.',
  OST_PORTFOLIO_CONFLICTING_BALANCES:'OST returned different values for the same label.',
  OST_PORTFOLIO_CURRENCY_UNVERIFIED:'The currency did not match the verified rand portfolio layout.',
  OST_PAGE_UNAVAILABLE:'The collector could not see an OST page in the connected Edge session.',
  OST_CHART_ONLY:'The collector can see ViewPoint but cannot see the OST account page in the same Edge session.',
  OST_PAGE_NOT_ATTACHED:'Edge reports an OST tab, but the collector cannot read it through the current connection.',
  OST_CONTEXT_SPLIT:'OST and ViewPoint are in different Edge sessions. The collector kept them separate.',
  OST_CONTEXT_UNVERIFIED:'The collector could not confirm that OST and ViewPoint belong to the same Edge session.',
  OST_PORTFOLIO_REFRESH_UNSAFE:'The open OST Portfolio frame could not be refreshed safely.',
  OST_PORTFOLIO_REFRESH_TIMEOUT:'The open OST Portfolio frame did not refresh in time.',
  OST_PORTFOLIO_REFRESH_FAILED:'OST did not return a verified Portfolio page on refresh.',
  OST_PORTFOLIO_PAGE_AMBIGUOUS:'More than one OST portfolio page matches the request.',
  OST_WORKING_ORDERS_NOT_VISIBLE:'Working orders were not available on the OST Portfolio page.',
  OST_PORTFOLIO_TARGET_NOT_CONFIGURED:'The designated OST portfolio is not configured.',
  OST_PORTFOLIO_READ_UNAVAILABLE:'The OST portfolio read was unavailable.',
  PORTFOLIO_ROW_ACCOUNT_UNVERIFIED:'Some rows could not be attributed to this account.',
  PORTFOLIO_WORKSHEET_RESTORE_FAILED:'The collector could not restore the original worksheet.',
  PORTFOLIO_LAYOUT_UNSUPPORTED:'The collector could not read the Standard Bank Portfolio view.',
  PORTFOLIO_READ_FAILED:'The Standard Bank portfolio read failed.',
  AUTHENTICATION_REQUIRED:'The existing Standard Bank session requires authentication.',
  SNAPSHOT_INVALID:'The saved portfolio snapshot could not be read.'
};
const portfolioMessage=reason=>typeof reason==='string'?(portfolioCaptureMessages[reason]||reason.replaceAll('_',' ').toLowerCase()):'';
const cashLabel=(value,currency)=>Number.isFinite(value)?`${currency} ${num(value)}`:'Unavailable';
const portfolioField=(value,currency)=>Number.isFinite(value)?cashLabel(value,currency):'Unavailable';
const tableCell=value=>`<td>${esc(value==null||value===''?'Unavailable':value)}</td>`;
const pnlCell=(value,currency)=>`<td style="color:${Number.isFinite(value)?value<0?'#B3402F':'#1E7B4F':'#5B6478'}">${esc(portfolioField(value,currency))}</td>`;
const metricValue=(label,value,currency)=>label.includes('P&amp;L')&&Number.isFinite(value)?`${value>0?'+':''}${cashLabel(value,currency)}`:portfolioField(value,currency);
function portfolioSectionEmpty(section, label) {
  if(section?.state==='AVAILABLE'&&section.freshness==='FRESH'){
    return `<p>No ${label} (complete broker observation).</p>`;
  }
  if(section?.last_successful_at&&section.freshness==='STALE'){
    return `<p class="unavailable">Current ${label} are unverified. Last successful section read ${esc(when(section.last_successful_at))}.</p>`;
  }
  return `<p class="unavailable">Current ${label} could not be verified${section?.reason?' · '+esc(portfolioMessage(section.reason)):''}.</p>`;
}
function portfolioPrice(position, field) {
  const value=position[field];
  if(!Number.isFinite(value))return 'Unavailable';
  if(position.price_unit)return `${num(value)} ${position.price_unit}`;
  return position.currency?cashLabel(value,position.currency):num(value);
}
function bankSnapshotStatus(portfolio) {
  if(!portfolio)return '';
  const last=portfolio.last_successful_at;
  const valuation=portfolio.accounts?.rows?.[0]?.valuation_at;
  const attempted=portfolio.last_attempted_at;
  const status=portfolio.freshness||'UNAVAILABLE';
  const issue=portfolioMessage(portfolio.reason);
  return `<p>Source ${esc(portfolio.source||'Standard Bank OST')} · ${esc(status)} · Last successful update ${last?esc(when(last)):'Unavailable'}${valuation?' · Broker valuation '+esc(when(valuation)):''}${attempted?' · Last attempt '+esc(when(attempted)):''}</p>${issue?`<p class="unavailable">${esc(issue)}${portfolio.reason?' ('+esc(portfolio.reason)+')':''}</p>`:''}`;
}
function renderDashboardOst(bank, connection) {
  const state = $('#dashboard-ost-state');
  if (!state) return;
  const values = $('#dashboard-ost-values');
  const note = $('#dashboard-ost-note');
  const open = $('#dashboard-ost-open');
  values.replaceChildren();
  values.hidden = true;
  const unlocked = connected?.control_access === true;
  open.textContent = unlocked ? 'Open portfolio' : 'Unlock portfolio';
  const snapshot = unlocked ? connected.portfolio_snapshot : null;
  const status = snapshot?.freshness || connection?.state || 'UNAVAILABLE';
  state.dataset.state = status;
  state.textContent = status === 'FRESH' ? 'Fresh' : status === 'STALE' ? 'Stale · last known values' : 'Unavailable';
  const issue = portfolioMessage(snapshot?.reason || connection?.reason);
  if (!unlocked) {
    note.textContent = [issue, 'Unlock Portfolio & demo to see balances and positions.'].filter(Boolean).join(' ');
    return;
  }
  const notes = [];
  if (snapshot?.last_successful_at) notes.push('Last successful update ' + when(snapshot.last_successful_at));
  else if (snapshot?.last_attempted_at) notes.push('Last attempt ' + when(snapshot.last_attempted_at));
  if (bank?.valuation_at) notes.push('Broker valuation ' + when(bank.valuation_at));
  if (issue) notes.push(issue);
  if (connected.portfolio_collector?.message) notes.push(connected.portfolio_collector.message);
  note.textContent = notes.join(' · ') || 'No successful OST capture yet.';
  if (!snapshot?.last_successful_at || snapshot.account_verified !== true || snapshot.source !== 'Standard Bank OST'
      || !bank || bank.account_id !== snapshot.account_id) return;

  const fields = [];
  const account = snapshot.accounts;
  if (account?.last_successful_at && ['FRESH','STALE'].includes(account.freshness) && bank.account_currency) {
    const metrics = [
      ['Portfolio value', bank.total_portfolio_value],
      Number.isFinite(bank.total_cash) ? ['Total cash', bank.total_cash] : ['Cash balance', bank.cash_balance],
      Number.isFinite(bank.available_trading_funds)
        ? ['Available trading funds', bank.available_trading_funds] : ['Available funds', bank.available_funds],
      Number.isFinite(bank.derivatives_initial_margin)
        ? ['Derivatives initial margin', bank.derivatives_initial_margin] : ['Margin used', bank.margin_used],
      ['Available margin', bank.available_margin],
      Number.isFinite(bank.daily_derivatives_pnl)
        ? ['Daily derivatives P&L', bank.daily_derivatives_pnl] : ['Daily P&L', bank.daily_pnl],
      ['Unrealised P&L', bank.unrealised_pnl],
    ];
    for (const [label, value] of metrics) {
      if (Number.isFinite(value)) fields.push([label, cashLabel(value, bank.account_currency)]);
    }
    if (account.freshness === 'STALE' && status !== 'STALE') {
      note.textContent += ' · Last known balances from ' + when(account.last_successful_at);
    }
  }
  const positions = bank.portfolio?.positions;
  if (positions?.state === 'AVAILABLE' && positions.freshness === 'FRESH') {
    fields.push(['Open positions', positions.rows.length]);
  } else if (positions?.freshness === 'STALE' && positions.rows.length) {
    fields.push(['Last known positions', positions.rows.length]);
  }
  values.innerHTML = fields.map(([label, value]) =>
    `<div><dt>${esc(label)}</dt><dd>${esc(value)}</dd></div>`).join('');
  values.hidden = fields.length === 0;
}
function renderPortfolioCaptureControl() {
  const control=$('#standard-bank-capture');
  if(!control||!connected)return;
  const account=connected.accounts.find(item=>item.key===selectedAccount);
  const show=(selectedAccount==='standard-bank'||account?.broker==='Standard Bank')&&connected.control_access;
  control.hidden=!show;
  $('#request-portfolio-refresh').disabled=!show||portfolioCaptureBusy;
}
async function requestPortfolioCapture() {
  if(portfolioCaptureBusy)return;
  const status=$('#portfolio-refresh-status');
  portfolioCaptureBusy=true;
  renderPortfolioCaptureControl();
  status.textContent='Requesting a read-only OST capture from the existing collector…';
  try{
    const queued=await post(portfolioCaptureUrl,{});
    status.textContent=queued.coalesced?'A Standard Bank OST capture is already queued.':'Standard Bank OST capture queued.';
    const deadline=Date.now()+182000;
    while(Date.now()<deadline){
      await new Promise(resolve=>setTimeout(resolve,1500));
      const receipt=await api(`${portfolioCaptureUrl}/${encodeURIComponent(queued.request_id)}`);
      if(receipt.state==='QUEUED')continue;
      const messages={
        CAPTURED:'Standard Bank OST portfolio captured.',
        PARTIAL:'Portfolio captured with unavailable sections. Check the section status below.',
        FAILED:'Portfolio capture failed.',
        EXPIRED:'The collector did not return a receipt within the capture window.',
        NOT_FOUND:'The capture receipt is no longer available.'
      };
      const detail=portfolioMessage(receipt.reason);
      status.textContent=`${messages[receipt.state]||'Portfolio capture status is unavailable.'}${detail?' '+detail:''}`;
      await refreshConnected();
      return;
    }
    status.textContent='The collector did not return a receipt within the wait window. The saved snapshot may still refresh.';
    await refreshConnected();
  }catch(error){
    status.textContent=error.message;
  }finally{
    portfolioCaptureBusy=false;
    renderPortfolioCaptureControl();
  }
}
function chooseAccount(key) {
  selectedAccount=key;
  $('#journal-close').hidden=true;
  $('#journal-entry').reset();entryId=crypto.randomUUID();
  renderConnected();refreshJournal();
}
function renderConnected() {
  if(!connected)return;
  renderPortfolioCaptureControl();
  $('#paper-unlock').hidden=!!connected.control_access;
  $('#connected-totals').innerHTML=['DEMO','LIVE'].map(mode=>{
    const group=connected.groups[mode];
    const originals=group?Object.entries(group.by_currency).map(([c,v])=>cashLabel(v,c)).join(' + '):'No connected accounts';
    return `<article class="portfolio-metric"><span>${mode==='DEMO'?'Combined demo available funds':'Real-money available funds'}</span><strong>${group?cashLabel(group.zar_total,'ZAR'):'Not connected'}</strong><small>${esc(originals)}</small>${group&&!group.complete?'<small>Incomplete: missing balance or dated FX. No total guessed.</small>':''}</article>`;
  }).join('');
  const sb=connected.connections.find(x=>x.broker==='Standard Bank');
  const sbAccount=connected.accounts.find(x=>x.broker==='Standard Bank'&&x.environment==='LIVE');
  renderDashboardOst(sbAccount, sb);
  const sbTab=sbAccount?'':`<button role="tab" aria-selected="${selectedAccount==='standard-bank'}" data-account="standard-bank">Standard Bank · ${esc(sb?.state||'UNAVAILABLE')}</button>`;
  $('#connected-tabs').innerHTML=connected.accounts.map(a=>`<button role="tab" aria-selected="${a.key===selectedAccount}" data-account="${esc(a.key)}">${esc(a.source_label||a.broker)} · ${esc(a.environment)} · ${esc(a.account_name||a.account_type||'Account')}</button>`).join('')+sbTab;
  $('#connected-tabs').querySelectorAll('button').forEach(b=>b.onclick=()=>chooseAccount(b.dataset.account));
  const a=connected.accounts.find(x=>x.key===selectedAccount);
  const isStandardBank=a?.broker==='Standard Bank';
  const standard=isStandardBank?a.portfolio:null;
  const positionSection=standard?.positions;
  const positions=positionSection?.rows||[];
  const positionWarning=positions.length&&(positionSection.state!=='AVAILABLE'||positionSection.freshness!=='FRESH')
    ? '<p class="unavailable">Last-known positions; current position collection is incomplete or stale.</p>' : '';
  const nativeOst=standard?.source==='Standard Bank OST';
  const positionHeadings=nativeOst
    ? ['Code','Name','Quantity','Pending','Unit cost','Total cost','Previous close / MTM','Current / Bid','Current value',"Today's P&amp;L",'Total P&amp;L','Initial margin','Portfolio weight','Expiry','Price basis']
    : ['Instrument / contract','Type','Direction','Quantity','Entry','Current','Unrealised P&amp;L','Realised P&amp;L','Status'];
  const positionRows=positions.map(position=>nativeOst?[
    position.instrument_id,position.instrument_name,position.quantity,position.pending_quantity,
    portfolioField(position.unit_cost,position.currency||a?.account_currency),
    portfolioField(position.total_cost,position.currency||a?.account_currency),
    portfolioField(position.previous_close_or_mtm,position.currency||a?.account_currency),
    portfolioField(position.current_or_bid_price,position.currency||a?.account_currency),
    portfolioField(position.current_value,position.currency||a?.account_currency),
    portfolioField(position.daily_pnl,position.currency||a?.account_currency),
    portfolioField(position.total_pnl,position.currency||a?.account_currency),
    portfolioField(position.initial_margin,position.currency||a?.account_currency),
    Number.isFinite(position.portfolio_weight_percent)?`${num(position.portfolio_weight_percent)}%`:'Unavailable',
    position.expiry_label,position.current_price_basis
  ]:[
    [position.instrument_id||position.instrument_name,position.contract_id,position.contract_expiry].filter(Boolean).join(' / '),
    position.instrument_type,position.direction,position.quantity,
    portfolioPrice(position,'entry_price'),portfolioPrice(position,'current_price'),
    pnlCell(position.unrealised_pnl,position.currency||a?.account_currency),
    pnlCell(position.realised_pnl,position.currency||a?.account_currency),position.status||'Unknown'
  ]);
  const actualPositions=positions.length?`${positionWarning}<div class="table-scroll"><table class="portfolio-table">
    <thead><tr>${positionHeadings.map(label=>`<th>${label}</th>`).join('')}</tr></thead><tbody>
    ${positionRows.map(row=>`<tr>${row.map(tableCell).join('')}</tr>`).join('')}</tbody></table></div>`:
    portfolioSectionEmpty(positionSection,'open positions');
  const orders=standard?.working_orders;
  const orderRows=orders?.rows||[];
  const orderWarning=orderRows.length&&(orders.state!=='AVAILABLE'||orders.freshness!=='FRESH')
    ? '<p class="unavailable">Last-known working orders; current order collection is incomplete or stale.</p>' : '';
  const working=orderRows.length?`${orderWarning}<ul>${orderRows.map(order=>
    `<li>${esc(order.instrument_id||order.instrument_name||'Instrument unavailable')} · ${esc(order.order_type||'Order')}
     · ${esc(order.direction||'Direction unavailable')} · qty ${esc(order.quantity??'Unavailable')} · ${esc(order.status||'Status unavailable')}
     · trigger ${esc(portfolioField(order.trigger_price,a.account_currency))} · limit ${esc(portfolioField(order.limit_price,a.account_currency))}</li>`).join('')}</ul>`:
    portfolioSectionEmpty(orders,'working orders');
  const metricFields=nativeOst?[
    ['Portfolio value',a?.total_portfolio_value],['JSET cash balance',a?.jset_cash_balance],
    ['Total cash',a?.total_cash],['Available trading funds',a?.available_trading_funds],
    ['Derivatives initial margin',a?.derivatives_initial_margin],
    ["Today's derivatives P&amp;L",a?.daily_derivatives_pnl],
    ['Value available before auto close out',a?.available_before_auto_close_out],
    ['Account equity',a?.account_equity],['Cash balance',a?.cash_balance],
    ...(a?.available_funds!==a?.available_trading_funds?[['Available funds',a?.available_funds]]:[]),
    ['Margin used',a?.margin_used],['Available margin',a?.available_margin],
    ['Unrealised P&amp;L',a?.unrealised_pnl],['Realised P&amp;L',a?.realised_pnl]
  ]:[
    ['Total portfolio value',a?.total_portfolio_value],['Account balance',a?.balance],
    ['Account equity',a?.account_equity],['Cash balance',a?.cash_balance],
    ['Available funds',a?.available_funds],['Buying power',a?.buying_power],
    ['Margin used',a?.margin_used],['Available margin',a?.available_margin],
    ['Initial margin requirement',a?.initial_margin_requirement],
    ['Unrealised P&amp;L',a?.unrealised_pnl],['Realised P&amp;L',a?.realised_pnl],
    ['Daily P&amp;L',a?.daily_pnl],['Total P&amp;L',a?.total_pnl]
  ];
  let details;
  if(isStandardBank){
    const accountState=standard?.accounts;
    const metrics=metricFields.map(([label,value])=>{
      const colour=label.includes('P&amp;L')&&Number.isFinite(value)?(value<0?'#B3402F':'#1E7B4F'):'inherit';
      return `<div><span>${label}</span><h2 style="color:${colour}">${esc(metricValue(label,value,a.account_currency))}</h2></div>`;
    }).join('');
    const accountWarning=accountState?.state!=='AVAILABLE'||accountState?.freshness!=='FRESH';
    details=`<h3>${esc(a.source_label||'Standard Bank')} · LIVE · ${esc(a.account_name||a.account_type||'Portfolio')}</h3>
      ${bankSnapshotStatus(standard)}
      ${accountWarning?`<p class="unavailable">Account values are ${esc((accountState?.freshness||a.freshness||'unavailable').toLowerCase())}. Last successful account read ${esc(when(accountState?.last_successful_at||a.retrieved_at))}.</p>`:''}
      <div class="portfolio-metrics">${metrics}</div>
      <h4>Broker-reported open positions</h4>${actualPositions}
      <h4>Broker-reported working orders</h4>${working}`;
  }else if(a){
    details=`<h3>${esc(a.broker)} ${esc(a.environment)} · ${esc(a.account_name||a.account_type||'Account')} · …${esc(a.account_id.slice(-3))}</h3>
      <div class="portfolio-metrics"><div><span>Broker available funds</span><h2>${esc(cashLabel(a.available_funds,a.account_currency))}</h2></div>
      <div><span>Broker balance (not equity)</span><h2>${esc(cashLabel(a.balance,a.account_currency))}</h2></div>
      <div><span>Indicative rand equivalent</span><h2>${esc(cashLabel(a.cash_zar,'ZAR'))}</h2></div></div>
      <p>Account read ${esc(when(a.retrieved_at))} · ${esc(a.state)}</p>
      ${a.conversion?`<p class="muted">1 ${esc(a.account_currency)} = ZAR ${esc(num(a.conversion.zar_per_unit))} · ${esc(a.conversion.source)} · ${esc(a.conversion.timestamp_kind)} ${esc(when(a.conversion.as_of))}. Display-only conversion.</p>`:''}
      ${a.reason?`<p class="unavailable">${esc(a.reason)}</p>`:''}`;
  }else if(selectedAccount==='standard-bank'&&!connected.control_access){
    const issue=portfolioMessage(sb?.reason);
    details=`<h3>Standard Bank OST · Portfolio locked</h3>
      <p>Snapshot status · ${esc(sb?.state||'UNAVAILABLE')}</p>
      ${issue?`<p class="unavailable">${esc(issue)}</p>`:''}
      <p>Unlock the portfolio to view protected account details and request a capture.</p>`;
  }else if(selectedAccount==='standard-bank'){
    const snapshot=connected.portfolio_snapshot;
    details=`<h3>Standard Bank portfolio unavailable</h3>${bankSnapshotStatus(snapshot)}
      ${snapshot?'':`<p>${esc(portfolioMessage(sb?.reason)||'No successful broker snapshot is available.')}</p>`}`;
  }else{
    details='<h3>IG Demo account unavailable</h3>';
  }
  if((isStandardBank||selectedAccount==='standard-bank')&&connected.portfolio_collector){
    const collector=connected.portfolio_collector;
    const note=collector.state==='READY'?'muted':'unavailable';
    const deadline=collector.deadline_utc?' Connection window ends at '+new Date(collector.deadline_utc)
      .toLocaleTimeString('en-GB',{timeZone:'Africa/Johannesburg'})+' SAST.':'';
    const limit=collector.automatic_limit_reached?' Today’s automatic starts are used up. The next scheduled window opens tomorrow at 07:50 SAST.':'';
    details += `<p class="${note}" id="ost-collector-status">${esc(collector.message+deadline+limit)}</p>`;
  }
  $('#connected-detail').innerHTML=details;
  const usable=!!a&&a.environment==='DEMO'&&a.state==='AVAILABLE'&&connected.control_access;
  $('#journal-entry').querySelectorAll('input,select,textarea,button').forEach(x=>x.disabled=!usable);
  $('#journal-status').textContent=!connected.control_access?'Unlock the journal above to record and review trades.':!a?'Select an available demo account.':a.environment!=='DEMO'?'This journal accepts demo trades only.':`Selected: ${a.broker} …${a.account_id.slice(-3)}. Planned risk and net P&L use ${a.account_currency}.`;
}
async function refreshConnected() {
  if(accountsBusy){accountsRefreshPending=true;return;}
  accountsBusy=true;
  try {
    connected=await api('/api/portfolio/accounts');
    const bank=connected.accounts.find(a=>a.broker==='Standard Bank'&&a.environment==='LIVE');
    if(selectedAccount==='standard-bank')selectedAccount=bank?.key||'standard-bank';
    else if(!connected.accounts.some(a=>a.key===selectedAccount))selectedAccount=bank?.key||connected.accounts[0]?.key||'standard-bank';
    renderConnected();await refreshJournal();
  } catch(e){
    $('#connected-totals').textContent='Connected balances unavailable: '+e.message;
    if ($('#dashboard-ost')) {
      $('#dashboard-ost-values').replaceChildren();
      $('#dashboard-ost-values').hidden=true;
      $('#dashboard-ost-state').dataset.state='UNAVAILABLE';
      $('#dashboard-ost-state').textContent='Unavailable';
      $('#dashboard-ost-note').textContent='Could not load the saved OST portfolio.';
    }
  }
  finally{
    accountsBusy=false;
    if(accountsRefreshPending){accountsRefreshPending=false;void refreshConnected();}
  }
}
async function refreshJournal() {
  const key=selectedAccount;
  $('#journal-review').textContent='';
  if(!connected?.control_access||!connected.accounts.some(a=>a.key===key&&a.environment==='DEMO'))return;
  try {
    const review=await api(`/api/portfolio/accounts/${key}/trades`);
    if(key!==selectedAccount)return;
    const currency=connected.accounts.find(a=>a.key===key).account_currency;
    $('#journal-review').innerHTML=`<h4>Review: ${review.closed_count} closed · ${review.wins} profitable · net ${esc(cashLabel(review.net_pnl,currency))}</h4><p class="muted">${esc(review.scope)}</p>`+review.trades.map(t=>`<article class="journal-trade"><div class="row"><h4>${esc(t.entry.instrument)} · ${esc(t.entry.direction)} · ${esc(t.outcome)}</h4>${!t.closure?`<button data-close-trade="${esc(t.entry.trade_id)}">Record outcome</button>`:''}</div><p>${esc(num(t.entry.quantity))} at ${esc(num(t.entry.entry_price))} · entered ${esc(when(t.entry.opened_at))} · ${esc(sentence(t.entry.idea_source))}</p><p>Initial stop ${esc(t.entry.stop_price ?? 'not recorded')} · target ${esc(t.entry.target_price ?? 'not recorded')} · planned risk ${esc(cashLabel(t.entry.planned_risk,currency))}</p><p>${esc(t.entry.notes || 'No rationale recorded.')}</p>${t.closure?`<p>Exit ${esc(num(t.closure.exit_price))} · ${esc(when(t.closure.closed_at))} · net ${esc(cashLabel(t.closure.net_pnl,currency))} · ${t.r_multiple==null?'R multiple unavailable':esc(num(t.r_multiple))+' R'}</p><p>${esc(t.closure.notes)}</p>`:''}<small>Recorded ${esc(when(t.entry.recorded_at))} · self-reported${t.entry.retrospective?' · retrospective entry':''}</small></article>`).join('');
    review.trades.forEach((trade,i)=>{
      const article=$('#journal-review').querySelectorAll('.journal-trade')[i];
      article.insertAdjacentHTML('beforeend',(trade.assessment || []).map(note=>`<p class="muted">${esc(note)}</p>`).join(''));
    });
    if(review.patterns?.length)$('#journal-review').innerHTML+='<h4>Patterns in your reported outcomes — descriptive only</h4>'+paperTable(['Instrument','Idea source','Closed','Profitable','Net result'],review.patterns.map(p=>[p.instrument,sentence(p.idea_source),p.closed_count,p.wins,cashLabel(p.net_pnl,currency)]));
    if(!review.trades.length)$('#journal-review').innerHTML+=emptyPaper('No recorded trades for this account yet.');
    $('#journal-review').querySelectorAll('[data-close-trade]').forEach(button=>button.onclick=()=>{
      $('#journal-close').reset();$('#journal-close').elements.trade_id.value=button.dataset.closeTrade;
      $('#journal-close').hidden=false;$('#journal-close').scrollIntoView({behavior:'smooth',block:'center'});
    });
  }catch(e){if(key===selectedAccount)$('#journal-status').textContent=e.message;}
}
function journalPayload(form,numeric,time) {
  const body=Object.fromEntries(new FormData(form));
  numeric.forEach(k=>body[k]=body[k]===''?null:Number(body[k]));
  body[time]=new Date(body[time]).toISOString();
  return body;
}
function prefillPaperTrade(detail) {
  if(!detail || !['LONG','SHORT'].includes(detail.direction))return;
  const form=$('#journal-entry');
  form.reset();entryId=crypto.randomUUID();
  form.elements.instrument.value=detail.instrument || '';
  form.elements.direction.value=detail.direction;
  form.elements.idea_source.value='APP_INSPIRED';
  form.elements.notes.value=detail.notes || '';
  $('#journal-status').textContent='Worksheet loaded. After placing the DEMO trade yourself, enter the actual quantity, price, time, stop, target, risk and broker reference before saving.';
  form.scrollIntoView({behavior:'smooth',block:'center'});
}
$('#journal-entry').onsubmit=async e=>{
  e.preventDefault();const button=e.target.querySelector('button[type=submit]');button.disabled=true;
  try{
    const body=journalPayload(e.target,['quantity','entry_price','stop_price','target_price','planned_risk'],'opened_at');body.trade_id=entryId;
    await post(`/api/portfolio/accounts/${selectedAccount}/trades`,body);
    entryId=crypto.randomUUID();e.target.reset();$('#journal-status').textContent='Trade recorded. No order was submitted; broker cash was not changed.';await refreshJournal();
  }catch(error){$('#journal-status').textContent=error.message;}
  finally{button.disabled=false;}
};
$('#journal-close').onsubmit=async e=>{
  e.preventDefault();const button=e.target.querySelector('button[type=submit]');button.disabled=true;
  try{
    const body=journalPayload(e.target,['exit_price','net_pnl'],'closed_at');const id=body.trade_id;delete body.trade_id;
    await post(`/api/portfolio/accounts/${selectedAccount}/trades/${id}/close`,body);
    e.target.hidden=true;$('#journal-status').textContent='Outcome saved for later review. No broker order was submitted.';await refreshJournal();
  }catch(error){$('#journal-status').textContent=error.message;}
  finally{button.disabled=false;}
};
$('#cancel-journal-close').onclick=()=>$('#journal-close').hidden=true;
$('#refresh-connected').onclick=refreshConnected;
$('#dashboard-ost-open')?.addEventListener('click',()=>{
  const bank=connected?.accounts.find(a=>a.broker==='Standard Bank'&&a.environment==='LIVE');
  const key=bank?.key||'standard-bank';
  if(!connected){selectedAccount=key;return;}
  if(selectedAccount!==key)chooseAccount(key);
  if(!connected.control_access)$('#paper-unlock').open=true;
});
$('#request-portfolio-refresh')?.addEventListener('click',requestPortfolioCapture);
window.addEventListener('portfolio-auth-changed',refreshConnected);
window.addEventListener('paper-trade-prefill',event=>prefillPaperTrade(event.detail));
refreshConnected();
setInterval(()=>{if(!document.hidden)refreshConnected();},60000);
